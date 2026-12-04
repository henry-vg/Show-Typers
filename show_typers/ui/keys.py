import curses

ESCAPE = "\x1b"
INTERRUPT = "\x03"
TAB = "\t"
SHIFT_TAB = curses.KEY_BTAB
SPACE = " "
ENTER_KEYS = frozenset({"\n", "\r", curses.KEY_ENTER})
BACKSPACE_KEYS = frozenset({"\x7f", "\b", curses.KEY_BACKSPACE})
UP_KEYS = frozenset({curses.KEY_UP, "k"})
DOWN_KEYS = frozenset({curses.KEY_DOWN, "j"})
LEFT_KEYS = frozenset({curses.KEY_LEFT})
RIGHT_KEYS = frozenset({curses.KEY_RIGHT})
DIGIT_KEYS = frozenset("0123456789")
