import json
import random
import re
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from show_typers.config import TextOptions
from show_typers.word_generator import build_word_stream

DICTIONARY_PATTERN = "*.json"
DEFAULT_LABEL = "default"
DIGIT_RUNS = re.compile(r"(\d+)")


class DictionaryError(Exception):
    pass


class InvalidDictionaryError(DictionaryError):
    def __init__(self, path: Path, reason: str) -> None:
        super().__init__(f"Invalid dictionary {path.name}: {reason}")


@dataclass(frozen=True)
class Dictionary:
    label: str
    words: tuple[str, ...]
    group: str | None = None

    def word_stream(self, options: TextOptions, rng: random.Random | None = None) -> Iterator[str]:
        return build_word_stream(self.words, options, rng)


class DictionaryRepository:
    """Lê os dicionários em JSON de um diretório. Chaves desconhecidas são ignoradas.

    Os dicionários são ordenados pelo nome exibido na lista (o grupo ou, sem grupo, o
    rótulo) e, dentro de um grupo, pelo rótulo, com o rótulo "default" em primeiro. A
    ordenação é natural: números nos nomes são comparados pelo valor (`2k` antes de `10k`).
    """

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def list_all(self) -> list[Dictionary]:
        if not self._directory.is_dir():
            return []
        dictionaries = [_parse(path) for path in self._directory.glob(DICTIONARY_PATTERN)]
        return sorted(dictionaries, key=_sort_key)


def _parse(path: Path) -> Dictionary:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise InvalidDictionaryError(path, f"unreadable JSON ({error})") from error
    if not isinstance(data, dict):
        raise InvalidDictionaryError(path, "expected a JSON object")

    label = data.get("label")
    if not isinstance(label, str) or not label.strip():
        raise InvalidDictionaryError(path, "'label' must be a non-empty string")

    group = data.get("group")
    if group is not None and (not isinstance(group, str) or not group.strip()):
        raise InvalidDictionaryError(path, "'group' must be a non-empty string")

    words = data.get("words")
    if not isinstance(words, list) or not all(isinstance(word, str) for word in words):
        raise InvalidDictionaryError(path, "'words' must be a list of strings")
    normalized = tuple(_normalize(word) for word in words if word.strip())
    if not normalized:
        raise InvalidDictionaryError(path, "'words' has no words")

    return Dictionary(
        label=_normalize(label),
        words=normalized,
        group=_normalize(group) if group is not None else None,
    )


NaturalKey = tuple[tuple[bool, int, str], ...]


def _sort_key(dictionary: Dictionary) -> tuple[NaturalKey, bool, NaturalKey]:
    return (
        natural_key(dictionary.group or dictionary.label),
        not is_default_label(dictionary.label),
        natural_key(dictionary.label),
    )


def natural_key(text: str) -> NaturalKey:
    """Chave de ordenação que compara os trechos de dígitos pelo valor e o resto como texto,
    sem diferenciar maiúsculas. Na mesma posição, um número vem antes de um texto."""
    return tuple(
        (False, int(piece), "") if piece.isdigit() else (True, 0, piece)
        for piece in DIGIT_RUNS.split(text.casefold())
        if piece
    )


def is_default_label(label: str) -> bool:
    return label.strip().lower() == DEFAULT_LABEL


def _normalize(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(text.split()))
