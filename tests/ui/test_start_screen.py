import curses

import pytest

from show_typers.ui.start_screen import (
    JOIN_HINT,
    HostForm,
    JoinForm,
    MultiplayerAction,
    StartAction,
    choose_multiplayer_action,
    choose_start_action,
    prompt_host,
    prompt_join,
    show_host_status,
    show_join_status,
)

ENTER = "\n"
ESCAPE = "\x1b"
TAB = "\t"
EMPTY_FORM = JoinForm()


def styled(terminal):
    return [(text, attr) for *_, text, attr in terminal.writes]


@pytest.mark.parametrize(
    ("moves", "action"),
    [([], StartAction.SINGLEPLAYER), ([curses.KEY_DOWN], StartAction.MULTIPLAYER)],
)
def test_choose_start_action_returns_selected_action(make_terminal, moves, action):
    assert choose_start_action(make_terminal(*moves, ENTER)) is action


def test_choose_start_action_has_no_quit_option(make_terminal):
    terminal = make_terminal(ENTER)

    choose_start_action(terminal)

    assert "quit" not in [text.strip() for text, _ in styled(terminal)]


def test_choose_start_action_quits_on_confirmed_escape(make_terminal):
    assert choose_start_action(make_terminal(ESCAPE, ENTER)) is None


@pytest.mark.parametrize(
    ("moves", "action"),
    [([], MultiplayerAction.HOST), ([curses.KEY_DOWN], MultiplayerAction.JOIN)],
)
def test_choose_multiplayer_action_returns_selected_action(make_terminal, moves, action):
    assert choose_multiplayer_action(make_terminal(*moves, ENTER)) is action


def test_choose_multiplayer_action_goes_back_on_escape(make_terminal):
    assert choose_multiplayer_action(make_terminal(ESCAPE)) is None


def join(terminal, form=EMPTY_FORM, notice=None):
    return prompt_join(terminal, form, notice, max_name_length=12, code_digits=4)


def test_prompt_join_moves_to_next_empty_field_on_enter(make_terminal):
    keys = [*"ana", ENTER, *"10.0.0.7", ENTER, *"2022", ENTER, *"4821", ENTER]

    assert join(make_terminal(*keys)) == JoinForm("ana", "10.0.0.7", "2022", "4821")


def test_prompt_join_skips_filled_fields_on_enter(make_terminal):
    keys = [*"ana", ENTER, *"10.0.0.7", ENTER, *"4821", ENTER]

    form = JoinForm(port="2222")

    assert join(make_terminal(*keys), form) == JoinForm("ana", "10.0.0.7", "2222", "4821")


def test_prompt_join_moves_between_fields(make_terminal):
    keys = [curses.KEY_DOWN, *"host", TAB, *"80", TAB, *"12", curses.KEY_UP, "0"]
    keys += [curses.KEY_BTAB, *"x", curses.KEY_UP, *"bia", ENTER]

    assert join(make_terminal(*keys)) == JoinForm("bia", "hostx", "800", "12")


def test_prompt_join_wraps_around_fields(make_terminal):
    keys = [curses.KEY_UP, *"12", TAB, *"bia", ENTER, *"host", ENTER, *"80", ENTER]

    assert join(make_terminal(*keys)) == JoinForm("bia", "host", "80", "12")


def test_prompt_join_starts_from_form_and_edits_it(make_terminal):
    form = JoinForm("ana", "10.0.0.7", "2222", "4821")
    keys = [curses.KEY_DOWN, "\x7f", "9", ENTER]

    assert join(make_terminal(*keys), form) == JoinForm("ana", "10.0.0.9", "2222", "4821")


def test_prompt_join_limits_fields(make_terminal):
    keys = [*"anabela", ENTER, *"jkx", ENTER, *"2a22222", ENTER, *"12a34567", ENTER]

    assert prompt_join(
        make_terminal(*keys), JoinForm(), None, max_name_length=3, code_digits=4
    ) == JoinForm("ana", "jkx", "22222", "1234")


def test_prompt_join_trims_and_requires_every_field(make_terminal):
    keys = [" ", ENTER, *"ana ", ENTER, ENTER, *"host", ENTER, *"80", ENTER, *"1", ENTER]

    assert join(make_terminal(*keys)) == JoinForm("ana", "host", "80", "1")


def test_prompt_join_returns_none_on_escape(make_terminal):
    assert join(make_terminal("a", ESCAPE)) is None


def test_prompt_join_draws_fields_and_notice(make_terminal):
    terminal = make_terminal(ESCAPE)

    join(terminal, JoinForm("ana", "host", "2222", ""), "Invalid server address: host:x")

    palette = terminal.palette
    assert ("room code", palette.accent) in styled(terminal)
    assert ("port", palette.muted) in styled(terminal)
    assert ("2222", palette.text) in styled(terminal)
    assert ("your name", palette.muted) in styled(terminal)
    assert ("ana", palette.text) in styled(terminal)
    assert ("Invalid server address: host:x", palette.incorrect) in styled(terminal)
    assert (JOIN_HINT, palette.muted) in styled(terminal)


def test_show_join_status_draws_form_with_status_and_no_cursor(make_terminal):
    terminal = make_terminal()

    show_join_status(terminal, JoinForm("ana", "host", "2222", "4821"), "connecting to host:2222…")

    assert ("connecting to host:2222…", terminal.palette.accent) in styled(terminal)
    assert ("4821", terminal.palette.text) in styled(terminal)
    assert terminal.cursor is None


def test_prompt_host_reads_name_and_keeps_typed_port(make_terminal):
    terminal = make_terminal(*"ana", ENTER)

    form = prompt_host(terminal, HostForm(port="2222"), None, max_name_length=12)

    assert form == HostForm("ana", "2222")


def test_prompt_host_limits_port_to_digits(make_terminal):
    keys = [*"bia", TAB, "\x7f", "\x7f", *"3a456", ENTER]

    form = prompt_host(make_terminal(*keys), HostForm(port="22"), None, max_name_length=12)

    assert form == HostForm("bia", "3456")


def test_prompt_host_returns_none_on_escape(make_terminal):
    assert prompt_host(make_terminal(ESCAPE), HostForm(), None, max_name_length=12) is None


def test_prompt_host_draws_fields_and_notice(make_terminal):
    terminal = make_terminal(ESCAPE)

    prompt_host(terminal, HostForm("", "2222"), "port in use", max_name_length=12)

    palette = terminal.palette
    assert ("your name", palette.accent) in styled(terminal)
    assert ("2222", palette.text) in styled(terminal)
    assert ("port in use", palette.incorrect) in styled(terminal)


def test_show_host_status_draws_form_with_status_and_no_cursor(make_terminal):
    terminal = make_terminal()

    show_host_status(terminal, HostForm("ana", "2222"), "creating room…")

    assert ("creating room…", terminal.palette.accent) in styled(terminal)
    assert terminal.cursor is None
