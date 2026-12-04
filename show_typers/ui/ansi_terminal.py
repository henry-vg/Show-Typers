import curses
import queue
import threading
import unicodedata
from collections.abc import Callable
from enum import IntEnum

from show_typers.ui.ansi_keys import parse_keys
from show_typers.ui.terminal import BLOCKING, Key, Palette

BOLD = 1 << 0
DIM = 1 << 1
UNDERLINE = 1 << 2
REVERSE = 1 << 3
FOREGROUND_SHIFT = 4
BACKGROUND_SHIFT = 8
COLOR_MASK = 0xF
BRIGHT = 1 << 12

FOREGROUND_BASE = 30
BRIGHT_FOREGROUND_BASE = 90
CSI = "\x1b["
ENTER_ALTERNATE_SCREEN = f"{CSI}?1049h"
LEAVE_ALTERNATE_SCREEN = f"{CSI}?1049l"
CLEAR_SCREEN = f"{CSI}2J"
SHOW_CURSOR = f"{CSI}?25h"
HIDE_CURSOR = f"{CSI}?25l"
RESET_STYLE = f"{CSI}0m"

WIDE_WIDTHS = frozenset({"W", "F"})
WIDE_CONTINUATION = ""
BLANK = " "

Cell = tuple[str, int]


class Color(IntEnum):
    BLACK = 0
    RED = 1
    GREEN = 2
    YELLOW = 3
    BLUE = 4
    MAGENTA = 5
    CYAN = 6
    WHITE = 7


PLAYER_COLORS = (Color.RED, Color.GREEN, Color.YELLOW, Color.BLUE, Color.MAGENTA, Color.CYAN)


class TerminalClosed(Exception):
    """A conexão do terminal foi encerrada; não há mais teclas a ler."""


def foreground(color: Color) -> int:
    return (color + 1) << FOREGROUND_SHIFT


def background(color: Color) -> int:
    return (color + 1) << BACKGROUND_SHIFT


def ansi_palette() -> Palette:
    return Palette(
        text=0,
        correct=foreground(Color.GREEN),
        incorrect=foreground(Color.RED),
        missed=foreground(Color.RED) | UNDERLINE,
        accent=foreground(Color.YELLOW),
        secondary=foreground(Color.CYAN),
        muted=DIM,
        ghost=foreground(Color.CYAN),
        ghost_error=foreground(Color.CYAN) | UNDERLINE,
        ghost_caret=foreground(Color.CYAN) | REVERSE,
        danger=foreground(Color.RED) | BRIGHT,
        danger_selected=foreground(Color.RED) | BRIGHT | REVERSE,
        players=tuple(foreground(Color.BLACK) | background(color) for color in PLAYER_COLORS),
    )


class AnsiTerminal:
    """Implementação de `Terminal` que desenha com sequências ANSI.

    As teclas chegam por `feed` e a saída sai por `send`, de modo que o terminal não
    depende do transporte. A tela é montada num buffer e `refresh` envia só as linhas que
    mudaram desde o quadro anterior. `feed`, `resize` e `close` podem ser chamados de outra
    thread; os demais métodos pertencem à thread que desenha.
    """

    def __init__(self, send: Callable[[str], None], height: int, width: int) -> None:
        self.palette = ansi_palette()
        self._send = send
        self._keys: queue.Queue[Key | None] = queue.Queue()
        self._lock = threading.Lock()
        self._pending_size: tuple[int, int] | None = None
        self._size = (height, width)
        self._cells = _blank_screen(height, width)
        self._shown: list[list[Cell]] | None = None
        self._shown_cursor: tuple[int, int] | None = None

    @property
    def size(self) -> tuple[int, int]:
        self._apply_pending_size()
        return self._size

    def enter_screen(self) -> None:
        self._send(ENTER_ALTERNATE_SCREEN + HIDE_CURSOR + CLEAR_SCREEN)

    def leave_screen(self) -> None:
        self._send(RESET_STYLE + SHOW_CURSOR + LEAVE_ALTERNATE_SCREEN)

    def feed(self, data: str) -> None:
        for key in parse_keys(data):
            self._keys.put(key)

    def resize(self, height: int, width: int) -> None:
        with self._lock:
            self._pending_size = (height, width)
        self._keys.put(curses.KEY_RESIZE)

    def close(self) -> None:
        self._keys.put(None)

    def clear(self) -> None:
        self._apply_pending_size()
        self._cells = _blank_screen(*self._size)

    def write(self, y: int, x: int, text: str, attr: int = 0) -> None:
        height, width = self._size
        if not 0 <= y < height:
            return
        for char in text:
            char_width = _char_width(char)
            if x < 0 or x + char_width > width:
                return
            self._put(y, x, char, attr)
            if char_width == 2:
                self._put(y, x + 1, WIDE_CONTINUATION, attr)
            x += char_width

    def write_centered(self, y: int, text: str, attr: int = 0) -> None:
        _, width = self._size
        text_width = sum(_char_width(char) for char in text)
        self.write(y, max(0, (width - text_width) // 2), text, attr)

    def refresh(self, cursor: tuple[int, int] | None = None) -> None:
        output = []
        if self._shown is None:
            output.append(CLEAR_SCREEN)
        for y, row in enumerate(self._cells):
            if self._shown is None or self._shown[y] != row:
                output.append(f"{CSI}{y + 1};1H{_render_row(row)}")
        if output or cursor != self._shown_cursor:
            output.append(_cursor_sequence(cursor))
            self._send("".join(output))
        self._shown = [list(row) for row in self._cells]
        self._shown_cursor = cursor

    def read_key(self, timeout_ms: int = BLOCKING) -> Key | None:
        try:
            key = self._keys.get(timeout=None if timeout_ms == BLOCKING else timeout_ms / 1000)
        except queue.Empty:
            return None
        if key is None:
            self._keys.put(None)
            raise TerminalClosed
        return key

    def _apply_pending_size(self) -> None:
        with self._lock:
            pending, self._pending_size = self._pending_size, None
        if pending is not None and pending != self._size:
            self._size = pending
            self._cells = _blank_screen(*pending)
            self._shown = None

    def _put(self, y: int, x: int, char: str, attr: int) -> None:
        row = self._cells[y]
        if row[x][0] == WIDE_CONTINUATION and x > 0:
            row[x - 1] = (BLANK, row[x - 1][1])
        if x + 1 < len(row) and row[x + 1][0] == WIDE_CONTINUATION:
            row[x + 1] = (BLANK, row[x + 1][1])
        row[x] = (char, attr)


def _blank_screen(height: int, width: int) -> list[list[Cell]]:
    return [[(BLANK, 0)] * width for _ in range(height)]


def _char_width(char: str) -> int:
    return 2 if unicodedata.east_asian_width(char) in WIDE_WIDTHS else 1


def _render_row(row: list[Cell]) -> str:
    parts = []
    current_attr = None
    for char, attr in row:
        if char == WIDE_CONTINUATION:
            continue
        if attr != current_attr:
            parts.append(style_sequence(attr))
            current_attr = attr
        parts.append(char)
    parts.append(RESET_STYLE)
    return "".join(parts)


def style_sequence(attr: int) -> str:
    """Sequência SGR que reproduz `attr` a partir do estilo padrão."""
    codes = ["0"]
    for flag, code in ((BOLD, "1"), (DIM, "2"), (UNDERLINE, "4"), (REVERSE, "7")):
        if attr & flag:
            codes.append(code)
    foreground_color = (attr >> FOREGROUND_SHIFT) & COLOR_MASK
    if foreground_color:
        base = BRIGHT_FOREGROUND_BASE if attr & BRIGHT else FOREGROUND_BASE
        codes.append(str(base + foreground_color - 1))
    background_color = (attr >> BACKGROUND_SHIFT) & COLOR_MASK
    if background_color:
        codes.append(str(40 + background_color - 1))
    return f"{CSI}{';'.join(codes)}m"


def _cursor_sequence(cursor: tuple[int, int] | None) -> str:
    if cursor is None:
        return HIDE_CURSOR
    y, x = cursor
    return f"{CSI}{y + 1};{x + 1}H{SHOW_CURSOR}"
