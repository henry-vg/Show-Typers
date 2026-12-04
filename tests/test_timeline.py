import pytest

from show_typers.keystrokes import KeystrokeEvent, KeystrokeKind
from show_typers.timeline import TimelinePoint, build_timeline


def keystroke(elapsed_seconds, correct_chars, is_error=False, kind=KeystrokeKind.CHARACTER):
    return KeystrokeEvent(
        elapsed_seconds=elapsed_seconds,
        kind=kind,
        char="a",
        is_error=is_error,
        word_index=0,
        correct_chars=correct_chars,
    )


def test_build_timeline_is_empty_without_duration():
    assert build_timeline([keystroke(0, 1)], 0) == []


def test_build_timeline_samples_cumulative_wpm_at_end_of_each_second():
    events = [keystroke(0.0, 1), keystroke(0.5, 5), keystroke(1.5, 10)]

    timeline = build_timeline(events, 2)

    assert timeline == [
        TimelinePoint(
            second=1,
            wpm=pytest.approx(60),
            raw_wpm=pytest.approx(24),
            burst_wpm=pytest.approx(24),
            errors=0,
        ),
        TimelinePoint(
            second=2,
            wpm=pytest.approx(60),
            raw_wpm=pytest.approx(18),
            burst_wpm=pytest.approx(12),
            errors=0,
        ),
    ]


def test_build_timeline_includes_event_exactly_at_second_boundary():
    timeline = build_timeline([keystroke(1.0, 5)], 2)

    assert timeline[0].wpm == pytest.approx(60)


def test_build_timeline_counts_errors_in_the_second_they_happened():
    events = [
        keystroke(0.1, 0, is_error=True),
        keystroke(0.9, 0, is_error=True),
        keystroke(2.2, 0, is_error=True),
        keystroke(2.3, 1),
    ]

    timeline = build_timeline(events, 3)

    assert [point.errors for point in timeline] == [2, 0, 1]


def test_build_timeline_folds_overshoot_into_last_second():
    events = [keystroke(29.5, 50), keystroke(30.02, 55, is_error=True)]

    timeline = build_timeline(events, 30.04)

    assert len(timeline) == 30
    assert timeline[-1].errors == 1
    assert timeline[-1].wpm == pytest.approx(55 / 5 / (30.04 / 60))


def test_build_timeline_rounds_up_partial_last_second():
    timeline = build_timeline([keystroke(12.4, 10)], 12.6)

    assert [point.second for point in timeline] == list(range(1, 14))
    assert timeline[-1].wpm == pytest.approx(10 / 5 / (12.6 / 60))


def test_build_timeline_has_one_point_for_sub_second_round():
    assert build_timeline([keystroke(0.1, 2)], 0.3) == [
        TimelinePoint(
            second=1,
            wpm=pytest.approx(2 / 5 / (0.3 / 60)),
            raw_wpm=pytest.approx(1 / 5 / (0.3 / 60)),
            burst_wpm=pytest.approx(1 / 5 / (0.3 / 60)),
            errors=0,
        )
    ]


def test_build_timeline_burst_counts_characters_and_spaces_but_not_backspaces():
    events = [
        keystroke(0.1, 1),
        keystroke(0.2, 0, is_error=True),
        keystroke(0.3, 1, kind=KeystrokeKind.BACKSPACE),
        keystroke(0.4, 2, kind=KeystrokeKind.SPACE),
    ]

    [point] = build_timeline(events, 1)

    assert point.burst_wpm == pytest.approx(3 / 5 * 60)


def test_build_timeline_burst_of_last_second_uses_its_real_length():
    events = [keystroke(29.5, 1), keystroke(30.02, 2)]

    timeline = build_timeline(events, 30.04)

    assert timeline[-1].burst_wpm == pytest.approx(2 / 5 / (1.04 / 60))
    assert timeline[0].burst_wpm == 0


def test_build_timeline_raw_accumulates_typed_keys_except_backspaces():
    events = [
        keystroke(0.1, 1),
        keystroke(0.2, 0, kind=KeystrokeKind.BACKSPACE),
        keystroke(1.5, 1, is_error=True),
        keystroke(1.6, 2, kind=KeystrokeKind.SPACE),
    ]

    timeline = build_timeline(events, 2)

    assert [point.raw_wpm for point in timeline] == [
        pytest.approx(1 / 5 * 60),
        pytest.approx(3 / 5 / (2 / 60)),
    ]
