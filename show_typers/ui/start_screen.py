import curses
from collections.abc import Callable, Sequence
from dataclasses import astuple, dataclass
from enum import Enum

from show_typers.ui.keys import BACKSPACE_KEYS, DIGIT_KEYS, ENTER_KEYS, ESCAPE, SHIFT_TAB, TAB
from show_typers.ui.menu import APP_TITLE_LINES, draw_app_title, is_printable, select_option
from show_typers.ui.terminal import Key, Terminal

START_TITLE = "PLAY"
MULTIPLAYER_TITLE = "MULTIPLAYER"
HOST_TITLE = "HOST ROOM"
JOIN_TITLE = "JOIN ROOM"
NAME_LABEL = "your name"
ADDRESS_LABEL = "server address"
PORT_LABEL = "port"
CODE_LABEL = "room code"
HOST_HINT = "↑/↓ field · enter host · esc back"
JOIN_HINT = "↑/↓ field · enter join · esc back"
MAX_ADDRESS_LENGTH = 64
MAX_PORT_DIGITS = 5
FIELD_WIDTH = 24
LABEL_GAP = "  "
NEXT_FIELD_KEYS = frozenset({curses.KEY_DOWN, TAB})
PREVIOUS_FIELD_KEYS = frozenset({curses.KEY_UP, SHIFT_TAB})


class StartAction(Enum):
    SINGLEPLAYER = "singleplayer"
    MULTIPLAYER = "multiplayer"


class MultiplayerAction(Enum):
    HOST = "host room"
    JOIN = "join room"


START_ACTIONS = tuple(StartAction)
MULTIPLAYER_ACTIONS = tuple(MultiplayerAction)


@dataclass(frozen=True)
class HostForm:
    """O que foi digitado no formulário de hospedar uma sala."""

    name: str = ""
    port: str = ""


@dataclass(frozen=True)
class JoinForm:
    """O que foi digitado no formulário de entrada numa sala."""

    name: str = ""
    address: str = ""
    port: str = ""
    code: str = ""


@dataclass(frozen=True)
class _Field:
    label: str
    max_length: int
    accepts: Callable[[Key], bool]


@dataclass(frozen=True)
class _Layout:
    title: str
    labels: Sequence[str]
    hint: str


HOST_LAYOUT = _Layout(HOST_TITLE, (NAME_LABEL, PORT_LABEL), HOST_HINT)
JOIN_LAYOUT = _Layout(JOIN_TITLE, (NAME_LABEL, ADDRESS_LABEL, PORT_LABEL, CODE_LABEL), JOIN_HINT)


def choose_start_action(terminal: Terminal) -> StartAction | None:
    """Menu inicial do app. `esc` sai, depois de confirmado, retornando None."""
    index = select_option(
        terminal, START_TITLE, [action.value for action in START_ACTIONS], escape_quits=True
    )
    return START_ACTIONS[index] if index is not None else None


def choose_multiplayer_action(terminal: Terminal) -> MultiplayerAction | None:
    """Menu do multiplayer. `esc` volta, retornando None."""
    labels = [action.value for action in MULTIPLAYER_ACTIONS]
    index = select_option(terminal, MULTIPLAYER_TITLE, labels)
    return MULTIPLAYER_ACTIONS[index] if index is not None else None


def prompt_host(
    terminal: Terminal, form: HostForm, notice: str | None, max_name_length: int
) -> HostForm | None:
    """Formulário de hospedar uma sala, com nome e porta. Funciona como `prompt_join`."""
    fields = (
        _Field(NAME_LABEL, max_name_length, is_printable),
        _Field(PORT_LABEL, MAX_PORT_DIGITS, DIGIT_KEYS.__contains__),
    )
    values = _fill(terminal, HOST_LAYOUT, fields, astuple(form), notice)
    return HostForm(*values) if values is not None else None


def prompt_join(
    terminal: Terminal,
    form: JoinForm,
    notice: str | None,
    max_name_length: int,
    code_digits: int,
) -> JoinForm | None:
    """Formulário de entrada numa sala, com nome, endereço e porta do servidor e código,
    começando com os valores de `form`. `notice`, se houver, aparece em destaque de erro.
    `enter` vai para o primeiro campo vazio ou, com todos preenchidos, retorna o
    formulário; `esc` volta, retornando None."""
    fields = (
        _Field(NAME_LABEL, max_name_length, is_printable),
        _Field(ADDRESS_LABEL, MAX_ADDRESS_LENGTH, is_printable),
        _Field(PORT_LABEL, MAX_PORT_DIGITS, DIGIT_KEYS.__contains__),
        _Field(CODE_LABEL, code_digits, DIGIT_KEYS.__contains__),
    )
    values = _fill(terminal, JOIN_LAYOUT, fields, astuple(form), notice)
    return JoinForm(*values) if values is not None else None


def show_host_status(terminal: Terminal, form: HostForm, status: str) -> None:
    """Mostra o formulário preenchido com `status` em andamento no lugar do aviso."""
    _draw(terminal, HOST_LAYOUT, astuple(form), None, (status, terminal.palette.accent))


def show_join_status(terminal: Terminal, form: JoinForm, status: str) -> None:
    """Mostra o formulário preenchido com `status` em andamento no lugar do aviso."""
    _draw(terminal, JOIN_LAYOUT, astuple(form), None, (status, terminal.palette.accent))


def _fill(
    terminal: Terminal,
    layout: _Layout,
    fields: Sequence[_Field],
    initial: Sequence[str],
    notice: str | None,
) -> list[str] | None:
    values = list(initial)
    focus = _first_empty(values) or 0
    while True:
        _draw(terminal, layout, values, focus, (notice, terminal.palette.incorrect))
        key = terminal.read_key()
        if key == ESCAPE:
            return None
        if key in ENTER_KEYS:
            empty = _first_empty(values)
            if empty is None:
                return [value.strip() for value in values]
            focus = empty
        elif key in NEXT_FIELD_KEYS:
            focus = (focus + 1) % len(fields)
        elif key in PREVIOUS_FIELD_KEYS:
            focus = (focus - 1) % len(fields)
        elif key in BACKSPACE_KEYS:
            values[focus] = values[focus][:-1]
        elif fields[focus].accepts(key) and len(values[focus]) < fields[focus].max_length:
            values[focus] += key


def _first_empty(values: Sequence[str]) -> int | None:
    return next((index for index, value in enumerate(values) if not value.strip()), None)


def _draw(
    terminal: Terminal,
    layout: _Layout,
    values: Sequence[str],
    focus: int | None,
    message: tuple[str | None, int],
) -> None:
    height, width = terminal.size
    palette = terminal.palette
    message_text, message_attr = message
    label_width = max(len(label) for label in layout.labels) + len(LABEL_GAP)
    left = max(0, (width - label_width - FIELD_WIDTH) // 2)
    message_rows = 2 if message_text else 0
    content_height = len(APP_TITLE_LINES) + len(layout.labels) + message_rows + 4
    top = max(0, (height - content_height) // 2)

    terminal.clear()
    title_top = draw_app_title(terminal, top) + 1
    terminal.write(title_top, left, layout.title, palette.muted)
    for index, (label, value) in enumerate(zip(layout.labels, values, strict=True)):
        label_attr = palette.accent if index == focus else palette.muted
        terminal.write(title_top + 1 + index, left, label, label_attr)
        terminal.write(title_top + 1 + index, left + label_width, value, palette.text)
    hint_top = title_top + 2 + len(layout.labels)
    if message_text:
        terminal.write_centered(hint_top, message_text, message_attr)
        hint_top += message_rows
    terminal.write_centered(hint_top, layout.hint, palette.muted)
    cursor = None
    if focus is not None:
        cursor = (title_top + 1 + focus, left + label_width + len(values[focus]))
    terminal.refresh(cursor=cursor)
