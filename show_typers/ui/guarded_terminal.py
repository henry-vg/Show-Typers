import curses

from show_typers.ui.keys import INTERRUPT
from show_typers.ui.menu import confirm_quit
from show_typers.ui.terminal import BLOCKING, Key, Palette, Terminal


class QuitRequested(Exception):
    """O usuário confirmou que quer sair do programa."""


class GuardedTerminal:
    """`Terminal` que transforma o ctrl+c em um pedido de saída com confirmação, de modo
    que nenhuma tela precise tratá-lo. Confirmado, levanta `QuitRequested`; cancelado,
    devolve `curses.KEY_RESIZE`, que as telas ignoram e respondem redesenhando."""

    def __init__(self, terminal: Terminal) -> None:
        self._terminal = terminal

    @property
    def palette(self) -> Palette:
        return self._terminal.palette

    @property
    def size(self) -> tuple[int, int]:
        return self._terminal.size

    def clear(self) -> None:
        self._terminal.clear()

    def write(self, y: int, x: int, text: str, attr: int = 0) -> None:
        self._terminal.write(y, x, text, attr)

    def write_centered(self, y: int, text: str, attr: int = 0) -> None:
        self._terminal.write_centered(y, text, attr)

    def refresh(self, cursor: tuple[int, int] | None = None) -> None:
        self._terminal.refresh(cursor)

    def read_key(self, timeout_ms: int = BLOCKING) -> Key | None:
        key = self._terminal.read_key(timeout_ms)
        if key != INTERRUPT:
            return key
        if confirm_quit(self._terminal):
            raise QuitRequested
        return curses.KEY_RESIZE
