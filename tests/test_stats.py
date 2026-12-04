import pytest

from show_typers.session import TypingSession
from show_typers.stats import (
    CharacterCounts,
    compute_stats,
    count_characters,
    words_per_minute,
)


def test_compute_stats_is_zero_before_typing(make_session):
    stats = compute_stats(make_session("one"))

    assert stats.wpm == 0.0
    assert stats.accuracy == 0.0
    assert stats.characters == CharacterCounts()


def test_compute_stats_counts_correct_words_with_spaces(make_session, clock):
    session = make_session("hello", "world")
    for char in "hello":
        session.type_char(char)
    session.submit_word()
    clock.now = 6

    stats = compute_stats(session)

    assert stats.wpm == pytest.approx(6 / 5 / (6 / 60))
    assert stats.accuracy == 100.0
    assert stats.characters == CharacterCounts(correct=5)


def test_compute_stats_ignores_incorrect_words(make_session, clock):
    session = make_session("hello", "world")
    for char in "hellx":
        session.type_char(char)
    session.submit_word()
    clock.now = 6

    stats = compute_stats(session)

    assert stats.wpm == 0.0
    assert stats.accuracy == pytest.approx(4 / 6 * 100)
    assert stats.characters == CharacterCounts(correct=4, incorrect=1)


def test_compute_stats_counts_correct_prefix_of_current_word(make_session, clock):
    session = make_session("hello")
    for char in "hel":
        session.type_char(char)
    clock.now = 6

    assert compute_stats(session).wpm == pytest.approx(3 / 5 / (6 / 60))


def test_compute_stats_ignores_incorrect_current_word(make_session, clock):
    session = make_session("hello")
    for char in "hex":
        session.type_char(char)
    clock.now = 6

    assert compute_stats(session).wpm == 0.0


def test_words_per_minute_divides_chars_by_five_per_minute():
    assert words_per_minute(50, 30) == pytest.approx(20)


def test_words_per_minute_is_zero_without_elapsed_time():
    assert words_per_minute(50, 0) == 0.0


def test_compute_stats_raw_wpm_counts_every_typed_key_except_backspace(make_session, clock):
    session = make_session("hello", "world")
    for char in "hx":
        session.type_char(char)
    session.backspace()
    session.type_char("e")
    session.submit_word()
    clock.now = 6

    stats = compute_stats(session)

    assert stats.raw_wpm == pytest.approx(4 / 5 / (6 / 60))
    assert stats.wpm == 0.0


def test_count_characters_sums_committed_words_and_current_word(make_session):
    session = make_session("hello", "big", "world")
    for word in ("hexlo", "bi"):
        for char in word:
            session.type_char(char)
        session.submit_word()
    for char in "worlds!":
        session.type_char(char)

    assert count_characters(session) == CharacterCounts(
        correct=4 + 2 + 5, incorrect=1, extra=2, missed=1
    )


def test_count_characters_ignores_missing_characters_of_current_word(make_session):
    session = make_session("hello")
    session.type_char("h")

    assert count_characters(session) == CharacterCounts(correct=1)


def test_count_characters_uses_text_left_after_backspace(make_session):
    session = make_session("hello")
    session.type_char("x")
    session.backspace()
    session.type_char("h")

    assert count_characters(session) == CharacterCounts(correct=1)


def test_compute_stats_reports_elapsed_seconds(make_session, clock):
    session = make_session("hello")
    session.type_char("h")
    clock.now = 12.5

    assert compute_stats(session).elapsed_seconds == 12.5


def test_count_characters_after_the_last_word_of_a_finite_stream(clock):
    session = TypingSession(iter(["ab"]), clock=clock)
    for char in "ax":
        session.type_char(char)
    session.submit_word()

    assert count_characters(session) == CharacterCounts(correct=1, incorrect=1)
