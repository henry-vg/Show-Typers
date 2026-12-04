import unicodedata
from collections.abc import Iterable, Sequence

from show_typers.config import TextOptions


def strip_diacritics(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text)
    without_marks = "".join(char for char in decomposed if not unicodedata.combining(char))
    return unicodedata.normalize("NFC", without_marks)


def prepare_vocabulary(words: Sequence[str], options: TextOptions) -> list[str]:
    """Aplica as opções de diacríticos e maiúsculas e remove as duplicatas resultantes,
    preservando a ordem."""
    prepared: Iterable[str] = words
    if not options.diacritics:
        prepared = map(strip_diacritics, prepared)
    if not options.capitals:
        prepared = map(str.lower, prepared)
    return list(dict.fromkeys(prepared))
