import math
import statistics
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

from show_typers.keystrokes import KeystrokeEvent
from show_typers.timeline import TimelinePoint

MILLISECONDS_PER_SECOND = 1000


@dataclass(frozen=True)
class Consistency:
    burst: float
    key: float


def compute_consistency(
    events: Sequence[KeystrokeEvent], timeline: Sequence[TimelinePoint]
) -> Consistency:
    """Constância da rodada, calculada como no monkeytype: a do burst de cada segundo,
    arredondado para inteiro, e a do intervalo entre teclas consecutivas, em milissegundos."""
    return Consistency(
        burst=consistency_of([round_half_up(point.burst_wpm) for point in timeline]),
        key=consistency_of(keypress_spacing(events)),
    )


def consistency_of(values: Sequence[float]) -> float:
    """Converte o coeficiente de variação (desvio padrão populacional ÷ média) em uma
    porcentagem, em que 100 é nenhuma variação. Sem valores ou com média zero, é 0."""
    if not values:
        return 0.0
    mean = statistics.fmean(values)
    if mean == 0:
        return 0.0
    return round(kogasa(statistics.pstdev(values) / mean), 2)


def kogasa(coefficient_of_variation: float) -> float:
    cov = coefficient_of_variation
    return 100 * (1 - math.tanh(cov + cov**3 / 3 + cov**5 / 5))


def keypress_spacing(events: Sequence[KeystrokeEvent]) -> list[float]:
    return [
        (current.elapsed_seconds - previous.elapsed_seconds) * MILLISECONDS_PER_SECOND
        for previous, current in pairwise(events)
    ]


def round_half_up(value: float) -> int:
    return math.floor(value + 0.5)
