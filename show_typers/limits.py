import math
from dataclasses import dataclass
from typing import Protocol

from show_typers.session import TypingSession


class SessionLimit(Protocol):
    """Condição de término de um teste. Novos modos (ex.: por quantidade de palavras)
    implementam este protocolo."""

    @property
    def label(self) -> str: ...

    def is_reached(self, session: TypingSession) -> bool: ...

    def describe_progress(self, session: TypingSession) -> str: ...


@dataclass(frozen=True)
class TimeLimit:
    seconds: int

    def __post_init__(self) -> None:
        if self.seconds <= 0:
            raise ValueError("Time limit must be positive")

    @property
    def label(self) -> str:
        return f"{self.seconds}s"

    def is_reached(self, session: TypingSession) -> bool:
        return session.elapsed_seconds >= self.seconds

    def describe_progress(self, session: TypingSession) -> str:
        remaining = max(0, math.ceil(self.seconds - session.elapsed_seconds))
        return f"{remaining:0{len(str(self.seconds))}d}s"
