import math
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum, auto
from typing import Protocol

from show_typers.ui.keys import ENTER_KEYS, ESCAPE, LEFT_KEYS, RIGHT_KEYS
from show_typers.ui.menu import (
    APP_TITLE_LINES,
    confirm_leave,
    draw_app_title,
    draw_leave_hint,
    player_label,
)
from show_typers.ui.terminal import Palette, Terminal

TICK_MS = 50
ROOM_LABEL = "ROOM "
SERVER_LABEL = "server "
PLAYERS_TITLE = "PLAYERS"
HOST_MARK = " host"
YOU_MARK = " (you)"
HOST_HINT = "←/→ color · enter start · c config"
CONFIGURE_KEY = "c"
GUEST_HINT = "←/→ color"
WAITING_FOR_HOST = "waiting for the host to start"
RACE_IN_PROGRESS = "race in progress"
COUNTDOWN_TEMPLATE = "starting in {seconds}"
CONTENT_ROWS = 11


@dataclass(frozen=True)
class RoomPlayerView:
    name: str
    color: int
    is_host: bool
    is_you: bool


@dataclass(frozen=True)
class RoomView:
    """O que a sala de espera mostra. `can_manage` indica que o jogador pode iniciar a
    corrida e mudar a configuração; `seconds_to_start` existe durante a contagem
    regressiva; `race_started` indica que a corrida do jogador começou e a tela deve sair."""

    code: int
    title: str
    players: Sequence[RoomPlayerView]
    can_manage: bool
    seconds_to_start: float | None
    race_in_progress: bool
    race_started: bool


class RoomControls(Protocol):
    """Ações do jogador sobre a sala em que está."""

    def view(self) -> RoomView: ...

    def cycle_color(self, step: int) -> None: ...

    def start(self) -> None: ...


class RoomExit(Enum):
    RACE = auto()
    CONFIGURE = auto()
    LEAVE = auto()


def run_room_screen(terminal: Terminal, controls: RoomControls, address: str) -> RoomExit:
    """Sala de espera, redesenhada a cada TICK_MS com o estado atual da sala, até a corrida
    do jogador começar, ele pedir para mudar a configuração ou sair (o que pede
    confirmação). `address` é o endereço do servidor, para quem quiser entrar na sala."""
    while True:
        view = controls.view()
        if view.race_started:
            return RoomExit.RACE
        _draw(terminal, view, address)
        key = terminal.read_key(TICK_MS)
        if key == ESCAPE and confirm_leave(terminal):
            return RoomExit.LEAVE
        if key in LEFT_KEYS:
            controls.cycle_color(-1)
        elif key in RIGHT_KEYS:
            controls.cycle_color(1)
        elif key in ENTER_KEYS and view.can_manage:
            controls.start()
        elif key == CONFIGURE_KEY and view.can_manage:
            return RoomExit.CONFIGURE


def _draw(terminal: Terminal, view: RoomView, address: str) -> None:
    height, width = terminal.size
    palette = terminal.palette
    content_height = len(APP_TITLE_LINES) + len(view.players) + CONTENT_ROWS
    top = max(0, (height - content_height) // 2)
    left = max(0, (width - _content_width(view, address)) // 2)

    terminal.clear()
    room_top = draw_app_title(terminal, top) + 1
    terminal.write(room_top, left, ROOM_LABEL, palette.muted)
    terminal.write(room_top, left + len(ROOM_LABEL), str(view.code), palette.accent)
    terminal.write(room_top + 1, left, SERVER_LABEL, palette.muted)
    terminal.write(room_top + 1, left + len(SERVER_LABEL), address, palette.text)
    terminal.write(room_top + 2, left, view.title, palette.muted)
    players_top = room_top + 4
    terminal.write(players_top, left, PLAYERS_TITLE, palette.muted)
    for offset, player in enumerate(view.players, start=1):
        _draw_player(terminal, players_top + offset, left, player)
    status_top = players_top + len(view.players) + 2
    status, status_attr = _status(view, palette)
    terminal.write_centered(status_top, status, status_attr)
    hint = HOST_HINT if view.can_manage else GUEST_HINT
    draw_leave_hint(terminal, status_top + 2, hint)
    terminal.refresh()


def _draw_player(terminal: Terminal, y: int, x: int, player: RoomPlayerView) -> None:
    palette = terminal.palette
    label = player_label(player.name)
    terminal.write(y, x, label, palette.players[player.color])
    marks = (HOST_MARK if player.is_host else "") + (YOU_MARK if player.is_you else "")
    terminal.write(y, x + len(label), marks, palette.muted)


def _status(view: RoomView, palette: Palette) -> tuple[str, int]:
    if view.seconds_to_start is not None:
        seconds = math.ceil(view.seconds_to_start)
        return COUNTDOWN_TEMPLATE.format(seconds=seconds), palette.accent
    if view.race_in_progress:
        return RACE_IN_PROGRESS, palette.muted
    if view.can_manage:
        return "", palette.muted
    return WAITING_FOR_HOST, palette.muted


def _content_width(view: RoomView, address: str) -> int:
    player_widths = [
        len(player_label(player.name)) + len(HOST_MARK) + len(YOU_MARK) for player in view.players
    ]
    address_width = len(SERVER_LABEL) + len(address)
    return max(len(view.title), address_width, len(PLAYERS_TITLE), *player_widths)
