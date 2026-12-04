from collections.abc import Sequence
from enum import Enum, auto

from show_typers.config import SessionConfig
from show_typers.consistency import Consistency
from show_typers.limits import LimitMode
from show_typers.stats import CharacterCounts, SessionStats
from show_typers.timeline import TimelinePoint
from show_typers.ui.chart import ChartStyle, render_wpm_chart
from show_typers.ui.keys import ENTER_KEYS, ESCAPE, LEFT_KEYS, RIGHT_KEYS, TAB
from show_typers.ui.layout import wrap_lines
from show_typers.ui.menu import Selection, draw_horizontal_options
from show_typers.ui.terminal import Palette, Terminal

HINT = "←/→ select · enter confirm"
MAX_CHART_WIDTH = 100
MIN_CHART_HEIGHT = 5
MAX_CHART_HEIGHT = 18
HORIZONTAL_MARGIN = 4
VERTICAL_MARGIN = 1
STATS_COLUMN_GAP = 4
TITLE_BLOCK_ROWS = 2
STATS_LINE_ROWS = 3
CHART_GAP_ROWS = 1
ACTIONS_BLOCK_ROWS = 3


class ResultsAction(Enum):
    REPEAT = auto()
    NEXT = auto()
    MENU = auto()
    QUIT = auto()


ACTIONS = tuple(ResultsAction)


def show_results(
    terminal: Terminal,
    stats: SessionStats,
    consistency: Consistency,
    timeline: Sequence[TimelinePoint],
    config: SessionConfig,
) -> ResultsAction:
    selection = Selection(len(ACTIONS))
    while True:
        _draw(terminal, stats, consistency, timeline, config, selection.index)
        key = terminal.read_key()
        if key in ENTER_KEYS:
            return ACTIONS[selection.index]
        if key == TAB:
            return ResultsAction.NEXT
        if key == ESCAPE:
            return ResultsAction.MENU
        if key in LEFT_KEYS:
            selection.previous()
        elif key in RIGHT_KEYS:
            selection.next()


def _draw(
    terminal: Terminal,
    stats: SessionStats,
    consistency: Consistency,
    timeline: Sequence[TimelinePoint],
    config: SessionConfig,
    selected: int,
) -> None:
    height, width = terminal.size
    palette = terminal.palette
    columns = _stat_columns(stats, consistency, config.limit.mode)
    stat_lines = wrap_lines(
        [_column_width(column) for column in columns],
        width - HORIZONTAL_MARGIN,
        gap=STATS_COLUMN_GAP,
    )
    stats_rows = STATS_LINE_ROWS * len(stat_lines)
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
            terminal, [columns[index] for index in line], stats_top + line_number * STATS_LINE_ROWS
        )
    chart_left = (width - chart_width) // 2
    styles = _chart_styles(palette)
    for cell in chart_cells:
        terminal.write(
            chart_top + cell.row, chart_left + cell.column, cell.text, styles[cell.style]
        )
    action_labels = [action.name.lower() for action in ACTIONS]
    draw_horizontal_options(terminal, actions_top, action_labels, selected)
    terminal.write_centered(actions_top + 2, HINT, palette.muted)
    terminal.refresh()


def _stat_columns(
    stats: SessionStats, consistency: Consistency, mode: LimitMode
) -> list[tuple[str, str]]:
    """Métricas exibidas. O tempo gasto só aparece no modo por palavras, porque no modo por
    tempo a duração já está no título."""
    columns = [
        ("words per minute", f"{stats.wpm:.1f}"),
        ("raw", f"{stats.raw_wpm:.1f}"),
        ("accuracy", f"{stats.accuracy:.1f}%"),
        ("consistency", f"{consistency.burst:.1f}% (key {consistency.key:.1f}%)"),
        ("correct/incorrect/extra/missed", _format_characters(stats.characters)),
    ]
    if mode is LimitMode.WORDS:
        columns.append(("time", f"{stats.elapsed_seconds:.1f}s"))
    return columns


def _column_width(column: tuple[str, str]) -> int:
    label, value = column
    return max(len(label), len(value))


def _draw_stat_line(terminal: Terminal, columns: Sequence[tuple[str, str]], y: int) -> None:
    """Desenha métricas lado a lado: o rótulo de cada uma sobre o seu valor, centralizados
    na coluna."""
    widths = [_column_width(column) for column in columns]
    total_width = sum(widths) + STATS_COLUMN_GAP * (len(columns) - 1)
    x = max(0, (terminal.size[1] - total_width) // 2)
    for (label, value), column_width in zip(columns, widths, strict=True):
        terminal.write(y, x, label.center(column_width), terminal.palette.muted)
        terminal.write(y + 1, x, value.center(column_width), terminal.palette.accent)
        x += column_width + STATS_COLUMN_GAP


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
