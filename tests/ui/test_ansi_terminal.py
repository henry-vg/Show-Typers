import curses
import threading

import pytest

from show_typers.race import PLAYER_COLOR_COUNT
from show_typers.ui.ansi_terminal import (
    BOLD,
    BRIGHT,
    CSI,
    HIDE_CURSOR,
    RESET_STYLE,
    SHOW_CURSOR,
    UNDERLINE,
    AnsiTerminal,
    Color,
    TerminalClosed,
    ansi_palette,
    background,
    foreground,
    style_sequence,
)
from show_typers.ui.curses_terminal import PLAYER_COLORS as CURSES_PLAYER_COLORS
from show_typers.ui.terminal import BLOCKING


@pytest.fixture
def sent():
    return []


@pytest.fixture
def terminal(sent):
    return AnsiTerminal(sent.append, height=3, width=6)


def row_output(y, text, attr=0):
    return f"{CSI}{y + 1};1H{style_sequence(attr)}{text}{RESET_STYLE}"


def test_style_sequence_combines_flags_and_colors():
    attr = BOLD | UNDERLINE | foreground(Color.RED) | background(Color.BLUE)

    assert style_sequence(attr) == f"{CSI}0;1;4;31;44m"


def test_style_sequence_uses_bright_foreground_variant():
    assert style_sequence(foreground(Color.RED) | BRIGHT) == f"{CSI}0;91m"


def test_danger_color_differs_from_error_color():
    palette = ansi_palette()

    assert palette.danger != palette.incorrect
    assert palette.danger_selected != palette.danger


def test_style_sequence_of_default_style_resets():
    assert style_sequence(0) == f"{CSI}0m"


def test_first_refresh_clears_and_draws_every_row(terminal, sent):
    terminal.write(1, 2, "ab", BOLD)
    terminal.refresh()

    [output] = sent
    assert output.startswith(f"{CSI}2J")
    assert row_output(0, "      ") in output
    assert (
        f"{CSI}2;1H{style_sequence(0)}  {style_sequence(BOLD)}ab{style_sequence(0)}  {RESET_STYLE}"
        in output
    )
    assert output.endswith(HIDE_CURSOR)


def test_refresh_sends_only_changed_rows(terminal, sent):
    terminal.write(0, 0, "a")
    terminal.refresh()
    sent.clear()

    terminal.clear()
    terminal.write(0, 0, "a")
    terminal.write(2, 0, "z")
    terminal.refresh()

    assert sent == [row_output(2, "z     ") + HIDE_CURSOR]


def test_refresh_sends_nothing_when_screen_and_cursor_did_not_change(terminal, sent):
    terminal.refresh()
    sent.clear()

    terminal.clear()
    terminal.refresh()

    assert sent == []


def test_refresh_moves_and_shows_cursor(terminal, sent):
    terminal.refresh()
    sent.clear()

    terminal.refresh(cursor=(1, 4))

    assert sent == [f"{CSI}2;5H{SHOW_CURSOR}"]


def test_write_clips_text_at_right_edge_and_ignores_rows_outside(terminal, sent):
    terminal.write(0, 4, "abcdef")
    terminal.write(5, 0, "x")
    terminal.write(0, -1, "y")
    terminal.refresh()

    assert row_output(0, "    ab") in sent[0]


def test_write_gives_wide_characters_two_columns(terminal, sent):
    terminal.write(0, 0, "日本語")
    terminal.refresh()

    assert row_output(0, "日本語") in sent[0]


def test_overwriting_half_of_wide_character_blanks_the_other_half(terminal, sent):
    terminal.write(0, 0, "日")
    terminal.write(0, 1, "a")
    terminal.refresh()

    assert row_output(0, " a    ") in sent[0]


def test_write_centered_accounts_for_wide_characters(terminal, sent):
    terminal.write_centered(0, "日")
    terminal.refresh()

    assert row_output(0, "  日  ") in sent[0]


def test_read_key_returns_fed_keys_in_order(terminal):
    terminal.feed("a\x1b[A")

    assert terminal.read_key() == "a"
    assert terminal.read_key() == curses.KEY_UP


def test_read_key_returns_none_after_timeout(terminal):
    assert terminal.read_key(timeout_ms=1) is None


def test_read_key_raises_after_close_every_time(terminal):
    terminal.close()

    for _ in range(2):
        with pytest.raises(TerminalClosed):
            terminal.read_key()


def test_feeding_interrupt_delivers_it_as_a_key(terminal):
    terminal.feed("a\x03b")

    assert [terminal.read_key() for _ in range(3)] == ["a", "\x03", "b"]


def test_close_wakes_blocked_reader(terminal):
    raised = []

    def read():
        try:
            terminal.read_key(BLOCKING)
        except TerminalClosed:
            raised.append(True)

    reader = threading.Thread(target=read)
    reader.start()
    terminal.close()
    reader.join(timeout=1)

    assert raised == [True]


def test_resize_applies_new_size_and_redraws_everything(terminal, sent):
    terminal.refresh()
    sent.clear()

    terminal.resize(2, 4)

    assert terminal.read_key() == curses.KEY_RESIZE
    assert terminal.size == (2, 4)
    terminal.clear()
    terminal.refresh()
    assert sent[0].startswith(f"{CSI}2J")
    assert row_output(1, "    ") in sent[0]


def test_enter_and_leave_screen_switch_alternate_screen(terminal, sent):
    terminal.enter_screen()
    terminal.leave_screen()

    assert "?1049h" in sent[0]
    assert sent[1].endswith(f"{CSI}?1049l")


def test_palettes_offer_one_attribute_per_player_color():
    assert len(ansi_palette().players) == PLAYER_COLOR_COUNT
    assert len(set(ansi_palette().players)) == PLAYER_COLOR_COUNT
    assert len(CURSES_PLAYER_COLORS) == PLAYER_COLOR_COUNT
