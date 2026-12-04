import curses

from show_typers.ui.menu import (
    APP_TITLE_LINES,
    HORIZONTAL_GAP,
    SELECTED_MARKER,
    Selection,
    draw_app_title,
    draw_horizontal_options,
    draw_vertical_options,
    option_width,
    prompt_positive_int,
    select_option,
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
