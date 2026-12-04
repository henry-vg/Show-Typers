from collections.abc import Sequence
from enum import Enum, auto

from show_typers.word_comparison import CharState


class GhostState(Enum):
    TYPED = auto()
    INCORRECT = auto()


Cell = tuple[str, CharState | GhostState]


def overlay_ghost(
    cells: Sequence[tuple[str, CharState]], target: str, ghost_typed: str
) -> list[Cell]:
    """Marca os caracteres ainda não digitados que o fantasma já digitou, indicando se ele
    acertou ou errou cada um."""
    overlaid: list[Cell] = []
    for position, (char, state) in enumerate(cells):
        if state is CharState.PENDING and position < len(ghost_typed):
            is_correct = ghost_typed[position] == target[position]
            overlaid.append((char, GhostState.TYPED if is_correct else GhostState.INCORRECT))
        else:
            overlaid.append((char, state))
    return overlaid


def wrap_lines(widths: Sequence[int], max_width: int, gap: int = 1) -> list[list[int]]:
    """Distribui os índices dos itens em linhas, com `gap` colunas entre itens vizinhos. Um
    item mais largo que a linha fica sozinho nela."""
    lines: list[list[int]] = [[]]
    line_width = 0
    for index, width in enumerate(widths):
        width_with_word = line_width + gap + width if lines[-1] else width
        if lines[-1] and width_with_word > max_width:
            lines.append([index])
            line_width = width
        else:
            lines[-1].append(index)
            line_width = width_with_word
    return lines


def visible_window(
    lines: Sequence[list[int]], current_index: int, line_count: int
) -> Sequence[list[int]]:
    """Seleciona as linhas exibidas, mantendo a linha atual como segunda sempre que possível."""
    current_line = next((number for number, line in enumerate(lines) if current_index in line), 0)
    start = max(0, current_line - 1)
    return lines[start : start + line_count]


def scroll_start(start: int, visible: int, count: int, selected: int | None = None) -> int:
    """Primeiro item exibido de uma lista com espaço para `visible` itens. Mantém `start`, a
    não ser que precise rolar para mostrar `selected` ou para não deixar sobra no fim."""
    if selected is not None and selected < start:
        start = selected
    elif selected is not None and selected >= start + visible:
        start = selected - visible + 1
    return max(0, min(start, count - visible))
