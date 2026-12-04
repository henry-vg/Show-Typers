import pytest

from show_typers.ui.braille import BrailleCanvas, cell_of


def test_canvas_dimensions_in_dots():
    canvas = BrailleCanvas(columns=3, rows=2)

    assert (canvas.width, canvas.height) == (6, 8)


def test_empty_canvas_has_no_filled_cells():
    assert BrailleCanvas(2, 2).filled_cells() == []


@pytest.mark.parametrize(
    ("x", "y", "char"),
    [(0, 0, "⠁"), (1, 0, "⠈"), (0, 3, "⡀"), (1, 3, "⢀")],
)
def test_set_dot_maps_position_to_braille_bit(x, y, char):
    canvas = BrailleCanvas(1, 1)

    canvas.set_dot(x, y)

    assert canvas.filled_cells() == [(0, 0, char)]


def test_set_dot_combines_dots_in_the_same_cell():
    canvas = BrailleCanvas(1, 1)

    for y in range(4):
        canvas.set_dot(0, y)
        canvas.set_dot(1, y)

    assert canvas.filled_cells() == [(0, 0, "⣿")]


def test_set_dot_ignores_points_outside_canvas():
    canvas = BrailleCanvas(1, 1)

    for x, y in [(-1, 0), (2, 0), (0, -1), (0, 4)]:
        canvas.set_dot(x, y)

    assert canvas.filled_cells() == []


def test_draw_line_fills_every_cell_along_a_horizontal_line():
    canvas = BrailleCanvas(3, 1)

    canvas.draw_line(0, 0, 5, 0)

    assert canvas.filled_cells() == [(0, 0, "⠉"), (0, 1, "⠉"), (0, 2, "⠉")]


def test_draw_line_connects_diagonal_endpoints_in_any_direction():
    forward = BrailleCanvas(2, 2)
    backward = BrailleCanvas(2, 2)

    forward.draw_line(0, 7, 3, 0)
    backward.draw_line(3, 0, 0, 7)

    assert forward.filled_cells() == backward.filled_cells()
    assert {(row, column) for row, column, _ in forward.filled_cells()} == {
        (0, 1),
        (1, 0),
    }


def test_cell_of_returns_row_and_column_of_dot():
    assert cell_of(5, 9) == (2, 2)
