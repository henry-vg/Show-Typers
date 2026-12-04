BRAILLE_BLANK = 0x2800
DOTS_PER_COLUMN = 2
DOTS_PER_ROW = 4
DOT_BITS = ((0x01, 0x08), (0x02, 0x10), (0x04, 0x20), (0x40, 0x80))


class BrailleCanvas:
    """Grade de pontos em que cada célula do terminal comporta 2×4 pontos braille.
    A origem (0, 0) é o canto superior esquerdo."""

    def __init__(self, columns: int, rows: int) -> None:
        self.columns = columns
        self.rows = rows
        self._cells = [[0] * columns for _ in range(rows)]

    @property
    def width(self) -> int:
        return self.columns * DOTS_PER_COLUMN

    @property
    def height(self) -> int:
        return self.rows * DOTS_PER_ROW

    def set_dot(self, x: int, y: int) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            bit = DOT_BITS[y % DOTS_PER_ROW][x % DOTS_PER_COLUMN]
            self._cells[y // DOTS_PER_ROW][x // DOTS_PER_COLUMN] |= bit

    def draw_line(self, x0: int, y0: int, x1: int, y1: int) -> None:
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        step_x = 1 if x0 < x1 else -1
        step_y = 1 if y0 < y1 else -1
        error = dx + dy
        while True:
            self.set_dot(x0, y0)
            if x0 == x1 and y0 == y1:
                return
            doubled_error = 2 * error
            if doubled_error >= dy:
                error += dy
                x0 += step_x
            if doubled_error <= dx:
                error += dx
                y0 += step_y

    def filled_cells(self) -> list[tuple[int, int, str]]:
        return [
            (row, column, chr(BRAILLE_BLANK + bits))
            for row, line in enumerate(self._cells)
            for column, bits in enumerate(line)
            if bits
        ]


def cell_of(x: int, y: int) -> tuple[int, int]:
    """Linha e coluna da célula que contém o ponto (x, y)."""
    return y // DOTS_PER_ROW, x // DOTS_PER_COLUMN
