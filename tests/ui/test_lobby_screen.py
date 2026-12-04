import curses

import pytest

from show_typers.ui.lobby_screen import (
    LobbyAction,
    choose_lobby_action,
    prompt_room_code,
)

ENTER = "\n"


@pytest.mark.parametrize(
    ("moves", "action"),
    [
        ([], LobbyAction.CREATE),
        ([curses.KEY_DOWN], LobbyAction.JOIN),
        ([curses.KEY_DOWN, curses.KEY_DOWN], LobbyAction.SOLO),
    ],
)
def test_choose_lobby_action_returns_selected_action(make_terminal, moves, action):
    terminal = make_terminal(*moves, ENTER)

    assert choose_lobby_action(terminal, "hello, ana", None) is action


@pytest.mark.parametrize("quit_keys", [[curses.KEY_UP, ENTER], ["\x1b"]])
def test_choose_lobby_action_quits_after_confirmation(make_terminal, quit_keys):
    terminal = make_terminal(*quit_keys, ENTER)

    assert choose_lobby_action(terminal, "hello", None) is LobbyAction.QUIT


def test_choose_lobby_action_stays_when_quit_is_cancelled(make_terminal):
    terminal = make_terminal("\x1b", "\x1b", ENTER)

    assert choose_lobby_action(terminal, "hello", None) is LobbyAction.CREATE


def test_choose_lobby_action_draws_greeting_options_and_notice(make_terminal):
    terminal = make_terminal(ENTER)

    choose_lobby_action(terminal, "hello, ana", "Room 1234 not found")

    palette = terminal.palette
    styled = [(text, attr) for _, _, text, attr in terminal.writes]
    assert ("hello, ana", palette.text) in styled
    assert ("> create room", palette.accent) in styled
    assert ("  join room", palette.text) in styled
    assert ("Room 1234 not found", palette.incorrect) in styled
    assert ("  quit", palette.danger) in styled


def test_choose_lobby_action_without_notice_draws_no_error(make_terminal):
    terminal = make_terminal(ENTER)

    choose_lobby_action(terminal, "hello", None)

    assert all(attr != terminal.palette.incorrect for *_, attr in terminal.writes)


def test_prompt_room_code_reads_digits_up_to_limit(make_terminal):
    terminal = make_terminal("1", "2", "3", "4", "5", ENTER)

    assert prompt_room_code(terminal, digits=4) == 1234


def test_prompt_room_code_returns_none_on_escape(make_terminal):
    assert prompt_room_code(make_terminal("\x1b"), digits=4) is None
