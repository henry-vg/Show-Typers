from collections.abc import Collection, Sequence

from show_typers.ui.keys import (
    BACKSPACE_KEYS,
    DIGIT_KEYS,
    DOWN_KEYS,
    ENTER_KEYS,
    ESCAPE,
    UP_KEYS,
)
from show_typers.ui.terminal import Key, Terminal

APP_TITLE_LINES = (
    "╔═╗ ╦ ╦ ╔═╗ ╦ ╦   ═╦═ ╦ ╦ ╔═╗ ╔═╗ ╦═╗ ╔═╗",
    "╚═╗ ╠═╣ ║ ║ ║║║    ║  ╚╦╝ ╠═╝ ╠═  ╠╦╝ ╚═╗",
    "╚═╝ ╩ ╩ ╚═╝ ╚╩╝    ╩   ╩  ╩   ╚═╝ ╩╚═ ╚═╝",
)
OPTIONS_HINT = "↑/↓ select · enter confirm · esc back"
QUITTABLE_OPTIONS_HINT = "↑/↓ select · enter confirm"
PROMPT_HINT = "enter confirm · esc back"
CONFIRM_HINT = "enter confirm · any other key cancels"
NOTICE_HINT = "press any key"
QUIT_QUESTION = "quit show typers?"
QUIT_HINT = "esc quit"
LEAVE_QUESTION = "leave the room?"
LEAVE_HINT = "esc leave"
HINT_SEPARATOR = " · "
SELECTED_MARKER = "> "
UNSELECTED_MARKER = "  "
HORIZONTAL_GAP = "   "


class Selection:
    """Índice selecionado em uma lista circular de opções."""

    def __init__(self, size: int, index: int = 0) -> None:
        self.size = size
        self.index = index

    def previous(self) -> None:
        self.index = (self.index - 1) % self.size

    def next(self) -> None:
        self.index = (self.index + 1) % self.size


def select_option(
    terminal: Terminal,
    title: str,
    options: Sequence[str],
    initial: int = 0,
    *,
    escape_quits: bool = False,
) -> int | None:
    """Menu de opções. `esc` retorna None: com `escape_quits`, só depois de o usuário
    confirmar que quer sair do programa."""
    selection = Selection(len(options), initial)
    while True:
        _draw_options(terminal, title, options, selection.index, escape_quits)
        key = terminal.read_key()
        if key in ENTER_KEYS:
            return selection.index
        if key == ESCAPE and (not escape_quits or confirm_quit(terminal)):
            return None
        if key in UP_KEYS:
            selection.previous()
        elif key in DOWN_KEYS:
            selection.next()


def prompt_positive_int(terminal: Terminal, title: str, max_digits: int) -> int | None:
    digits = ""
    while True:
        _draw_prompt(terminal, title, digits)
        key = terminal.read_key()
        if key == ESCAPE:
            return None
        if key in ENTER_KEYS and digits and int(digits) > 0:
            return int(digits)
        if key in BACKSPACE_KEYS:
            digits = digits[:-1]
        elif key in DIGIT_KEYS and len(digits) < max_digits:
            digits += key


def show_notice(terminal: Terminal, message: str) -> None:
    """Mostra `message` em destaque de erro até o usuário apertar uma tecla."""
    _draw_message(terminal, message, terminal.palette.incorrect, NOTICE_HINT)
    terminal.read_key()


def draw_quit_hint(terminal: Terminal, y: int, hint: str) -> None:
    draw_danger_hint(terminal, y, hint, QUIT_HINT)


def draw_leave_hint(terminal: Terminal, y: int, hint: str) -> None:
    draw_danger_hint(terminal, y, hint, LEAVE_HINT)


def draw_danger_hint(terminal: Terminal, y: int, hint: str, danger_hint: str) -> None:
    """Desenha `hint` centralizado, seguido de `danger_hint` (a dica de uma ação destrutiva)
    em vermelho de perigo."""
    _, width = terminal.size
    palette = terminal.palette
    prefix = hint + HINT_SEPARATOR if hint else ""
    x = max(0, (width - len(prefix) - len(danger_hint)) // 2)
    terminal.write(y, x, prefix, palette.muted)
    terminal.write(y, x + len(prefix), danger_hint, palette.danger)


def confirm(terminal: Terminal, question: str) -> bool:
    """Pede confirmação para uma ação destrutiva: só `enter` confirma; qualquer outra tecla
    cancela."""
    _draw_message(terminal, question, terminal.palette.danger, CONFIRM_HINT)
    return terminal.read_key() in ENTER_KEYS


def confirm_quit(terminal: Terminal) -> bool:
    return confirm(terminal, QUIT_QUESTION)


def confirm_leave(terminal: Terminal) -> bool:
    return confirm(terminal, LEAVE_QUESTION)


def draw_app_title(terminal: Terminal, top: int) -> int:
    """Desenha o título como um bloco centralizado e retorna a linha seguinte a ele."""
    _, width = terminal.size
    left = max(0, (width - max(len(line) for line in APP_TITLE_LINES)) // 2)
    for offset, line in enumerate(APP_TITLE_LINES):
        terminal.write(top + offset, left, line, terminal.palette.accent)
    return top + len(APP_TITLE_LINES)


def option_width(labels: Sequence[str]) -> int:
    return len(SELECTED_MARKER) + max(len(label) for label in labels)


def draw_vertical_options(
    terminal: Terminal,
    top: int,
    left: int,
    labels: Sequence[str],
    selected: int | None,
) -> None:
    for index, label in enumerate(labels):
        item = _render_option(terminal, label, index == selected, is_dangerous=False)
        terminal.write(top + index, left, *item)


def draw_horizontal_options(
    terminal: Terminal,
    y: int,
    labels: Sequence[str],
    selected: int,
    dangerous: Collection[int] = (),
) -> None:
    """Desenha as opções lado a lado, centralizadas. As de índice em `dangerous` usam as
    cores de perigo."""
    _, width = terminal.size
    items = [
        _render_option(terminal, label, index == selected, index in dangerous)
        for index, label in enumerate(labels)
    ]
    total_width = sum(len(text) for text, _ in items) + len(HORIZONTAL_GAP) * (len(items) - 1)
    x = max(0, (width - total_width) // 2)
    for text, attr in items:
        terminal.write(y, x, text, attr)
        x += len(text) + len(HORIZONTAL_GAP)


def _render_option(
    terminal: Terminal, label: str, is_selected: bool, is_dangerous: bool
) -> tuple[str, int]:
    palette = terminal.palette
    if is_selected:
        attr = palette.danger_selected if is_dangerous else palette.accent
        return f"{SELECTED_MARKER}{label}", attr
    return f"{UNSELECTED_MARKER}{label}", palette.danger if is_dangerous else palette.text


def player_label(name: str) -> str:
    """Nome do jogador com uma margem de cada lado, para o fundo da cor dele."""
    return f" {name} "


def is_printable(key: Key) -> bool:
    return isinstance(key, str) and key.isprintable()


def _draw_message(terminal: Terminal, message: str, attr: int, hint: str) -> None:
    height, _ = terminal.size
    top = max(0, (height - len(APP_TITLE_LINES) - 4) // 2)

    terminal.clear()
    message_top = draw_app_title(terminal, top) + 1
    terminal.write_centered(message_top, message, attr)
    terminal.write_centered(message_top + 2, hint, terminal.palette.muted)
    terminal.refresh()


def _draw_options(
    terminal: Terminal,
    title: str,
    options: Sequence[str],
    selected: int,
    escape_quits: bool,
) -> None:
    height, width = terminal.size
    palette = terminal.palette
    left = max(0, (width - option_width([title, *options])) // 2)
    content_height = len(APP_TITLE_LINES) + len(options) + 4
    top = max(0, (height - content_height) // 2)

    terminal.clear()
    title_top = draw_app_title(terminal, top) + 1
    terminal.write(title_top, left, title, palette.muted)
    draw_vertical_options(terminal, title_top + 1, left, options, selected)
    hint_top = title_top + 2 + len(options)
    if escape_quits:
        draw_quit_hint(terminal, hint_top, QUITTABLE_OPTIONS_HINT)
    else:
        terminal.write_centered(hint_top, OPTIONS_HINT, palette.muted)
    terminal.refresh()


def _draw_prompt(terminal: Terminal, title: str, digits: str) -> None:
    height, width = terminal.size
    palette = terminal.palette
    top = max(0, (height - len(APP_TITLE_LINES) - 4) // 2)
    prompt = f"{title}: "
    left = max(0, (width - len(prompt)) // 2)

    terminal.clear()
    prompt_top = draw_app_title(terminal, top) + 1
    terminal.write(prompt_top, left, prompt, palette.muted)
    terminal.write(prompt_top, left + len(prompt), digits, palette.accent)
    terminal.write_centered(prompt_top + 2, PROMPT_HINT, palette.muted)
    terminal.refresh(cursor=(prompt_top, left + len(prompt) + len(digits)))
