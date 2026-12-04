from collections.abc import Sequence
from enum import Enum, auto

from show_typers.ghost import GhostReplay
from show_typers.limits import SessionLimit
from show_typers.session import TypingSession
from show_typers.stats import compute_stats
from show_typers.ui.keys import BACKSPACE_KEYS, ESCAPE, SHIFT_TAB, SPACE, TAB
from show_typers.ui.layout import Cell, GhostState, overlay_ghost, visible_window, wrap_lines
from show_typers.ui.terminal import Key, Palette, Terminal
from show_typers.word_comparison import CharState, compare_word

VISIBLE_LINES = 3
MAX_TEXT_WIDTH = 80
HORIZONTAL_MARGIN = 4
TICK_MS = 50
WPM_FIELD = "5.1f"
ACCURACY_FIELD = "5.1f"
HINT = "tab restart · shift+tab new · esc menu"
STATS_GAP = "   "


class TypingOutcome(Enum):
    FINISHED = auto()
    RESTART = auto()
    NEW = auto()
    ABORT = auto()


def run_typing_screen(
    terminal: Terminal,
    session: TypingSession,
    limit: SessionLimit,
    title: str,
    ghost: GhostReplay | None = None,
) -> TypingOutcome:
    """Executa a rodada até `limit` ser atingido. Uma tecla lida depois disso é descartada.
    Com `ghost`, a rodada anterior é reproduzida no mesmo ritmo, a partir da primeira
    tecla."""
    while True:
        if limit.is_reached(session):
            session.finish()
            return TypingOutcome.FINISHED
        if ghost is not None and session.is_started:
            ghost.advance_to(session.elapsed_seconds)
        _draw(terminal, session, limit, title, ghost)
        key = terminal.read_key(TICK_MS)
        if key is None or limit.is_reached(session):
            continue
        outcome = handle_key(session, key)
        if outcome is not None:
            return outcome


def handle_key(session: TypingSession, key: Key) -> TypingOutcome | None:
    if key == ESCAPE:
        return TypingOutcome.ABORT
    if key == TAB:
        return TypingOutcome.RESTART
    if key == SHIFT_TAB:
        return TypingOutcome.NEW
    if key in BACKSPACE_KEYS:
        session.backspace()
    elif key == SPACE:
        session.submit_word()
    elif isinstance(key, str) and key.isprintable():
        session.type_char(key)
    return None


def _draw(
    terminal: Terminal,
    session: TypingSession,
    limit: SessionLimit,
    title: str,
    ghost: GhostReplay | None,
) -> None:
    height, width = terminal.size
    palette = terminal.palette
    text_width = max(1, min(MAX_TEXT_WIDTH, width - HORIZONTAL_MARGIN))
    left = (width - text_width) // 2
    top = max(3, (height - VISIBLE_LINES) // 2)
    stats = compute_stats(session)
    live_stats = [
        (limit.describe_progress(session), ""),
        (f"{stats.wpm:{WPM_FIELD}}", " wpm"),
        (f"{stats.raw_wpm:{WPM_FIELD}}", " raw"),
        (f"{stats.accuracy:{ACCURACY_FIELD}}%", " accuracy"),
    ]

    terminal.clear()
    terminal.write(top - 3, left, title, palette.muted)
    _draw_live_stats(terminal, top - 2, left, live_stats)
    cursor = _draw_words(terminal, session, ghost, top, left, text_width)
    terminal.write(top + VISIBLE_LINES + 1, left, HINT, palette.muted)
    terminal.refresh(cursor)


def _draw_live_stats(terminal: Terminal, y: int, x: int, stats: Sequence[tuple[str, str]]) -> None:
    """Escreve cada métrica, um par (valor, unidade), com o valor em destaque e a unidade
    esmaecida, separadas por STATS_GAP."""
    palette = terminal.palette
    for value, unit in stats:
        terminal.write(y, x, value, palette.accent)
        x += len(value)
        if unit:
            terminal.write(y, x, unit, palette.muted)
            x += len(unit)
        x += len(STATS_GAP)


def _draw_words(
    terminal: Terminal,
    session: TypingSession,
    ghost: GhostReplay | None,
    top: int,
    left: int,
    text_width: int,
) -> tuple[int, int] | None:
    """Desenha as linhas visíveis e retorna a posição do cursor. O fantasma aparece nos
    caracteres que ele já digitou e com um cursor próprio."""
    palette = terminal.palette
    styles = _char_styles(palette)
    widths = [
        max(len(word), len(session.typed_text(index))) for index, word in enumerate(session.words)
    ]
    lines = wrap_lines(widths, text_width)
    cursor = None
    for row, line in enumerate(visible_window(lines, session.current_index, VISIBLE_LINES)):
        y = top + row
        x = left
        for index in line:
            typed = session.typed_text(index)
            committed = index < session.current_index
            target = session.words[index]
            comparison = compare_word(target, typed, committed)
            cells: Sequence[Cell] = (
                comparison
                if ghost is None
                else overlay_ghost(comparison, target, ghost.typed_text(index))
            )
            for offset, (char, state) in enumerate(cells):
                terminal.write(y, x + offset, char, styles[state])
            if ghost is not None and index == ghost.current_index:
                caret_offset = min(len(ghost.current_input), widths[index])
                char = cells[caret_offset][0] if caret_offset < len(cells) else " "
                terminal.write(y, x + caret_offset, char, palette.ghost_caret)
            if index == session.current_index:
                cursor = (y, x + len(typed))
            x += widths[index] + 1
    return cursor


def _char_styles(palette: Palette) -> dict[CharState | GhostState, int]:
    return {
        CharState.PENDING: palette.text,
        CharState.CORRECT: palette.correct,
        CharState.INCORRECT: palette.incorrect,
        CharState.EXTRA: palette.incorrect,
        CharState.MISSED: palette.missed,
        GhostState.TYPED: palette.ghost,
        GhostState.INCORRECT: palette.ghost_error,
    }
