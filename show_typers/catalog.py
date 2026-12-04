from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from show_typers.config import WordSource
from show_typers.dictionaries import DictionaryError, DictionaryRepository
from show_typers.random_characters import RandomCharacters
from show_typers.source_groups import entry_name

DEFAULT_WORDS_DIR = Path(__file__).resolve().parent.parent / "words"
DEFAULT_SOURCE_NAME = "Portuguese"


class NoDictionariesError(DictionaryError):
    def __init__(self, directory: Path) -> None:
        super().__init__(f"No dictionaries found in {directory}")


@dataclass(frozen=True)
class Catalog:
    """Fontes de palavras oferecidas na tela inicial e a que já vem selecionada."""

    word_sources: tuple[WordSource, ...]
    default_index: int


def load_catalog(words_dir: Path) -> Catalog:
    """Os dicionários de `words_dir`, seguidos do Random, com Portuguese selecionado."""
    dictionaries = DictionaryRepository(words_dir).list_all()
    if not dictionaries:
        raise NoDictionariesError(words_dir)
    word_sources = (*dictionaries, RandomCharacters())
    return Catalog(word_sources, find_source_index(word_sources, DEFAULT_SOURCE_NAME))


def find_source_index(word_sources: Sequence[WordSource], name: str) -> int:
    """Posição da primeira fonte exibida com o nome dado na lista de dicionários (o grupo ou,
    sem grupo, o rótulo), sem diferenciar maiúsculas; a primeira fonte, se nenhuma tiver
    esse nome."""
    names = [entry_name(source).casefold() for source in word_sources]
    return names.index(name.casefold()) if name.casefold() in names else 0
