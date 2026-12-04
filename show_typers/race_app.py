import contextlib
import random

from show_typers.app import run_app
from show_typers.catalog import Catalog
from show_typers.config import TextOptions
from show_typers.keystroke_log import KeystrokeLog
from show_typers.limits import LimitMode
from show_typers.race import (
    MAX_CODE,
    Progress,
    RaceError,
    Room,
    RoomRegistry,
    RoomState,
    clean_name,
    ranking,
)
from show_typers.session import TypingSession
from show_typers.stats import SessionStats, compute_stats
from show_typers.ui.lobby_screen import LobbyAction, choose_lobby_action, prompt_room_code
from show_typers.ui.race_results_screen import RaceResultsAction, Standing, show_race_results
from show_typers.ui.room_screen import RoomExit, RoomPlayerView, RoomView, run_room_screen
from show_typers.ui.setup_menu import choose_config
from show_typers.ui.terminal import Terminal
from show_typers.ui.typing_screen import OpponentView, TypingOutcome, run_typing_screen

GREETING_TEMPLATE = "hello, {name}"
CODE_DIGITS = len(str(MAX_CODE))


class Seat:
    """Lugar de um jogador numa sala: traduz o estado da sala para as telas e as ações do
    jogador para a sala."""

    def __init__(self, room: Room, player_id: int) -> None:
        self.room = room
        self.player_id = player_id

    def view(self) -> RoomView:
        snapshot = self.room.snapshot()
        me = snapshot.player(self.player_id)
        is_racing_now = snapshot.state is RoomState.RACING
        return RoomView(
            code=snapshot.code,
            title=snapshot.config.title,
            players=tuple(
                RoomPlayerView(player.name, player.color, player.is_host, player.id == me.id)
                for player in snapshot.players
            ),
            can_start=me.is_host and snapshot.state is RoomState.WAITING,
            seconds_to_start=snapshot.seconds_to_start,
            race_in_progress=is_racing_now,
            race_started=is_racing_now and me.is_racing and me.result is None,
        )

    def cycle_color(self, step: int) -> None:
        self.room.cycle_color(self.player_id, step)

    def start(self) -> None:
        with contextlib.suppress(RaceError):
            self.room.start(self.player_id)

    def report(self, session: TypingSession) -> None:
        progress = Progress(
            session.current_index, len(session.current_input), compute_stats(session).wpm
        )
        self.room.report_progress(self.player_id, progress)

    def finish(self, result: SessionStats) -> None:
        self.room.finish(self.player_id, result)

    def opponents(self) -> list[OpponentView]:
        return [
            OpponentView(
                name=player.name,
                color=player.color,
                current_index=player.progress.current_index,
                input_length=player.progress.input_length,
                wpm=player.result.wpm if player.result else player.progress.wpm,
                finished=player.result is not None,
            )
            for player in self.room.snapshot().racers
            if player.id != self.player_id
        ]

    def standings(self) -> list[Standing]:
        snapshot = self.room.snapshot()
        return [
            Standing(
                name=player.name,
                color=player.color,
                wpm=player.result.wpm if player.result else player.progress.wpm,
                accuracy=player.result.accuracy if player.result else None,
                elapsed_seconds=player.result.elapsed_seconds if player.result else None,
            )
            for player in ranking(snapshot.racers, snapshot.config.limit.mode)
        ]


def run_player(terminal: Terminal, name: str, registry: RoomRegistry, catalog: Catalog) -> None:
    """Fluxo de um jogador conectado: o lobby e, a partir dele, uma sala ou o modo solo."""
    greeting = GREETING_TEMPLATE.format(name=clean_name(name))
    notice = None
    while (action := choose_lobby_action(terminal, greeting, notice)) is not LobbyAction.QUIT:
        notice = None
        if action is LobbyAction.SOLO:
            play_solo(terminal, catalog)
            continue
        try:
            seat = _take_seat(terminal, action, name, registry, catalog)
        except RaceError as error:
            notice = str(error)
            continue
        if seat is not None:
            _stay_in_room(terminal, seat, registry)


def play_solo(terminal: Terminal, catalog: Catalog) -> None:
    with KeystrokeLog.temporary() as keystroke_log:
        run_app(terminal, catalog.word_sources, keystroke_log, catalog.default_index)


def play_race(terminal: Terminal, seat: Seat) -> bool:
    """Corre a corrida que acabou de largar e mostra a classificação. Retorna se o jogador
    continua na sala."""
    snapshot = seat.room.snapshot()
    config = snapshot.config
    words = config.word_source.word_stream(config.text_options, random.Random(snapshot.seed))
    session = TypingSession(
        config.limit.restrict_words(words), on_keystroke=lambda _: seat.report(session)
    )
    session.start()
    outcome = run_typing_screen(
        terminal,
        session,
        config.limit,
        config.title,
        opponents=seat.opponents,
        restartable=False,
    )
    if outcome is not TypingOutcome.FINISHED:
        return False
    seat.finish(compute_stats(session))
    return show_race_results(terminal, config.title, seat.standings) is RaceResultsAction.ROOM


def _take_seat(
    terminal: Terminal,
    action: LobbyAction,
    name: str,
    registry: RoomRegistry,
    catalog: Catalog,
) -> Seat | None:
    if action is LobbyAction.CREATE:
        config = choose_config(
            terminal, catalog.word_sources, TextOptions(), LimitMode.TIME, catalog.default_index
        )
        return Seat(*registry.create(name, config)) if config is not None else None
    code = prompt_room_code(terminal, CODE_DIGITS)
    return Seat(*registry.join(code, name)) if code is not None else None


def _stay_in_room(terminal: Terminal, seat: Seat, registry: RoomRegistry) -> None:
    try:
        while run_room_screen(terminal, seat) is RoomExit.RACE:
            if not play_race(terminal, seat):
                return
    finally:
        registry.leave(seat.room, seat.player_id)
