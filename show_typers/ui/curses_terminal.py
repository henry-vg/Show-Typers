import contextlib
import curses
from collections.abc import Iterator

from show_typers.ui.terminal import BLOCKING, Key, Palette

PLAYER_COLORS = (
    curses.COLOR_RED,
    curses.COLOR_GREEN,
    curses.COLOR_YELLOW,
    curses.COLOR_BLUE,
    curses.COLOR_MAGENTA,
    curses.COLOR_CYAN,
)
FIRST_PLAYER_PAIR = 5
DANGER_PAIR = 11
BRIGHT_RED = curses.COLOR_RED + 8
BRIGHT_COLORS_NEEDED = 16


class CursesTerminal:
    """Implementação de `Terminal` sobre o curses. No modo raw, o ctrl+c chega como uma tecla
    comum, em vez de interromper o processo."""

    def __init__(self, stdscr: curses.window) -> None:
        self._stdscr = stdscr
        curses.raw()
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

    @contextlib.contextmanager
    def suspended(self) -> Iterator[None]:
        """Devolve o terminal ao modo normal enquanto o contexto estiver aberto, para outro
        programa usá-lo, e redesenha a tela inteira ao retomar."""
        curses.def_prog_mode()
        curses.endwin()
        try:
            yield
        finally:
            curses.reset_prog_mode()
            self._stdscr.clear()
            self._stdscr.refresh()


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
            danger=curses.A_UNDERLINE,
            danger_selected=curses.A_REVERSE,
            players=(curses.A_REVERSE,) * len(PLAYER_COLORS),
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
    for pair, color in enumerate(PLAYER_COLORS, start=FIRST_PLAYER_PAIR):
        curses.init_pair(pair, curses.COLOR_BLACK, color)
    danger_attr = _init_danger(background)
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
        danger=danger_attr,
        danger_selected=danger_attr | curses.A_REVERSE,
        players=tuple(
            curses.color_pair(pair)
            for pair in range(FIRST_PLAYER_PAIR, FIRST_PLAYER_PAIR + len(PLAYER_COLORS))
        ),
    )


def _init_danger(background: int) -> int:
    """Vermelho brilhante, distinto do vermelho de erro; em terminais com menos de 16 cores,
    o vermelho comum em negrito."""
    if curses.COLORS >= BRIGHT_COLORS_NEEDED:
        curses.init_pair(DANGER_PAIR, BRIGHT_RED, background)
        return curses.color_pair(DANGER_PAIR)
    return curses.color_pair(2) | curses.A_BOLD


def _set_cursor_visibility(visible: bool) -> None:
    with contextlib.suppress(curses.error):
        curses.curs_set(1 if visible else 0)
