from collections.abc import Sequence
from dataclasses import dataclass

from show_typers.keystrokes import KeystrokeEvent, KeystrokeKind
from show_typers.stats import words_per_minute


@dataclass(frozen=True)
class TimelinePoint:
    second: int
    wpm: float
    raw_wpm: float
    burst_wpm: float
    errors: int


def build_timeline(
    events: Sequence[KeystrokeEvent], duration_seconds: float
) -> list[TimelinePoint]:
    """Gera uma amostra por segundo da rodada: o WPM e o WPM bruto acumulados ao fim do
    segundo, o burst (WPM bruto das teclas digitadas só naquele segundo) e os erros
    cometidos nele.

    A fração final do tempo é incorporada ao último segundo.
    """
    if duration_seconds <= 0:
        return []
    second_count = max(1, round(duration_seconds))

    errors = [0] * second_count
    typed_chars = [0] * second_count
    for event in events:
        bucket = min(int(event.elapsed_seconds), second_count - 1)
        if event.is_error:
            errors[bucket] += 1
        if event.kind is not KeystrokeKind.BACKSPACE:
            typed_chars[bucket] += 1

    points = []
    next_event = 0
    correct_chars = 0
    typed_until_end = 0
    for second in range(1, second_count + 1):
        end = duration_seconds if second == second_count else second
        while next_event < len(events) and events[next_event].elapsed_seconds <= end:
            event = events[next_event]
            correct_chars = event.correct_chars
            if event.kind is not KeystrokeKind.BACKSPACE:
                typed_until_end += 1
            next_event += 1
        points.append(
            TimelinePoint(
                second=second,
                wpm=words_per_minute(correct_chars, end),
                raw_wpm=words_per_minute(typed_until_end, end),
                burst_wpm=words_per_minute(typed_chars[second - 1], end - (second - 1)),
                errors=errors[second - 1],
            )
        )
    return points
