from itertools import count

import pytest

from show_typers.limits import LimitMode, TimeLimit, WordLimit


def test_time_limit_rejects_non_positive_seconds():
    with pytest.raises(ValueError):
        TimeLimit(0)


def test_time_limit_label():
    assert TimeLimit(30).label == "30s"


def test_time_limit_is_reached_after_duration(make_session, clock):
    session = make_session("one")
    limit = TimeLimit(15)
    session.type_char("o")

    clock.now = 14.9
    assert not limit.is_reached(session)

    clock.now = 15
    assert limit.is_reached(session)


def test_time_limit_is_not_reached_before_session_starts(make_session, clock):
    session = make_session("one")
    clock.now = 100

    assert not TimeLimit(15).is_reached(session)


def test_time_limit_describes_remaining_seconds_rounded_up(make_session, clock):
    session = make_session("one")
    limit = TimeLimit(15)
    session.type_char("o")

    clock.now = 4.2
    assert limit.describe_progress(session) == "11s"

    clock.now = 20
    assert limit.describe_progress(session) == "00s"


def test_time_limit_pads_remaining_seconds_to_the_width_of_the_limit(make_session, clock):
    session = make_session("one")
    session.type_char("o")
    clock.now = 995

    assert TimeLimit(1000).describe_progress(session) == "0005s"
    assert TimeLimit(1000).label == "1000s"


def test_time_limit_mode_and_words():
    words = iter(["a"])

    assert TimeLimit(30).mode is LimitMode.TIME
    assert TimeLimit(30).restrict_words(words) is words


def test_word_limit_rejects_non_positive_count():
    with pytest.raises(ValueError):
        WordLimit(0)


def test_word_limit_mode_and_label():
    assert WordLimit(35).mode is LimitMode.WORDS
    assert WordLimit(35).label == "35 words"


def test_word_limit_restricts_words_to_its_count():
    assert list(WordLimit(3).restrict_words(map(str, count()))) == ["0", "1", "2"]


def test_word_limit_is_reached_after_last_word_is_submitted(make_session):
    session = make_session("ab")
    limit = WordLimit(1)
    session.type_char("x")
    assert not limit.is_reached(session)

    session.submit_word()
    assert limit.is_reached(session)


def test_word_limit_is_reached_when_last_word_is_typed_correctly(make_session):
    session = make_session("ab", "cd")
    limit = WordLimit(2)
    for char in "ab":
        session.type_char(char)
    assert not limit.is_reached(session)

    session.submit_word()
    session.type_char("c")
    assert not limit.is_reached(session)

    session.type_char("d")
    assert limit.is_reached(session)


def test_word_limit_describes_words_done_padded_to_the_width_of_the_count(make_session):
    session = make_session("ab")
    for _ in range(3):
        session.type_char("a")
        session.submit_word()

    assert WordLimit(100).describe_progress(session) == "003/100"
    assert WordLimit(2).describe_progress(session) == "2/2"
