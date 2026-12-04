import math
from collections.abc import Iterator
from dataclasses import dataclass
from enum import StrEnum
from itertools import islice
from typing import Protocol

from show_typers.session import TypingSession


class LimitMode(StrEnum):
    TIME = "time"
    WORDS = "words"


class SessionLimit(Protocol):
    """Condição de término de um teste. Cada modo de jogo implementa este protocolo."""

    @property
    def mode(self) -> LimitMode: ...

    @property
    def label(self) -> str: ...

    def restrict_words(self, words: Iterator[str]) -> Iterator[str]: ...

    def is_reached(self, session: TypingSession) -> bool: ...

    def describe_progress(self, session: TypingSession) -> str: ...


@dataclass(frozen=True)
class TimeLimit:
    seconds: int

    def __post_init__(self) -> None:
        if self.seconds <= 0:
            raise ValueError("Time limit must be positive")

    @property
    def mode(self) -> LimitMode:
        return LimitMode.TIME

    @property
    def label(self) -> str:
        return f"{self.seconds}s"

    def restrict_words(self, words: Iterator[str]) -> Iterator[str]:
        return words

    def is_reached(self, session: TypingSession) -> bool:
        return session.elapsed_seconds >= self.seconds

    def describe_progress(self, session: TypingSession) -> str:
        remaining = max(0, math.ceil(self.seconds - session.elapsed_seconds))
        return f"{remaining:0{len(str(self.seconds))}d}s"


@dataclass(frozen=True)
class WordLimit:
    count: int

    def __post_init__(self) -> None:
        if self.count <= 0:
            raise ValueError("Word limit must be positive")

    @property
    def mode(self) -> LimitMode:
        return LimitMode.WORDS

    @property
    def label(self) -> str:
        return f"{self.count} words"

    def restrict_words(self, words: Iterator[str]) -> Iterator[str]:
        return islice(words, self.count)

    def is_reached(self, session: TypingSession) -> bool:
        """A rodada termina ao encerrar a última palavra com espaço ou ao digitá-la
        corretamente."""
        if session.current_index >= self.count:
            return True
        is_last_word = session.current_index == self.count - 1
        return is_last_word and session.current_input == session.current_word

    def describe_progress(self, session: TypingSession) -> str:
        done = min(session.current_index, self.count)
        return f"{done:0{len(str(self.count))}d}/{self.count}"
