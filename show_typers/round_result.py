from collections.abc import Sequence
from dataclasses import dataclass

from show_typers.consistency import Consistency, compute_consistency
from show_typers.keystrokes import KeystrokeEvent
from show_typers.session import TypingSession
from show_typers.stats import SessionStats, compute_stats
from show_typers.timeline import TimelinePoint, build_timeline


@dataclass(frozen=True)
class RoundResult:
    """Métricas de uma rodada concluída."""

    stats: SessionStats
    consistency: Consistency


def measure_round(
    session: TypingSession, events: Sequence[KeystrokeEvent]
) -> tuple[RoundResult, list[TimelinePoint]]:
    """Resultado de uma rodada concluída, a partir da sessão e das teclas dela, e a linha
    do tempo usada para calculá-lo."""
    timeline = build_timeline(events, session.elapsed_seconds)
    result = RoundResult(compute_stats(session), compute_consistency(events, timeline))
    return result, timeline
