import random
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Protocol

from show_typers.limits import SessionLimit


@dataclass(frozen=True)
class TextOptions:
    """Opções de texto exibidas como toggles na tela inicial, na ordem dos campos."""

    punctuation: bool = False
    numbers: bool = False
    symbols: bool = False
    capitals: bool = False
    diacritics: bool = True


class WordSource(Protocol):
    """Origem das palavras de um teste, exibida na lista de dicionários. Fontes com o mesmo
    `group` aparecem juntas, sob o nome do grupo."""

    @property
    def label(self) -> str: ...

    @property
    def group(self) -> str | None: ...

    def word_stream(
        self, options: TextOptions, rng: random.Random | None = None
    ) -> Iterator[str]: ...


@dataclass(frozen=True)
class SessionConfig:
    word_source: WordSource
    limit: SessionLimit
    text_options: TextOptions

    @property
    def title(self) -> str:
        names = (self.word_source.group, self.word_source.label, self.limit.label)
        return " · ".join(name for name in names if name)
