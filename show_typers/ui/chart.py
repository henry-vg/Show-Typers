import math
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum, auto
from itertools import pairwise

from show_typers.timeline import TimelinePoint
from show_typers.ui.braille import DOTS_PER_COLUMN, DOTS_PER_ROW, BrailleCanvas, cell_of

Y_STEP = 10
MIN_PLOT_WIDTH = 10
MIN_PLOT_HEIGHT = 2
X_AXIS_ROWS = 2
LEGEND_ROWS = 1
X_TICK_STEPS = (1, 2, 5, 10, 15, 30, 60, 120, 300, 600)
MIN_TICK_SPACING = 5
VERTICAL_AXIS = "│"
HORIZONTAL_AXIS = "─"
LEFT_ORIGIN = "└"
RIGHT_ORIGIN = "┘"
ERROR_MARKER = "•"
LEGEND_LINE = "──"
LEGEND_GAP = "  "


class ChartStyle(Enum):
    AXIS = auto()
    LABEL = auto()
    LINE = auto()
    RAW = auto()
    BURST = auto()
    ERROR = auto()


@dataclass(frozen=True)
class ChartCell:
    row: int
    column: int
    text: str
    style: ChartStyle


@dataclass(frozen=True)
class _Plot:
    """Área de desenho entre os eixos, em células, e sua escala horizontal."""

    left: int
    width: int
    height: int
    second_count: int

    @property
    def dot_width(self) -> int:
        return self.width * DOTS_PER_COLUMN

    @property
    def dot_height(self) -> int:
        return self.height * DOTS_PER_ROW

    def dot_x(self, second: int) -> int:
        if self.second_count == 1:
            return 0
        return round((second - 1) * (self.dot_width - 1) / (self.second_count - 1))

    def dot_y(self, value: float, value_max: int) -> int:
        return (self.dot_height - 1) - round(
            min(value, value_max) / value_max * (self.dot_height - 1)
        )


def render_wpm_chart(timeline: Sequence[TimelinePoint], width: int, height: int) -> list[ChartCell]:
    """Desenha o WPM e o WPM bruto acumulados e o burst de cada segundo como linhas, na
    escala do eixo esquerdo, e os erros de cada segundo como marcadores, na escala do eixo
    direito, com uma legenda abaixo.

    As células são relativas ao canto superior esquerdo da área width × height, na ordem em
    que devem ser desenhadas. Retorna lista vazia sem dados ou sem espaço suficiente.
    """
    if not timeline:
        return []
    wpm_max = _wpm_axis_max(timeline)
    errors_max = max(1, max(point.errors for point in timeline))
    wpm_labels = (wpm_max, wpm_max // 2, 0)
    error_labels = (errors_max, errors_max // 2, 0)
    wpm_label_width = max(len(str(value)) for value in wpm_labels)
    error_label_width = max(len(str(value)) for value in error_labels)

    left_axis = wpm_label_width + 1
    right_axis = width - error_label_width - 2
    plot = _Plot(
        left=left_axis + 1,
        width=right_axis - left_axis - 1,
        height=height - X_AXIS_ROWS - LEGEND_ROWS,
        second_count=len(timeline),
    )
    if plot.width < MIN_PLOT_WIDTH or plot.height < MIN_PLOT_HEIGHT:
        return []

    cells = _axes(plot, left_axis, right_axis)
    cells += _y_labels(plot, wpm_labels, wpm_max, column=0, width=wpm_label_width, align_right=True)
    cells += _y_labels(
        plot, error_labels, errors_max, column=right_axis + 2, width=error_label_width
    )
    cells += _line(plot, [point.burst_wpm for point in timeline], wpm_max, ChartStyle.BURST)
    cells += _line(plot, [point.raw_wpm for point in timeline], wpm_max, ChartStyle.RAW)
    cells += _line(plot, [point.wpm for point in timeline], wpm_max, ChartStyle.LINE)
    cells += [_error_marker(plot, point, errors_max) for point in timeline if point.errors]
    cells += _x_labels(plot, right_limit=right_axis + 1, row=plot.height + 1)
    cells += _legend(plot.left, row=plot.height + X_AXIS_ROWS, width=width)
    return cells


def _wpm_axis_max(timeline: Sequence[TimelinePoint]) -> int:
    highest = max(max(point.wpm, point.raw_wpm, point.burst_wpm) for point in timeline)
    return max(Y_STEP, math.ceil(highest / Y_STEP) * Y_STEP)


def _axes(plot: _Plot, left_axis: int, right_axis: int) -> list[ChartCell]:
    cells = []
    for row in range(plot.height):
        cells.append(ChartCell(row, left_axis, VERTICAL_AXIS, ChartStyle.AXIS))
        cells.append(ChartCell(row, right_axis, VERTICAL_AXIS, ChartStyle.AXIS))
    cells.append(ChartCell(plot.height, left_axis, LEFT_ORIGIN, ChartStyle.AXIS))
    cells.append(ChartCell(plot.height, plot.left, HORIZONTAL_AXIS * plot.width, ChartStyle.AXIS))
    cells.append(ChartCell(plot.height, right_axis, RIGHT_ORIGIN, ChartStyle.AXIS))
    return cells


def _y_labels(
    plot: _Plot,
    values: Sequence[int],
    value_max: int,
    column: int,
    width: int,
    align_right: bool = False,
) -> list[ChartCell]:
    """Rótulos de um eixo vertical, um por linha; valores que caem na mesma linha ficam com
    o primeiro."""
    label_rows: dict[int, str] = {}
    for value in values:
        row = cell_of(0, plot.dot_y(value, value_max))[0]
        label_rows.setdefault(row, str(value))
    return [
        ChartCell(row, column, label.rjust(width) if align_right else label, ChartStyle.LABEL)
        for row, label in label_rows.items()
    ]


def _line(
    plot: _Plot, values: Sequence[float], value_max: int, style: ChartStyle
) -> list[ChartCell]:
    canvas = BrailleCanvas(plot.width, plot.height)
    points = [
        (plot.dot_x(second), plot.dot_y(value, value_max))
        for second, value in enumerate(values, start=1)
    ]
    canvas.set_dot(*points[0])
    for start, end in pairwise(points):
        canvas.draw_line(*start, *end)
    return [
        ChartCell(row, plot.left + column, char, style)
        for row, column, char in canvas.filled_cells()
    ]


def _error_marker(plot: _Plot, point: TimelinePoint, errors_max: int) -> ChartCell:
    row, column = cell_of(plot.dot_x(point.second), plot.dot_y(point.errors, errors_max))
    return ChartCell(row, plot.left + column, ERROR_MARKER, ChartStyle.ERROR)


def _x_labels(plot: _Plot, right_limit: int, row: int) -> list[ChartCell]:
    """Rótulos do primeiro e do último segundo e, entre eles, de passos regulares que não se
    sobreponham. Nenhum rótulo passa de `right_limit`."""

    def label_cell(second: int) -> ChartCell:
        label = str(second)
        dot_column = cell_of(plot.dot_x(second), 0)[1]
        column = min(plot.left + dot_column, right_limit - len(label))
        return ChartCell(row, column, label, ChartStyle.LABEL)

    step = next(
        (
            step
            for step in X_TICK_STEPS
            if plot.second_count / step * MIN_TICK_SPACING <= plot.width
        ),
        X_TICK_STEPS[-1],
    )
    last = label_cell(plot.second_count)
    cells = []
    occupied_until = -1
    for second in sorted({1, *range(step, plot.second_count, step)}):
        cell = label_cell(second)
        if cell.column <= occupied_until or cell.column + len(cell.text) >= last.column:
            continue
        cells.append(cell)
        occupied_until = cell.column + len(cell.text)
    return [*cells, last]


def _legend(left: int, row: int, width: int) -> list[ChartCell]:
    """Itens da legenda lado a lado; os que não cabem na largura são omitidos."""
    items = [
        (f"{LEGEND_LINE} wpm", ChartStyle.LINE),
        (f"{LEGEND_LINE} raw", ChartStyle.RAW),
        (f"{LEGEND_LINE} burst", ChartStyle.BURST),
        (f"{ERROR_MARKER} errors", ChartStyle.ERROR),
    ]
    cells = []
    column = left
    for text, style in items:
        if column + len(text) > width:
            break
        cells.append(ChartCell(row, column, text, style))
        column += len(text) + len(LEGEND_GAP)
    return cells
