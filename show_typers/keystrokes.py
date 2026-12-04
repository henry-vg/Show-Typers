from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum


class KeystrokeKind(StrEnum):
    CHARACTER = "character"
    SPACE = "space"
    BACKSPACE = "backspace"


@dataclass(frozen=True)
class KeystrokeEvent:
    """Tecla processada pela sessão.

    `correct_chars` é o total de caracteres que contam para o WPM logo após a tecla.
    Backspace nunca é erro.
    """

    elapsed_seconds: float
    kind: KeystrokeKind
    char: str
    is_error: bool
    word_index: int
    correct_chars: int


KeystrokeListener = Callable[[KeystrokeEvent], None]
