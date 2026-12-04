from show_typers.ui.race_results_screen import (
    COLUMN_GAP,
    RUNNING,
    RaceResultsAction,
    Standing,
    show_race_results,
)

FINISHED = Standing("ana", 1, 72.25, 98.0, 15.0)
RUNNING_PLAYER = Standing("bruno", 4, 8.5, None, None)


def test_show_race_results_returns_to_room_on_enter(make_terminal):
    action = show_race_results(make_terminal("\n"), "t", lambda: [FINISHED])

    assert action is RaceResultsAction.ROOM


def test_show_race_results_leaves_on_escape(make_terminal):
    action = show_race_results(make_terminal("\x1b"), "t", lambda: [FINISHED])

    assert action is RaceResultsAction.LEAVE


def test_show_race_results_refreshes_standings_every_tick(make_terminal):
    calls = []

    show_race_results(make_terminal(None, None, "\n"), "t", lambda: calls.append(1) or [])

    assert len(calls) == 3


def test_show_race_results_draws_finished_and_running_players(make_terminal):
    terminal = make_terminal("\n")

    show_race_results(terminal, "English · 15s", lambda: [FINISHED, RUNNING_PLAYER])

    palette = terminal.palette
    rows = {}
    for y, x, text, attr in terminal.writes:
        rows.setdefault(y, []).append((x, text, attr))
    finished_row, running_row = [row for row in rows.values() if len(row) == 5][1:]
    assert [(text, attr) for _, text, attr in finished_row] == [
        ("1", palette.accent),
        (" ana ", palette.players[1]),
        ("72.2", palette.accent),
        ("   98.0%", palette.accent),
        ("15.0s", palette.accent),
    ]
    assert [(text.strip(), attr) for _, text, attr in running_row] == [
        ("2", palette.muted),
        ("bruno", palette.players[4]),
        ("8.5", palette.muted),
        (RUNNING, palette.muted),
        ("", palette.muted),
    ]
    name_x = finished_row[1][0]
    assert finished_row[2][0] == name_x + len(" bruno ") + COLUMN_GAP
