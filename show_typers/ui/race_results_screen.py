from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import Enum, auto

from show_typers.limits import LimitMode
from show_typers.round_result import RoundResult
from show_typers.ui.keys import ENTER_KEYS, ESCAPE
from show_typers.ui.layout import wrap_lines
from show_typers.ui.menu import confirm_leave, draw_leave_hint, player_label
from show_typers.ui.metrics import Metric, metrics_for
from show_typers.ui.terminal import Palette, Terminal

TICK_MS = 50
POSITION_HEADER = "#"
PLAYER_HEADER = "player"
PLAYER_COLUMN = 1
FIXED_COLUMNS = (0, PLAYER_COLUMN)
RUNNING = "typing…"
COLUMN_GAP = 3
HORIZONTAL_MARGIN = 4
HINT = "enter back to room"
TITLE_ROWS = 2
CONTINUATION_ROWS = 2
DIVIDER = "─"
DIVIDER_ROWS = 1
HINT_GAP_ROWS = 1
HINT_ROWS = 1


@dataclass(frozen=True)
class Standing:
    """Um jogador na classificação. `result` só existe depois que ele termina; até lá,
    `wpm` é o parcial."""

    name: str
    color: int
    wpm: float
    result: RoundResult | None


class RaceResultsAction(Enum):
    ROOM = auto()
    LEAVE = auto()


Cell = tuple[str, int]


def show_race_results(
    terminal: Terminal,
    title: str,
    mode: LimitMode,
    standings: Callable[[], Sequence[Standing]],
) -> RaceResultsAction:
    """Classificação da corrida, na ordem recebida e atualizada a cada TICK_MS enquanto há
    jogadores correndo, com as métricas de cada um no modo `mode`. Sair da sala pede
    confirmação."""
    while True:
        _draw(terminal, title, metrics_for(mode), standings())
        key = terminal.read_key(TICK_MS)
        if key in ENTER_KEYS:
            return RaceResultsAction.ROOM
        if key == ESCAPE and confirm_leave(terminal):
            return RaceResultsAction.LEAVE


def _draw(
    terminal: Terminal, title: str, metrics: Sequence[Metric], standings: Sequence[Standing]
) -> None:
    """Desenha um bloco por jogador, separados por uma divisória, cada um com o seu
    cabeçalho. As métricas que não cabem na linha do jogador continuam abaixo dela, em pares
    de linhas com os rótulos e os valores, recuados até a coluna do jogador; quem ainda corre
    só tem a linha principal."""
    height, width = terminal.size
    palette = terminal.palette
    header = [(POSITION_HEADER, palette.muted), (PLAYER_HEADER, palette.muted)]
    header += [(metric.label, palette.muted) for metric in metrics]
    rows = [
        _row(position, standing, metrics, palette) for position, standing in enumerate(standings, 1)
    ]
    widths = [max(len(row[column][0]) for row in [header, *rows]) for column in range(len(header))]
    indent = widths[0] + COLUMN_GAP
    main, continuations = _columns(widths, width - HORIZONTAL_MARGIN, indent)
    table_width = max(
        [_width(widths, main), *(indent + _width(widths, line) for line in continuations)]
    )
    left = max(0, (width - table_width) // 2)
    heights = [
        1 + 1 + (len(continuations) * CONTINUATION_ROWS if standing.result else 0)
        for standing in standings
    ]
    table_height = sum(heights) + max(0, len(heights) - 1) * DIVIDER_ROWS
    content_height = TITLE_ROWS + table_height + HINT_GAP_ROWS + HINT_ROWS
    top = max(0, (height - content_height) // 2)

    terminal.clear()
    terminal.write_centered(top, title, palette.muted)
    y = top + TITLE_ROWS
    for index, (row, standing) in enumerate(zip(rows, standings, strict=True)):
        if index:
            terminal.write(y, left, DIVIDER * table_width, palette.muted)
            y += DIVIDER_ROWS
        _draw_row(terminal, y, left, header, widths, main)
        _draw_row(terminal, y + 1, left, row, widths, main)
        y += 2
        if standing.result is None:
            continue
        for line in continuations:
            _draw_row(terminal, y, left + indent, header, widths, line)
            _draw_row(terminal, y + 1, left + indent, row, widths, line)
            y += CONTINUATION_ROWS
    draw_leave_hint(terminal, y + HINT_GAP_ROWS, HINT)
    terminal.refresh()


def _row(
    position: int, standing: Standing, metrics: Sequence[Metric], palette: Palette
) -> list[Cell]:
    """Linha de um jogador. Quem ainda corre mostra o WPM parcial e `typing…` no lugar das
    demais métricas."""
    name = (player_label(standing.name), palette.players[standing.color])
    if standing.result is None:
        running = [f"{standing.wpm:.1f}", RUNNING, *[""] * (len(metrics) - 2)]
        return [(str(position), palette.muted), name, *((text, palette.muted) for text in running)]
    values = [(metric.format(standing.result), palette.accent) for metric in metrics]
    return [(str(position), palette.accent), name, *values]


def _columns(
    widths: Sequence[int], max_width: int, indent: int
) -> tuple[list[int], list[list[int]]]:
    """Colunas da linha principal (posição, jogador e as métricas que cabem depois deles) e
    as das linhas de continuação, que começam `indent` colunas à direita."""
    first_metric = len(FIXED_COLUMNS)
    metric_widths = widths[first_metric:]
    available = max_width - _width(widths, FIXED_COLUMNS) - COLUMN_GAP
    fitting = len(wrap_lines(metric_widths, available, gap=COLUMN_GAP)[0])
    main = [*FIXED_COLUMNS, *range(first_metric, first_metric + fitting)]
    remaining = metric_widths[fitting:]
    if not remaining:
        return main, []
    lines = wrap_lines(remaining, max_width - indent, gap=COLUMN_GAP)
    offset = first_metric + fitting
    return main, [[offset + index for index in line] for line in lines]


def _width(widths: Sequence[int], columns: Sequence[int]) -> int:
    return sum(widths[column] for column in columns) + COLUMN_GAP * (len(columns) - 1)


def _draw_row(
    terminal: Terminal,
    y: int,
    x: int,
    row: Sequence[Cell],
    widths: Sequence[int],
    columns: Sequence[int],
) -> None:
    """Escreve as células das colunas dadas; o jogador fica alinhado à esquerda e as
    demais, à direita da coluna."""
    for column in columns:
        text, attr = row[column]
        aligned = text if column == PLAYER_COLUMN else text.rjust(widths[column])
        terminal.write(y, x, aligned, attr)
        x += widths[column] + COLUMN_GAP
