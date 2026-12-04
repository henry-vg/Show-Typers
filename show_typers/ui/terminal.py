from dataclasses import dataclass
from typing import Protocol

Key = str | int

BLOCKING = -1


@dataclass(frozen=True)
class Palette:
    """Atributos de cada papel visual: `text` para o conteúdo, `muted` para títulos, rótulos
    e dicas, `accent` para números e seleção, `correct`/`incorrect`/`missed` para o resultado
    da digitação, `secondary`/`ghost*` para o que vem de outra fonte (raw, fantasma),
    `danger`/`danger_selected` para ações destrutivas, como sair, e `players` para as cores
    que os jogadores escolhem numa corrida, em fundo colorido."""

    text: int
    correct: int
    incorrect: int
    missed: int
    accent: int
    secondary: int
    muted: int
    ghost: int
    ghost_error: int
    ghost_caret: int
    danger: int
    danger_selected: int
    players: tuple[int, ...]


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
