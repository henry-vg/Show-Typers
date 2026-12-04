import unicodedata
from collections.abc import Callable, Iterable, Sequence

from show_typers.config import TextOptions

PUNCTUATION_CATEGORY = "P"
NUMBER_CATEGORY = "N"
SYMBOL_CATEGORY = "S"
SYMBOLS_IN_PUNCTUATION_CATEGORY = frozenset("@#%&*/\\_")


def is_punctuation(char: str) -> bool:
    return _in_category(char, PUNCTUATION_CATEGORY) and not is_symbol(char)


def is_number(char: str) -> bool:
    return _in_category(char, NUMBER_CATEGORY)


def is_symbol(char: str) -> bool:
    """Caracteres da categoria Unicode de símbolos e os que o Unicode classifica como
    pontuação, mas que são usados como símbolos (`@#%&*/\\_`)."""
    return _in_category(char, SYMBOL_CATEGORY) or char in SYMBOLS_IN_PUNCTUATION_CATEGORY


def strip_diacritics(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text)
    without_marks = "".join(char for char in decomposed if not unicodedata.combining(char))
    return unicodedata.normalize("NFC", without_marks)


def strip_punctuation(text: str) -> str:
    return _replace_with_space(text, is_punctuation)


def strip_numbers(text: str) -> str:
    return _replace_with_space(text, is_number)


def strip_symbols(text: str) -> str:
    return _replace_with_space(text, is_symbol)


def prepare_vocabulary(words: Sequence[str], options: TextOptions) -> list[str]:
    """Remove das palavras o que as opções desligadas excluem. Pontuação, números e símbolos
    viram espaço, separando as partes em palavras (`guarda-chuva` → `guarda chuva`).
    Descarta as entradas que ficam vazias e as duplicatas resultantes, preservando a ordem."""
    prepared: Iterable[str] = words
    if not options.punctuation:
        prepared = map(strip_punctuation, prepared)
    if not options.numbers:
        prepared = map(strip_numbers, prepared)
    if not options.symbols:
        prepared = map(strip_symbols, prepared)
    if not options.diacritics:
        prepared = map(strip_diacritics, prepared)
    if not options.capitals:
        prepared = map(str.lower, prepared)
    return list(dict.fromkeys(" ".join(word.split()) for word in prepared if word.strip()))


def _in_category(char: str, category: str) -> bool:
    return unicodedata.category(char).startswith(category)


def _replace_with_space(text: str, should_replace: Callable[[str], bool]) -> str:
    return "".join(" " if should_replace(char) else char for char in text)
