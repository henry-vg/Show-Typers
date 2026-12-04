import pytest

from show_typers.consistency import (
    Consistency,
    compute_consistency,
    consistency_of,
    keypress_spacing,
    kogasa,
    round_half_up,
)
from show_typers.keystrokes import KeystrokeEvent, KeystrokeKind
from show_typers.timeline import TimelinePoint


def keystroke(elapsed_seconds, kind=KeystrokeKind.CHARACTER):
    return KeystrokeEvent(
        elapsed_seconds=elapsed_seconds,
        kind=kind,
        char="a",
        is_error=False,
        word_index=0,
        correct_chars=0,
    )


def point(second, burst_wpm):
    return TimelinePoint(second=second, wpm=0, raw_wpm=0, burst_wpm=burst_wpm, errors=0)


def test_kogasa_is_100_without_variation():
    assert kogasa(0) == 100


def test_kogasa_decreases_as_variation_grows():
    assert kogasa(0.1) > kogasa(0.5) > kogasa(1) > 0


@pytest.mark.parametrize("values", [[], [0, 0]])
def test_consistency_of_is_zero_without_values_or_with_zero_mean(values):
    assert consistency_of(values) == 0.0


def test_consistency_of_is_100_for_constant_values():
    assert consistency_of([50, 50, 50]) == 100


def test_consistency_of_uses_population_coefficient_of_variation_rounded_to_2_decimals():
    assert consistency_of([30, 60]) == 66.67


def test_keypress_spacing_is_milliseconds_between_consecutive_keys():
    events = [keystroke(0), keystroke(0.1), keystroke(0.35, KeystrokeKind.BACKSPACE)]

    assert keypress_spacing(events) == [pytest.approx(100), pytest.approx(250)]


def test_keypress_spacing_is_empty_with_a_single_key():
    assert keypress_spacing([keystroke(0)]) == []


@pytest.mark.parametrize(("value", "expected"), [(2.5, 3), (2.4, 2), (59.5, 60), (0, 0)])
def test_round_half_up(value, expected):
    assert round_half_up(value) == expected


def test_compute_consistency_rounds_bursts_and_measures_key_spacing():
    timeline = [point(1, 59.5), point(2, 60.4)]
    events = [keystroke(0), keystroke(0.2), keystroke(0.4)]

    assert compute_consistency(events, timeline) == Consistency(burst=100, key=100)
