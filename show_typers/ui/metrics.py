from collections.abc import Callable
from dataclasses import dataclass

from show_typers.limits import LimitMode
from show_typers.round_result import RoundResult
from show_typers.stats import CharacterCounts


@dataclass(frozen=True)
class Metric:
    """Uma métrica exibida de uma rodada: o rótulo e como formatar o valor."""

    label: str
    format: Callable[[RoundResult], str]


def _format_characters(characters: CharacterCounts) -> str:
    return f"{characters.correct}/{characters.incorrect}/{characters.extra}/{characters.missed}"


METRICS = (
    Metric("words per minute", lambda result: f"{result.stats.wpm:.1f}"),
    Metric("raw", lambda result: f"{result.stats.raw_wpm:.1f}"),
    Metric("accuracy", lambda result: f"{result.stats.accuracy:.1f}%"),
    Metric(
        "consistency",
        lambda result: f"{result.consistency.burst:.1f}% (key {result.consistency.key:.1f}%)",
    ),
    Metric(
        "correct/incorrect/extra/missed",
        lambda result: _format_characters(result.stats.characters),
    ),
)
TIME = Metric("time", lambda result: f"{result.stats.elapsed_seconds:.1f}s")


def metrics_for(mode: LimitMode) -> tuple[Metric, ...]:
    """Métricas de uma rodada no modo dado. O tempo gasto só aparece no modo por palavras,
    porque no modo por tempo a duração já está no título."""
    return (*METRICS, TIME) if mode is LimitMode.WORDS else METRICS
