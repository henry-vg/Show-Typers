from show_typers.timeline import TimelinePoint
from show_typers.ui.chart import (
    ERROR_MARKER,
    HORIZONTAL_AXIS,
    LEFT_ORIGIN,
    RIGHT_ORIGIN,
    VERTICAL_AXIS,
    ChartStyle,
    render_wpm_chart,
)

WIDTH = 40
HEIGHT = 9
PLOT_HEIGHT = HEIGHT - 3
X_LABELS_ROW = PLOT_HEIGHT + 1
LEGEND_ROW = PLOT_HEIGHT + 2


def timeline(*wpms, raws=None, bursts=None, errors=None):
    raws = raws or list(wpms)
    bursts = bursts or [0] * len(wpms)
    errors = errors or [0] * len(wpms)
    return [
        TimelinePoint(second=index + 1, wpm=wpm, raw_wpm=raw, burst_wpm=burst, errors=error)
        for index, (wpm, raw, burst, error) in enumerate(
            zip(wpms, raws, bursts, errors, strict=True)
        )
    ]


def cells_with(cells, style, row=None):
    return [cell for cell in cells if cell.style is style and (row is None or cell.row == row)]


def plot_cells(cells, style):
    return [cell for cell in cells_with(cells, style) if cell.row < PLOT_HEIGHT]


def axis_columns(cells):
    verticals = [cell for cell in cells_with(cells, ChartStyle.AXIS) if cell.text == VERTICAL_AXIS]
    return sorted({cell.column for cell in verticals})


def y_labels(cells, on_left):
    return {
        cell.row: cell.text.strip()
        for cell in cells_with(cells, ChartStyle.LABEL)
        if cell.row < PLOT_HEIGHT and (cell.column == 0) == on_left
    }


def label_texts(cells, row):
    return [cell.text for cell in cells_with(cells, ChartStyle.LABEL, row)]


def test_render_wpm_chart_is_empty_without_points():
    assert render_wpm_chart([], WIDTH, HEIGHT) == []


def test_render_wpm_chart_is_empty_without_room():
    points = timeline(10, 20)

    assert render_wpm_chart(points, width=16, height=HEIGHT) == []
    assert render_wpm_chart(points, width=WIDTH, height=4) == []


def test_render_wpm_chart_draws_left_and_right_axes():
    cells = render_wpm_chart(timeline(10, 20), WIDTH, HEIGHT)

    left_column, right_column = axis_columns(cells)
    axes = cells_with(cells, ChartStyle.AXIS)
    for column in (left_column, right_column):
        rows = [cell.row for cell in axes if cell.text == VERTICAL_AXIS and cell.column == column]
        assert sorted(rows) == list(range(PLOT_HEIGHT))
    bottom = {cell.text[0]: cell for cell in axes if cell.row == PLOT_HEIGHT}
    assert bottom[LEFT_ORIGIN].column == left_column
    assert bottom[RIGHT_ORIGIN].column == right_column
    horizontal = bottom[HORIZONTAL_AXIS]
    assert horizontal.column == left_column + 1
    assert horizontal.column + len(horizontal.text) == right_column


def test_render_wpm_chart_left_scale_covers_wpm_and_burst():
    cells = render_wpm_chart(timeline(42, 57, bursts=[85, 60]), WIDTH, HEIGHT)

    labels = y_labels(cells, on_left=True)
    assert labels[0] == "90"
    assert labels[PLOT_HEIGHT - 1] == "0"
    assert "45" in labels.values()


def test_render_wpm_chart_left_scale_covers_raw():
    cells = render_wpm_chart(timeline(42, 57, raws=[85, 60]), WIDTH, HEIGHT)

    assert y_labels(cells, on_left=True)[0] == "90"


def test_render_wpm_chart_left_scale_has_minimum_when_wpm_is_zero():
    cells = render_wpm_chart(timeline(0, 0), WIDTH, HEIGHT)

    assert y_labels(cells, on_left=True)[0] == "10"


def test_render_wpm_chart_right_scale_counts_errors():
    cells = render_wpm_chart(timeline(50, 50, errors=[4, 0]), WIDTH, HEIGHT)

    labels = y_labels(cells, on_left=False)
    assert labels[0] == "4"
    assert labels[PLOT_HEIGHT - 1] == "0"
    assert "2" in labels.values()


def test_render_wpm_chart_right_scale_is_one_without_errors():
    cells = render_wpm_chart(timeline(50, 50), WIDTH, HEIGHT)

    assert sorted(y_labels(cells, on_left=False).values()) == ["0", "1"]


def test_render_wpm_chart_right_labels_fit_in_the_width():
    cells = render_wpm_chart(timeline(50, 50, errors=[12, 0]), WIDTH, HEIGHT)

    assert all(cell.column + len(cell.text) <= WIDTH for cell in cells)


def test_render_wpm_chart_draws_wpm_line_across_the_plot():
    cells = render_wpm_chart(timeline(0, 60), WIDTH, HEIGHT)

    line = plot_cells(cells, ChartStyle.LINE)
    left_column, right_column = axis_columns(cells)
    assert min(cell.column for cell in line) == left_column + 1
    assert max(cell.column for cell in line) == right_column - 1
    assert {cell.row for cell in line} >= {0, PLOT_HEIGHT - 1}


def test_render_wpm_chart_draws_burst_then_raw_then_wpm_line():
    cells = render_wpm_chart(timeline(30, 30, raws=[40, 50], bursts=[60, 0]), WIDTH, HEIGHT)

    burst = plot_cells(cells, ChartStyle.BURST)
    raw = plot_cells(cells, ChartStyle.RAW)
    line = plot_cells(cells, ChartStyle.LINE)
    assert {cell.row for cell in burst} >= {0, PLOT_HEIGHT - 1}
    assert raw
    assert max(cells.index(cell) for cell in burst) < min(cells.index(cell) for cell in raw)
    assert max(cells.index(cell) for cell in raw) < min(cells.index(cell) for cell in line)


def test_render_wpm_chart_draws_single_point():
    cells = render_wpm_chart(timeline(30), WIDTH, HEIGHT)

    assert len(plot_cells(cells, ChartStyle.LINE)) == 1


def test_render_wpm_chart_places_errors_at_height_of_their_count():
    cells = render_wpm_chart(timeline(50, 50, 50, errors=[1, 0, 3]), WIDTH, HEIGHT)

    first, last = sorted(plot_cells(cells, ChartStyle.ERROR), key=lambda cell: cell.column)
    assert (first.text, last.text) == (ERROR_MARKER, ERROR_MARKER)
    assert last.row == 0
    assert 0 < first.row < PLOT_HEIGHT


def test_render_wpm_chart_draws_errors_after_lines():
    cells = render_wpm_chart(timeline(50, 50, bursts=[50, 50], errors=[2, 0]), WIDTH, HEIGHT)

    [marker] = plot_cells(cells, ChartStyle.ERROR)
    lines = [
        cell
        for style in (ChartStyle.LINE, ChartStyle.RAW, ChartStyle.BURST)
        for cell in plot_cells(cells, style)
    ]
    assert cells.index(marker) > max(cells.index(cell) for cell in lines)


def test_render_wpm_chart_labels_seconds_without_overlap_inside_the_plot():
    cells = render_wpm_chart(timeline(*[50] * 60), WIDTH, HEIGHT)

    x_labels = cells_with(cells, ChartStyle.LABEL, X_LABELS_ROW)
    right_column = axis_columns(cells)[1]
    assert x_labels[0].text == "1"
    assert x_labels[-1].text == "60"
    assert all(
        previous.column + len(previous.text) < current.column
        for previous, current in zip(x_labels, x_labels[1:], strict=False)
    )
    assert all(cell.column + len(cell.text) <= right_column + 1 for cell in x_labels)


def test_render_wpm_chart_labels_every_second_when_there_is_room():
    cells = render_wpm_chart(timeline(10, 20, 30), WIDTH, HEIGHT)

    assert label_texts(cells, X_LABELS_ROW) == ["1", "2", "3"]


def test_render_wpm_chart_always_labels_last_second():
    cells = render_wpm_chart(timeline(*[50] * 17), WIDTH, HEIGHT)

    assert label_texts(cells, X_LABELS_ROW)[-1] == "17"


def test_render_wpm_chart_labels_single_second_once():
    assert label_texts(render_wpm_chart(timeline(30), WIDTH, HEIGHT), X_LABELS_ROW) == ["1"]


def test_render_wpm_chart_draws_legend_with_series_styles():
    cells = render_wpm_chart(timeline(10, 20), WIDTH, HEIGHT)

    legend = [(cell.text, cell.style) for cell in cells if cell.row == LEGEND_ROW]
    assert legend == [
        ("── wpm", ChartStyle.LINE),
        ("── raw", ChartStyle.RAW),
        ("── burst", ChartStyle.BURST),
        ("• errors", ChartStyle.ERROR),
    ]


def test_render_wpm_chart_omits_legend_items_that_do_not_fit():
    cells = render_wpm_chart(timeline(10, 20), width=30, height=HEIGHT)

    legend = [cell.text for cell in cells if cell.row == LEGEND_ROW]
    assert legend == ["── wpm", "── raw", "── burst"]
