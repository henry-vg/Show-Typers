import curses

import pytest

from show_typers.ui.menu import (
    APP_TITLE_LINES,
    HORIZONTAL_GAP,
    NOTICE_HINT,
    OPTIONS_HINT,
    QUIT_HINT,
    QUIT_QUESTION,
    SELECTED_MARKER,
    Selection,
    confirm,
    confirm_quit,
    draw_app_title,
    draw_horizontal_options,
    draw_quit_hint,
    draw_vertical_options,
    is_printable,
    option_width,
    player_label,
    prompt_positive_int,
    select_option,
    show_notice,
)


def test_select_option_returns_initial_option_on_enter(make_terminal):
    terminal = make_terminal("\n")

    assert select_option(terminal, "pick", ["a", "b", "c"], initial=1) == 1


def test_select_option_moves_down_and_wraps(make_terminal):
    terminal = make_terminal(curses.KEY_DOWN, "j", "j", "\n")

    assert select_option(terminal, "pick", ["a", "b", "c"]) == 0


def test_select_option_moves_up_and_wraps(make_terminal):
    terminal = make_terminal(curses.KEY_UP, "\n")

    assert select_option(terminal, "pick", ["a", "b", "c"]) == 2


def test_select_option_ignores_other_keys(make_terminal):
    terminal = make_terminal("x", curses.KEY_RESIZE, "\n")

    assert select_option(terminal, "pick", ["a", "b"]) == 0


def test_select_option_returns_none_on_escape(make_terminal):
    terminal = make_terminal("\x1b")

    assert select_option(terminal, "pick", ["a"]) is None


def test_select_option_draws_title_and_options(make_terminal):
    terminal = make_terminal("\n")

    select_option(terminal, "pick one", ["alpha", "beta"])

    assert "pick one" in terminal.text
    assert "> alpha" in terminal.text
    assert "  beta" in terminal.text


def test_select_option_draws_options_hint_in_muted(make_terminal):
    terminal = make_terminal("\n")

    select_option(terminal, "pick", ["a"])

    styled = [(text, attr) for _, _, text, attr in terminal.writes]
    assert (OPTIONS_HINT, terminal.palette.muted) in styled


def test_select_option_with_escape_quits_returns_none_after_confirmation(make_terminal):
    terminal = make_terminal("\x1b", "\n")

    assert select_option(terminal, "pick", ["a"], escape_quits=True) is None


def test_select_option_with_escape_quits_stays_when_quit_is_cancelled(make_terminal):
    terminal = make_terminal(curses.KEY_DOWN, "\x1b", "x", "\n")

    assert select_option(terminal, "pick", ["a", "b"], escape_quits=True) == 1


def test_select_option_with_escape_quits_draws_quit_hint_in_danger(make_terminal):
    terminal = make_terminal("\n")

    select_option(terminal, "pick", ["a"], escape_quits=True)

    styled = [(text, attr) for _, _, text, attr in terminal.writes]
    assert (QUIT_HINT, terminal.palette.danger) in styled


def test_show_notice_waits_for_a_key(make_terminal):
    terminal = make_terminal("x")

    show_notice(terminal, "room 1234 not found")

    palette = terminal.palette
    styled = [(text, attr) for _, _, text, attr in terminal.writes]
    assert ("room 1234 not found", palette.incorrect) in styled
    assert (NOTICE_HINT, palette.muted) in styled


def test_prompt_positive_int_returns_typed_number(make_terminal):
    terminal = make_terminal("9", "0", "\n")

    assert prompt_positive_int(terminal, "seconds", max_digits=4) == 90


def test_prompt_positive_int_ignores_non_digits_and_respects_max_digits(make_terminal):
    terminal = make_terminal("1", "a", "²", "2", "3", "\n")

    assert prompt_positive_int(terminal, "seconds", max_digits=2) == 12


def test_prompt_positive_int_supports_backspace(make_terminal):
    terminal = make_terminal("1", "2", "\x7f", "5", "\n")

    assert prompt_positive_int(terminal, "seconds", max_digits=4) == 15


def test_prompt_positive_int_rejects_empty_and_zero(make_terminal):
    terminal = make_terminal("\n", "0", "\n", "\x7f", "7", "\n")

    assert prompt_positive_int(terminal, "seconds", max_digits=4) == 7


def test_prompt_positive_int_draws_label_muted_and_digits_highlighted(make_terminal):
    terminal = make_terminal("4", "\x1b")

    prompt_positive_int(terminal, "seconds", max_digits=4)

    palette = terminal.palette
    styled = [(text, attr) for _, _, text, attr in terminal.writes]
    assert ("seconds: ", palette.muted) in styled
    assert ("4", palette.accent) in styled


def test_prompt_positive_int_returns_none_on_escape(make_terminal):
    terminal = make_terminal("4", "\x1b")

    assert prompt_positive_int(terminal, "seconds", max_digits=4) is None


def test_selection_wraps_in_both_directions():
    selection = Selection(3)

    selection.previous()
    assert selection.index == 2

    selection.next()
    assert selection.index == 0


def test_option_width_accounts_for_marker_and_longest_label():
    assert option_width(["a", "abc"]) == len(SELECTED_MARKER) + 3


def test_draw_vertical_options_highlights_only_selected(make_terminal):
    terminal = make_terminal()

    draw_vertical_options(terminal, 5, 10, ["a", "b"], selected=1)

    palette = terminal.palette
    assert terminal.writes == [(5, 10, "  a", palette.text), (6, 10, "> b", palette.accent)]


def test_draw_vertical_options_without_selection(make_terminal):
    terminal = make_terminal()

    draw_vertical_options(terminal, 0, 0, ["a"], selected=None)

    assert terminal.writes == [(0, 0, "  a", terminal.palette.text)]


def test_draw_horizontal_options_centers_items_on_one_line(make_terminal):
    terminal = make_terminal()

    draw_horizontal_options(terminal, 3, ["ab", "c"], selected=0)

    palette = terminal.palette
    total_width = len("> ab") + len(HORIZONTAL_GAP) + len("  c")
    start = (terminal.size[1] - total_width) // 2
    assert terminal.writes == [
        (3, start, "> ab", palette.accent),
        (3, start + len("> ab") + len(HORIZONTAL_GAP), "  c", palette.text),
    ]


def test_draw_app_title_draws_lines_as_one_centered_block(make_terminal):
    terminal = make_terminal()

    next_row = draw_app_title(terminal, 2)

    block_width = max(len(line) for line in APP_TITLE_LINES)
    left = (terminal.size[1] - block_width) // 2
    assert terminal.writes == [
        (2 + offset, left, line, terminal.palette.accent)
        for offset, line in enumerate(APP_TITLE_LINES)
    ]
    assert next_row == 2 + len(APP_TITLE_LINES)


def test_select_option_draws_title_as_muted_heading(make_terminal):
    terminal = make_terminal("\n")

    select_option(terminal, "DURATION", ["15s"])

    assert any(
        text == "DURATION" and attr == terminal.palette.muted
        for _, _, text, attr in terminal.writes
    )


def test_draw_horizontal_options_marks_dangerous_options(make_terminal):
    terminal = make_terminal()

    draw_horizontal_options(terminal, 0, ["a", "quit"], selected=0, dangerous={1})

    palette = terminal.palette
    assert [attr for *_, attr in terminal.writes] == [palette.accent, palette.danger]


def test_confirm_accepts_only_enter(make_terminal):
    assert confirm(make_terminal("\n"), "sure?")
    assert not confirm(make_terminal("\x1b"), "sure?")
    assert not confirm(make_terminal("y"), "sure?")


def test_confirm_quit_asks_question_in_danger_color(make_terminal):
    terminal = make_terminal("\n")

    assert confirm_quit(terminal)

    styled = [(text, attr) for _, _, text, attr in terminal.writes]
    assert (QUIT_QUESTION, terminal.palette.danger) in styled


def test_draw_quit_hint_ends_with_quit_in_danger_color(make_terminal):
    terminal = make_terminal()

    draw_quit_hint(terminal, 5, "enter confirm")

    palette = terminal.palette
    [(y1, x1, text1, attr1), (y2, x2, text2, attr2)] = terminal.writes
    assert (text1, attr1) == ("enter confirm · ", palette.muted)
    assert (text2, attr2) == ("esc quit", palette.danger)
    assert (y1, y2) == (5, 5)
    assert x2 == x1 + len(text1)
    assert x1 == (terminal.size[1] - len(text1) - len(text2)) // 2


def test_player_label_pads_name_on_both_sides():
    assert player_label("ana") == " ana "


@pytest.mark.parametrize(
    ("key", "expected"),
    [("a", True), ("ç", True), ("\t", False), (None, False), (curses.KEY_UP, False)],
)
def test_is_printable_accepts_only_visible_characters(key, expected):
    assert is_printable(key) is expected
