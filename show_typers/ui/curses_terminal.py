import contextlib
import curses

from show_typers.ui.terminal import BLOCKING, Key, Palette


class CursesTerminal:
    """Implementação de `Terminal` sobre o curses."""

    def __init__(self, stdscr: curses.window) -> None:
        self._stdscr = stdscr
        self.palette = _init_palette()

    @property
    def size(self) -> tuple[int, int]:
        return self._stdscr.getmaxyx()

    def clear(self) -> None:
        self._stdscr.erase()

    def write(self, y: int, x: int, text: str, attr: int = 0) -> None:
        height, width = self.size
        if not (0 <= y < height and 0 <= x < width):
            return
        with contextlib.suppress(curses.error):
            self._stdscr.addstr(y, x, text[: width - x], attr)

    def write_centered(self, y: int, text: str, attr: int = 0) -> None:
        _, width = self.size
        self.write(y, max(0, (width - len(text)) // 2), text, attr)

    def refresh(self, cursor: tuple[int, int] | None = None) -> None:
        _set_cursor_visibility(cursor is not None)
        if cursor is not None:
            with contextlib.suppress(curses.error):
                self._stdscr.move(*cursor)
        self._stdscr.refresh()

    def read_key(self, timeout_ms: int = BLOCKING) -> Key | None:
        self._stdscr.timeout(timeout_ms)
        try:
            return self._stdscr.get_wch()
        except curses.error:
            return None


def _init_palette() -> Palette:
    if not curses.has_colors():
        return Palette(
            text=curses.A_NORMAL,
            correct=curses.A_BOLD,
            incorrect=curses.A_REVERSE,
            missed=curses.A_UNDERLINE,
            accent=curses.A_BOLD,
            secondary=curses.A_NORMAL,
            muted=curses.A_DIM,
            ghost=curses.A_BOLD,
            ghost_error=curses.A_BOLD | curses.A_UNDERLINE,
            ghost_caret=curses.A_REVERSE,
        )
    curses.start_color()
    try:
        curses.use_default_colors()
        background = -1
    except curses.error:
        background = curses.COLOR_BLACK
    curses.init_pair(1, curses.COLOR_GREEN, background)
    curses.init_pair(2, curses.COLOR_RED, background)
    curses.init_pair(3, curses.COLOR_YELLOW, background)
    curses.init_pair(4, curses.COLOR_CYAN, background)
    return Palette(
        text=curses.A_NORMAL,
        correct=curses.color_pair(1),
        incorrect=curses.color_pair(2),
        missed=curses.color_pair(2) | curses.A_UNDERLINE,
        accent=curses.color_pair(3),
        secondary=curses.color_pair(4),
        muted=curses.A_DIM,
        ghost=curses.color_pair(4),
        ghost_error=curses.color_pair(4) | curses.A_UNDERLINE,
        ghost_caret=curses.color_pair(4) | curses.A_REVERSE,
    )


def _set_cursor_visibility(visible: bool) -> None:
    with contextlib.suppress(curses.error):
        curses.curs_set(1 if visible else 0)
