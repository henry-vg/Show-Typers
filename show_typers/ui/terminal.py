from dataclasses import dataclass
from typing import Protocol

Key = str | int

BLOCKING = -1


@dataclass(frozen=True)
class Palette:
    correct: int
    incorrect: int
    missed: int
    accent: int
    secondary: int
    muted: int
    ghost: int
    ghost_error: int
    ghost_caret: int


class Terminal(Protocol):
    """Interface pela qual as telas desenham e leem teclas."""

    palette: Palette

    @property
    def size(self) -> tuple[int, int]: ...

    def clear(self) -> None: ...

    def write(self, y: int, x: int, text: str, attr: int = 0) -> None: ...

    def write_centered(self, y: int, text: str, attr: int = 0) -> None: ...

    def refresh(self, cursor: tuple[int, int] | None = None) -> None: ...

    def read_key(self, timeout_ms: int = BLOCKING) -> Key | None: ...
