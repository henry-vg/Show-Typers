import curses

import pytest

from show_typers.ui.ansi_keys import ESCAPE, parse_keys


def test_parse_keys_passes_plain_characters_through():
    assert parse_keys("aç \r\x7f") == ["a", "ç", " ", "\r", "\x7f"]


@pytest.mark.parametrize(
    ("data", "key"),
    [
        ("\x1b[A", curses.KEY_UP),
        ("\x1b[B", curses.KEY_DOWN),
        ("\x1b[C", curses.KEY_RIGHT),
        ("\x1b[D", curses.KEY_LEFT),
        ("\x1bOA", curses.KEY_UP),
        ("\x1bOD", curses.KEY_LEFT),
        ("\x1b[Z", curses.KEY_BTAB),
    ],
)
def test_parse_keys_translates_known_sequences(data, key):
    assert parse_keys(data) == [key]


def test_parse_keys_reads_lone_escape_as_escape_key():
    assert parse_keys("\x1b") == [ESCAPE]
    assert parse_keys("a\x1bb") == ["a", ESCAPE, "b"]


def test_parse_keys_discards_unknown_sequences():
    assert parse_keys("a\x1b[1;5Cb\x1bOPc") == ["a", "b", "c"]


def test_parse_keys_reads_several_keys_in_one_chunk():
    assert parse_keys("\x1b[Ax\x1b[B") == [curses.KEY_UP, "x", curses.KEY_DOWN]
