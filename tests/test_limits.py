import pytest
from show_typers.limits import TimeLimit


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
