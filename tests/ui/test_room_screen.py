import curses
from dataclasses import replace

import pytest

from show_typers.ui.room_screen import (
    GUEST_HINT,
    HOST_HINT,
    RACE_IN_PROGRESS,
    WAITING_FOR_HOST,
    RoomExit,
    RoomPlayerView,
    RoomView,
    run_room_screen,
)

ENTER = "\n"
ESCAPE = "\x1b"

VIEW = RoomView(
    code=4821,
    title="Portuguese · Default · 15s",
    players=(
        RoomPlayerView("ana", 0, is_host=True, is_you=True),
        RoomPlayerView("bruno", 3, is_host=False, is_you=False),
    ),
    can_start=True,
    seconds_to_start=None,
    race_in_progress=False,
    race_started=False,
)


class FakeControls:
    def __init__(self, *views):
        self.views = list(views)
        self.color_steps = []
        self.starts = 0

    def view(self):
        return self.views.pop(0) if len(self.views) > 1 else self.views[0]

    def cycle_color(self, step):
        self.color_steps.append(step)

    def start(self):
        self.starts += 1


def test_run_room_screen_exits_to_race_when_it_starts(make_terminal):
    controls = FakeControls(VIEW, replace(VIEW, race_started=True))

    assert run_room_screen(make_terminal(None), controls) is RoomExit.RACE


def test_run_room_screen_leaves_on_escape(make_terminal):
    assert run_room_screen(make_terminal(ESCAPE), FakeControls(VIEW)) is RoomExit.LEAVE


def test_run_room_screen_cycles_color_with_arrows(make_terminal):
    controls = FakeControls(VIEW)

    run_room_screen(make_terminal(curses.KEY_RIGHT, curses.KEY_LEFT, ESCAPE), controls)

    assert controls.color_steps == [1, -1]


@pytest.mark.parametrize(("can_start", "starts"), [(True, 1), (False, 0)])
def test_run_room_screen_starts_race_only_when_allowed(make_terminal, can_start, starts):
    controls = FakeControls(replace(VIEW, can_start=can_start))

    run_room_screen(make_terminal(ENTER, ESCAPE), controls)

    assert controls.starts == starts


def test_run_room_screen_draws_code_title_and_players(make_terminal):
    terminal = make_terminal(ESCAPE)

    run_room_screen(terminal, FakeControls(VIEW))

    palette = terminal.palette
    styled = [(text, attr) for _, _, text, attr in terminal.writes]
    assert ("4821", palette.accent) in styled
    assert (VIEW.title, palette.muted) in styled
    assert (" ana ", palette.players[0]) in styled
    assert (" host (you)", palette.muted) in styled
    assert (" bruno ", palette.players[3]) in styled
    assert ("", palette.muted) in styled
    assert (HOST_HINT, palette.muted) in styled


@pytest.mark.parametrize(
    ("changes", "status", "hint"),
    [
        ({"can_start": False}, WAITING_FOR_HOST, GUEST_HINT),
        ({"can_start": False, "seconds_to_start": 2.1}, "starting in 3", GUEST_HINT),
        ({"can_start": False, "race_in_progress": True}, RACE_IN_PROGRESS, GUEST_HINT),
    ],
)
def test_run_room_screen_shows_status(make_terminal, changes, status, hint):
    terminal = make_terminal(ESCAPE)

    run_room_screen(terminal, FakeControls(replace(VIEW, **changes)))

    texts = [text for _, _, text, _ in terminal.writes]
    assert status in texts
    assert hint in texts
