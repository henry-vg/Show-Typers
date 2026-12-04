from dataclasses import dataclass

from show_typers.consistency import Consistency
from show_typers.stats import SessionStats


@dataclass(frozen=True)
class RoundResult:
    """Métricas de uma rodada concluída."""

    stats: SessionStats
    consistency: Consistency
