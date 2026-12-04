from collections.abc import Sequence
from enum import Enum, auto

from show_typers.config import SessionConfig
from show_typers.stats import CharacterCounts, SessionStats
from show_typers.timeline import TimelinePoint
from show_typers.ui.chart import ChartStyle, render_wpm_chart
from show_typers.ui.keys import ENTER_KEYS, ESCAPE, LEFT_KEYS, RIGHT_KEYS, TAB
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
STATS_BLOCK_ROWS = 3
CHART_GAP_ROWS = 1
ACTIONS_BLOCK_ROWS = 3
FIXED_ROWS = TITLE_BLOCK_ROWS + STATS_BLOCK_ROWS + ACTIONS_BLOCK_ROWS


class ResultsAction(Enum):
    REPEAT = auto()
    NEXT = auto()
    MENU = auto()
    QUIT = auto()


ACTIONS = tuple(ResultsAction)


def show_results(
    terminal: Terminal,
    stats: SessionStats,
    timeline: Sequence[TimelinePoint],
    config: SessionConfig,
) -> ResultsAction:
    selection = Selection(len(ACTIONS))
    while True:
        _draw(terminal, stats, timeline, config, selection.index)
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
    timeline: Sequence[TimelinePoint],
    config: SessionConfig,
    selected: int,
) -> None:
    height, width = terminal.size
    palette = terminal.palette
    chart_width = min(MAX_CHART_WIDTH, width - HORIZONTAL_MARGIN)
    chart_height = min(MAX_CHART_HEIGHT, height - 2 * VERTICAL_MARGIN - FIXED_ROWS - CHART_GAP_ROWS)
    chart_cells = (
        render_wpm_chart(timeline, chart_width, chart_height)
        if chart_height >= MIN_CHART_HEIGHT
        else []
    )
    chart_rows = chart_height + CHART_GAP_ROWS if chart_cells else 0
    top = max(0, (height - FIXED_ROWS - chart_rows) // 2)
    stats_top = top + TITLE_BLOCK_ROWS
    chart_top = stats_top + STATS_BLOCK_ROWS
    actions_top = chart_top + chart_rows

    terminal.clear()
    terminal.write_centered(top, config.title, palette.muted)
    _draw_stats(terminal, stats, stats_top)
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


def _draw_stats(terminal: Terminal, stats: SessionStats, y: int) -> None:
    """Desenha as métricas lado a lado: o rótulo de cada uma sobre o seu valor, centralizados
    na coluna."""
    columns = [
        ("words per minute", f"{stats.wpm:.1f}"),
        ("raw", f"{stats.raw_wpm:.1f}"),
        ("accuracy", f"{stats.accuracy:.1f}%"),
        ("correct/incorrect/extra/missed", _format_characters(stats.characters)),
    ]
    widths = [max(len(label), len(value)) for label, value in columns]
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
        ChartStyle.BURST: palette.muted,
        ChartStyle.ERROR: palette.incorrect,
    }
