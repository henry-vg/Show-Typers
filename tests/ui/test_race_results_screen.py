import pytest

from show_typers.consistency import Consistency
from show_typers.limits import LimitMode
from show_typers.round_result import RoundResult
from show_typers.stats import CharacterCounts, SessionStats
from show_typers.ui.menu import LEAVE_HINT
from show_typers.ui.metrics import METRICS, TIME
from show_typers.ui.race_results_screen import (
    COLUMN_GAP,
    RUNNING,
    RaceResultsAction,
    Standing,
    show_race_results,
)

RESULT = RoundResult(
    SessionStats(72.25, 80.0, 98.0, CharacterCounts(245, 3, 0, 1), 15.0), Consistency(84.2, 70.1)
)
FINISHED = Standing("ana", 1, 72.25, RESULT)
RUNNING_PLAYER = Standing("bruno", 4, 8.5, None)
WIDE = (40, 200)
NARROW = (40, 60)


def show(terminal, standings, mode=LimitMode.TIME):
    return show_race_results(terminal, "English · 15s", mode, lambda: standings)


def rows_by_line(terminal):
    rows = {}
    for y, x, text, attr in terminal.writes:
        rows.setdefault(y, []).append((x, text, attr))
    return [rows[y] for y in sorted(rows)]


def test_show_race_results_returns_to_room_on_enter(make_terminal):
    assert show(make_terminal("\n"), [FINISHED]) is RaceResultsAction.ROOM


def test_show_race_results_leaves_on_confirmed_escape(make_terminal):
    assert show(make_terminal("\x1b", "\n"), [FINISHED]) is RaceResultsAction.LEAVE


def test_show_race_results_stays_when_leaving_is_cancelled(make_terminal):
    assert show(make_terminal("\x1b", "x", "\n"), [FINISHED]) is RaceResultsAction.ROOM


def test_show_race_results_draws_leave_hint_in_danger(make_terminal):
    terminal = make_terminal("\n")

    show(terminal, [FINISHED])

    styled = [(text, attr) for *_, text, attr in terminal.writes]
    assert (LEAVE_HINT, terminal.palette.danger) in styled


def test_show_race_results_refreshes_standings_every_tick(make_terminal):
    calls = []

    show_race_results(
        make_terminal(None, None, "\n"), "t", LimitMode.TIME, lambda: calls.append(1) or []
    )

    assert len(calls) == 3


def test_show_race_results_draws_every_metric_of_finished_players(make_terminal):
    terminal = make_terminal("\n")
    terminal.size = WIDE

    show(terminal, [FINISHED, RUNNING_PLAYER])

    palette = terminal.palette
    header, finished, divider, running_header, running = rows_by_line(terminal)[1:6]
    assert [text.strip() for _, text, _ in header] == ["#", "player", *(m.label for m in METRICS)]
    assert [(text.strip(), attr) for _, text, attr in finished] == [
        ("1", palette.accent),
        ("ana", palette.players[1]),
        ("72.2", palette.accent),
        ("80.0", palette.accent),
        ("98.0%", palette.accent),
        ("84.2% (key 70.1%)", palette.accent),
        ("245/3/0/1", palette.accent),
    ]
    assert divider == [(divider[0][0], "─" * len(divider[0][1]), palette.muted)]
    assert [text for _, text, _ in running_header] == [text for _, text, _ in header]
    assert [(text.strip(), attr) for _, text, attr in running] == [
        ("2", palette.muted),
        ("bruno", palette.players[4]),
        ("8.5", palette.muted),
        (RUNNING, palette.muted),
        ("", palette.muted),
        ("", palette.muted),
        ("", palette.muted),
    ]


def test_show_race_results_aligns_name_left_and_numbers_right(make_terminal):
    terminal = make_terminal("\n")
    terminal.size = WIDE

    show(terminal, [FINISHED, RUNNING_PLAYER])

    _, finished, *_ = rows_by_line(terminal)[1:4]
    name_x = finished[1][0]
    assert finished[1][1] == " ana "
    assert finished[2][0] == name_x + len(" bruno ") + COLUMN_GAP
    assert finished[2][1] == "            72.2"


@pytest.mark.parametrize(("mode", "has_time"), [(LimitMode.WORDS, True), (LimitMode.TIME, False)])
def test_show_race_results_shows_time_only_in_words_mode(make_terminal, mode, has_time):
    terminal = make_terminal("\n")
    terminal.size = WIDE

    show(terminal, [FINISHED], mode)

    texts = [text.strip() for *_, text, _ in terminal.writes]
    assert (TIME.label in texts) is has_time
    assert ("15.0s" in texts) is has_time


def test_show_race_results_repeats_header_and_continuation_for_each_finished_player(make_terminal):
    terminal = make_terminal("\n")
    terminal.size = NARROW

    show(terminal, [FINISHED, FINISHED, RUNNING_PLAYER])

    lines = [[text.strip() for _, text, _ in row] for row in rows_by_line(terminal)[1:-1]]
    header = lines[0]
    continued = len(METRICS) + 2 - len(header)
    assert continued > 0
    labels = [metric.label for metric in METRICS[-continued:]]
    values = [metric.format(RESULT) for metric in METRICS[-continued:]]
    assert header[:2] == ["#", "player"]
    assert lines[1][:2] == ["1", "ana"]
    assert lines[2:4] == [labels, values]
    assert lines[4][0].startswith("─")
    assert lines[5] == header
    assert lines[6][:2] == ["2", "ana"]
    assert lines[7:9] == [labels, values]
    assert lines[9][0].startswith("─")
    assert lines[10] == header
    assert lines[11][:2] == ["3", "bruno"]
    assert len(lines) == 12


def test_show_race_results_indents_continuation_to_player_column(make_terminal):
    terminal = make_terminal("\n")
    terminal.size = NARROW

    show(terminal, [FINISHED])

    header, ana, ana_labels, *_ = rows_by_line(terminal)[1:]
    assert ana_labels[0][0] >= header[1][0]
    right_edges = [x + len(text) for row in rows_by_line(terminal) for x, text, _ in row]
    assert max(right_edges) <= NARROW[1]
