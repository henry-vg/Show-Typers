import curses

import pytest

from show_typers.ui.guarded_terminal import GuardedTerminal, QuitRequested

INTERRUPT = "\x03"
ENTER = "\n"


def test_guarded_terminal_passes_other_keys_and_timeouts_through(make_terminal):
    guarded = GuardedTerminal(make_terminal("a", None, curses.KEY_UP))

    assert [guarded.read_key() for _ in range(3)] == ["a", None, curses.KEY_UP]


def test_interrupt_asks_for_confirmation_and_quits_on_enter(make_terminal):
    inner = make_terminal(INTERRUPT, ENTER)
    guarded = GuardedTerminal(inner)

    with pytest.raises(QuitRequested):
        guarded.read_key()

    assert "quit show typers?" in inner.text


@pytest.mark.parametrize("cancel_key", ["x", "\x1b", INTERRUPT])
def test_interrupt_cancelled_asks_screen_to_redraw(make_terminal, cancel_key):
    guarded = GuardedTerminal(make_terminal(INTERRUPT, cancel_key, "a"))

    assert guarded.read_key() == curses.KEY_RESIZE
    assert guarded.read_key() == "a"


def test_guarded_terminal_delegates_drawing_and_properties(make_terminal):
    inner = make_terminal()
    guarded = GuardedTerminal(inner)

    guarded.clear()
    guarded.write(1, 2, "ab", 7)
    guarded.write_centered(3, "c", 8)
    guarded.refresh((4, 5))

    assert inner.writes == [(1, 2, "ab", 7), (3, 0, "c", 8)]
    assert inner.cursor == (4, 5)
    assert guarded.palette is inner.palette
    assert guarded.size == inner.size
