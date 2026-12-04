from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum, auto

from show_typers.config import SessionConfig
from show_typers.limits import LimitMode
from show_typers.round_result import RoundResult
from show_typers.stats import CharacterCounts
from show_typers.timeline import TimelinePoint
from show_typers.ui.chart import ChartStyle, render_wpm_chart
from show_typers.ui.keys import ENTER_KEYS, ESCAPE, LEFT_KEYS, RIGHT_KEYS, TAB
from show_typers.ui.layout import wrap_lines
from show_typers.ui.menu import Selection, confirm_quit, draw_horizontal_options
from show_typers.ui.terminal import Palette, Terminal

HINT = "←/→ select · enter confirm"
MAX_CHART_WIDTH = 100
MIN_CHART_HEIGHT = 5
MAX_CHART_HEIGHT = 18
HORIZONTAL_MARGIN = 4
VERTICAL_MARGIN = 1
STATS_COLUMN_GAP = 4
TITLE_BLOCK_ROWS = 2
STAT_ROWS = 2
PREVIOUS_STAT_ROWS = 1
STATS_GAP_ROWS = 1
PREVIOUS_PREFIX = "vs "
CHART_GAP_ROWS = 1
ACTIONS_BLOCK_ROWS = 3


class ResultsAction(Enum):
    REPEAT = auto()
    NEXT = auto()
    MENU = auto()
    QUIT = auto()


ACTIONS = tuple(ResultsAction)
DANGEROUS_ACTIONS = frozenset({ACTIONS.index(ResultsAction.QUIT)})


@dataclass(frozen=True)
class _StatColumn:
    label: str
    value: str
    previous: str | None

    @property
    def width(self) -> int:
        return max(len(self.label), len(self.value), len(self.previous or ""))


def show_results(
    terminal: Terminal,
    result: RoundResult,
    previous: RoundResult | None,
    timeline: Sequence[TimelinePoint],
    config: SessionConfig,
) -> ResultsAction:
    """Tela final. Com `previous`, cada métrica mostra embaixo o valor da rodada anterior,
    para comparação."""
    selection = Selection(len(ACTIONS))
    while True:
        _draw(terminal, result, previous, timeline, config, selection.index)
        key = terminal.read_key()
        if key in ENTER_KEYS:
            action = ACTIONS[selection.index]
            if action is not ResultsAction.QUIT or confirm_quit(terminal):
                return action
        elif key == TAB:
            return ResultsAction.NEXT
        elif key == ESCAPE:
            return ResultsAction.MENU
        elif key in LEFT_KEYS:
            selection.previous()
        elif key in RIGHT_KEYS:
            selection.next()


def _draw(
    terminal: Terminal,
    result: RoundResult,
    previous: RoundResult | None,
    timeline: Sequence[TimelinePoint],
    config: SessionConfig,
    selected: int,
) -> None:
    height, width = terminal.size
    palette = terminal.palette
    columns = _stat_columns(result, previous, config.limit.mode)
    stat_lines = wrap_lines(
        [column.width for column in columns], width - HORIZONTAL_MARGIN, gap=STATS_COLUMN_GAP
    )
    line_rows = STAT_ROWS + (PREVIOUS_STAT_ROWS if previous else 0) + STATS_GAP_ROWS
    stats_rows = line_rows * len(stat_lines)
    fixed_rows = TITLE_BLOCK_ROWS + stats_rows + ACTIONS_BLOCK_ROWS
    chart_width = min(MAX_CHART_WIDTH, width - HORIZONTAL_MARGIN)
    chart_height = min(MAX_CHART_HEIGHT, height - 2 * VERTICAL_MARGIN - fixed_rows - CHART_GAP_ROWS)
    chart_cells = (
        render_wpm_chart(timeline, chart_width, chart_height)
        if chart_height >= MIN_CHART_HEIGHT
        else []
    )
    chart_rows = chart_height + CHART_GAP_ROWS if chart_cells else 0
    top = max(0, (height - fixed_rows - chart_rows) // 2)
    stats_top = top + TITLE_BLOCK_ROWS
    chart_top = stats_top + stats_rows
    actions_top = chart_top + chart_rows

    terminal.clear()
    terminal.write_centered(top, config.title, palette.muted)
    for line_number, line in enumerate(stat_lines):
        _draw_stat_line(
            terminal, [columns[index] for index in line], stats_top + line_number * line_rows
        )
    chart_left = (width - chart_width) // 2
    styles = _chart_styles(palette)
    for cell in chart_cells:
        terminal.write(
            chart_top + cell.row, chart_left + cell.column, cell.text, styles[cell.style]
        )
    action_labels = [action.name.lower() for action in ACTIONS]
    draw_horizontal_options(terminal, actions_top, action_labels, selected, DANGEROUS_ACTIONS)
    terminal.write_centered(actions_top + 2, HINT, palette.muted)
    terminal.refresh()


def _stat_columns(
    result: RoundResult, previous: RoundResult | None, mode: LimitMode
) -> list[_StatColumn]:
    values = _stat_values(result, mode)
    if previous is None:
        return [_StatColumn(label, value, None) for label, value in values]
    previous_values = [value for _, value in _stat_values(previous, mode)]
    return [
        _StatColumn(label, value, f"{PREVIOUS_PREFIX}{previous_value}")
        for (label, value), previous_value in zip(values, previous_values, strict=True)
    ]


def _stat_values(result: RoundResult, mode: LimitMode) -> list[tuple[str, str]]:
    """Rótulo e valor de cada métrica. O tempo gasto só aparece no modo por palavras, porque
    no modo por tempo a duração já está no título."""
    stats, consistency = result.stats, result.consistency
    values = [
        ("words per minute", f"{stats.wpm:.1f}"),
        ("raw", f"{stats.raw_wpm:.1f}"),
        ("accuracy", f"{stats.accuracy:.1f}%"),
        ("consistency", f"{consistency.burst:.1f}% (key {consistency.key:.1f}%)"),
        ("correct/incorrect/extra/missed", _format_characters(stats.characters)),
    ]
    if mode is LimitMode.WORDS:
        values.append(("time", f"{stats.elapsed_seconds:.1f}s"))
    return values


def _draw_stat_line(terminal: Terminal, columns: Sequence[_StatColumn], y: int) -> None:
    """Desenha métricas lado a lado: o rótulo de cada uma sobre o seu valor e, se houver, o
    valor da rodada anterior embaixo, centralizados na coluna."""
    palette = terminal.palette
    total_width = sum(column.width for column in columns) + STATS_COLUMN_GAP * (len(columns) - 1)
    x = max(0, (terminal.size[1] - total_width) // 2)
    for column in columns:
        terminal.write(y, x, column.label.center(column.width), palette.muted)
        terminal.write(y + 1, x, column.value.center(column.width), palette.accent)
        if column.previous is not None:
            terminal.write(y + 2, x, column.previous.center(column.width), palette.muted)
        x += column.width + STATS_COLUMN_GAP


def _format_characters(characters: CharacterCounts) -> str:
    return f"{characters.correct}/{characters.incorrect}/{characters.extra}/{characters.missed}"


def _chart_styles(palette: Palette) -> dict[ChartStyle, int]:
    return {
        ChartStyle.AXIS: palette.muted,
        ChartStyle.LABEL: palette.muted,
        ChartStyle.LINE: palette.accent,
        ChartStyle.RAW: palette.secondary,
        ChartStyle.BURST: palette.muted,
        ChartStyle.ERROR: palette.incorrect,
    }
