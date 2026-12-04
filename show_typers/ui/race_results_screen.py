from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import Enum, auto

from show_typers.ui.keys import ENTER_KEYS, ESCAPE
from show_typers.ui.terminal import Palette, Terminal

TICK_MS = 50
HEADERS = ("#", "player", "wpm", "accuracy", "time")
NAME_COLUMN = HEADERS.index("player")
RUNNING = "typing…"
COLUMN_GAP = 3
HINT = "enter back to room · esc leave"
HEADER_ROWS = 4
FOOTER_ROWS = 3


@dataclass(frozen=True)
class Standing:
    """Um jogador na classificação. `accuracy` e `elapsed_seconds` só existem depois que ele
    termina; até lá, `wpm` é o parcial."""

    name: str
    color: int
    wpm: float
    accuracy: float | None
    elapsed_seconds: float | None


class RaceResultsAction(Enum):
    ROOM = auto()
    LEAVE = auto()


Cell = tuple[str, int]


def show_race_results(
    terminal: Terminal, title: str, standings: Callable[[], Sequence[Standing]]
) -> RaceResultsAction:
    """Classificação da corrida, na ordem recebida e atualizada a cada TICK_MS enquanto há
    jogadores correndo."""
    while True:
        _draw(terminal, title, standings())
        key = terminal.read_key(TICK_MS)
        if key in ENTER_KEYS:
            return RaceResultsAction.ROOM
        if key == ESCAPE:
            return RaceResultsAction.LEAVE


def _draw(terminal: Terminal, title: str, standings: Sequence[Standing]) -> None:
    height, width = terminal.size
    palette = terminal.palette
    header = [(text, palette.muted) for text in HEADERS]
    rows = [_row(position, standing, palette) for position, standing in enumerate(standings, 1)]
    widths = [max(len(row[column][0]) for row in [header, *rows]) for column in range(len(HEADERS))]
    table_width = sum(widths) + COLUMN_GAP * (len(widths) - 1)
    left = max(0, (width - table_width) // 2)
    top = max(0, (height - HEADER_ROWS - len(rows) - FOOTER_ROWS) // 2)

    terminal.clear()
    terminal.write_centered(top, title, palette.muted)
    for offset, row in enumerate([header, *rows]):
        _draw_row(terminal, top + 2 + offset, left, row, widths)
    terminal.write_centered(top + HEADER_ROWS + len(rows) + 1, HINT, palette.muted)
    terminal.refresh()


def _row(position: int, standing: Standing, palette: Palette) -> list[Cell]:
    name = (f" {standing.name} ", palette.players[standing.color])
    if standing.accuracy is None or standing.elapsed_seconds is None:
        return [
            (str(position), palette.muted),
            name,
            (f"{standing.wpm:.1f}", palette.muted),
            (RUNNING, palette.muted),
            ("", palette.muted),
        ]
    return [
        (str(position), palette.accent),
        name,
        (f"{standing.wpm:.1f}", palette.accent),
        (f"{standing.accuracy:.1f}%", palette.accent),
        (f"{standing.elapsed_seconds:.1f}s", palette.accent),
    ]


def _draw_row(
    terminal: Terminal, y: int, x: int, row: Sequence[Cell], widths: Sequence[int]
) -> None:
    """Escreve as células da linha; as numéricas ficam alinhadas à direita da coluna."""
    for column, ((text, attr), column_width) in enumerate(zip(row, widths, strict=True)):
        aligned = text if column == NAME_COLUMN else text.rjust(column_width)
        terminal.write(y, x, aligned, attr)
        x += column_width + COLUMN_GAP
