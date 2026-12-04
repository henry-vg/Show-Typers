from enum import Enum

from show_typers.ui.keys import DOWN_KEYS, ENTER_KEYS, ESCAPE, UP_KEYS
from show_typers.ui.menu import (
    APP_TITLE_LINES,
    Selection,
    confirm_quit,
    draw_app_title,
    draw_quit_hint,
    draw_vertical_options,
    option_width,
    prompt_positive_int,
)
from show_typers.ui.terminal import Terminal

TITLE = "PLAY"
HINT = "↑/↓ select · enter confirm"
CODE_PROMPT = "room code"


class LobbyAction(Enum):
    CREATE = "create room"
    JOIN = "join room"
    SOLO = "solo"
    QUIT = "quit"


ACTIONS = tuple(LobbyAction)
DANGEROUS_ACTIONS = frozenset({ACTIONS.index(LobbyAction.QUIT)})


def choose_lobby_action(terminal: Terminal, greeting: str, notice: str | None) -> LobbyAction:
    """Menu de entrada do servidor. `notice`, se houver, aparece em destaque de erro (por
    exemplo, quando a sala pedida não existe). Sair, pela opção ou por `esc`, pede
    confirmação."""
    selection = Selection(len(ACTIONS))
    while True:
        _draw(terminal, greeting, notice, selection.index)
        key = terminal.read_key()
        action = ACTIONS[selection.index] if key in ENTER_KEYS else None
        if key == ESCAPE:
            action = LobbyAction.QUIT
        if action is not None and (action is not LobbyAction.QUIT or confirm_quit(terminal)):
            return action
        if key in UP_KEYS:
            selection.previous()
        elif key in DOWN_KEYS:
            selection.next()


def prompt_room_code(terminal: Terminal, digits: int) -> int | None:
    return prompt_positive_int(terminal, CODE_PROMPT, digits)


def _draw(terminal: Terminal, greeting: str, notice: str | None, selected: int) -> None:
    height, width = terminal.size
    palette = terminal.palette
    labels = [action.value for action in ACTIONS]
    left = max(0, (width - option_width([TITLE, *labels])) // 2)
    content_height = len(APP_TITLE_LINES) + len(labels) + 7
    top = max(0, (height - content_height) // 2)

    terminal.clear()
    greeting_top = draw_app_title(terminal, top) + 1
    terminal.write_centered(greeting_top, greeting, palette.text)
    title_top = greeting_top + 2
    terminal.write(title_top, left, TITLE, palette.muted)
    draw_vertical_options(terminal, title_top + 1, left, labels, selected, DANGEROUS_ACTIONS)
    notice_top = title_top + 2 + len(labels)
    if notice:
        terminal.write_centered(notice_top, notice, palette.incorrect)
    draw_quit_hint(terminal, notice_top + 2, HINT)
    terminal.refresh()
