from show_typers.consistency import compute_consistency
from show_typers.round_result import measure_round
from show_typers.stats import compute_stats
from show_typers.timeline import build_timeline


def test_measure_round_combines_stats_and_consistency_of_the_timeline(clock, make_session):
    events = []
    session = make_session("ab", "cd", on_keystroke=events.append)
    for char in "ab":
        clock.now += 0.4
        session.type_char(char)
    session.finish()

    result, timeline = measure_round(session, events)

    assert timeline == build_timeline(events, session.elapsed_seconds)
    assert result.stats == compute_stats(session)
    assert result.consistency == compute_consistency(events, timeline)
