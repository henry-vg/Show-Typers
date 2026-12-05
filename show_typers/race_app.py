import contextlib
import random
import re

from show_typers.catalog import Catalog
from show_typers.config import SessionConfig, TextOptions
from show_typers.keystrokes import KeystrokeEvent
from show_typers.limits import TimeLimit
from show_typers.race import (
    Progress,
    RaceError,
    Room,
    RoomRegistry,
    RoomState,
    ranking,
)
from show_typers.round_result import RoundResult, measure_round
from show_typers.session import TypingSession
from show_typers.stats import compute_stats
from show_typers.ui.menu import show_notice
from show_typers.ui.race_results_screen import RaceResultsAction, Standing, show_race_results
from show_typers.ui.room_screen import RoomExit, RoomPlayerView, RoomView, run_room_screen
from show_typers.ui.setup_menu import DEFAULT_DURATION_SECONDS, choose_config
from show_typers.ui.terminal import Terminal
from show_typers.ui.typing_screen import OpponentView, TypingOutcome, run_typing_screen

CREATE_COMMAND = "create"
JOIN_COMMAND_TEMPLATE = "join {code}"
JOIN_COMMAND = re.compile(r"join (\d+)")


class UnknownCommandError(Exception):
    def __init__(self, command: str) -> None:
        super().__init__(f"Unknown command: {command}")


def join_command(code: int) -> str:
    return JOIN_COMMAND_TEMPLATE.format(code=code)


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
            can_manage=me.is_host and snapshot.state is RoomState.WAITING,
            seconds_to_start=snapshot.seconds_to_start,
            race_in_progress=is_racing_now,
            race_started=is_racing_now and me.is_racing and me.result is None,
        )

    def cycle_color(self, step: int) -> None:
        self.room.cycle_color(self.player_id, step)

    def configure(self, config: SessionConfig) -> None:
        with contextlib.suppress(RaceError):
            self.room.configure(self.player_id, config)

    def start(self) -> None:
        with contextlib.suppress(RaceError):
            self.room.start(self.player_id)

    def report(self, session: TypingSession) -> None:
        progress = Progress(
            session.current_index, len(session.current_input), compute_stats(session).wpm
        )
        self.room.report_progress(self.player_id, progress)

    def finish(self, result: RoundResult) -> None:
        self.room.finish(self.player_id, result)

    def opponents(self) -> list[OpponentView]:
        return [
            OpponentView(
                name=player.name,
                color=player.color,
                current_index=player.progress.current_index,
                input_length=player.progress.input_length,
                wpm=player.wpm,
                finished=player.result is not None,
            )
            for player in self.room.snapshot().racers
            if player.id != self.player_id
        ]

    def standings(self) -> list[Standing]:
        return [
            Standing(
                name=player.name,
                color=player.color,
                wpm=player.wpm,
                result=player.result,
            )
            for player in ranking(self.room.snapshot().racers)
        ]


def run_player(
    terminal: Terminal,
    name: str,
    command: str,
    *,
    registry: RoomRegistry,
    catalog: Catalog,
    address: str,
) -> None:
    """Fluxo de um jogador conectado ao servidor em `address`: com `CREATE_COMMAND`, cria
    uma sala; com `join_command(código)`, entra nela. O jogador fica na sala até sair dela.
    Salas novas começam com a configuração padrão, que o anfitrião muda de dentro da sala."""
    try:
        seat = _seat_for_command(command, name, registry, catalog)
    except (RaceError, UnknownCommandError) as error:
        show_notice(terminal, str(error))
        return
    _stay_in_room(terminal, seat, registry, catalog, address)


def play_race(terminal: Terminal, seat: Seat) -> bool:
    """Corre a corrida que acabou de largar e mostra a classificação. As teclas ficam em
    memória, para calcular a constância. Retorna se o jogador continua na sala."""
    snapshot = seat.room.snapshot()
    config = snapshot.config
    words = config.word_source.word_stream(config.text_options, random.Random(snapshot.seed))
    events: list[KeystrokeEvent] = []

    def record(event: KeystrokeEvent) -> None:
        events.append(event)
        seat.report(session)

    session = TypingSession(config.limit.restrict_words(words), on_keystroke=record)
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
    result, _ = measure_round(session, events)
    seat.finish(result)
    action = show_race_results(terminal, config.title, config.limit.mode, seat.standings)
    return action is RaceResultsAction.ROOM


def _seat_for_command(command: str, name: str, registry: RoomRegistry, catalog: Catalog) -> Seat:
    if command == CREATE_COMMAND:
        return _create_room(name, registry, catalog)
    match = JOIN_COMMAND.fullmatch(command)
    if match is None:
        raise UnknownCommandError(command)
    return Seat(*registry.join(int(match[1]), name))


def _create_room(name: str, registry: RoomRegistry, catalog: Catalog) -> Seat:
    config = SessionConfig(
        word_source=catalog.word_sources[catalog.default_index],
        limit=TimeLimit(DEFAULT_DURATION_SECONDS),
        text_options=TextOptions(),
    )
    return Seat(*registry.create(name, config))


def _configure_room(terminal: Terminal, seat: Seat, catalog: Catalog) -> None:
    current = seat.room.snapshot().config
    config = choose_config(
        terminal,
        catalog.word_sources,
        current.text_options,
        current.limit.mode,
        catalog.word_sources.index(current.word_source),
    )
    if config is not None:
        seat.configure(config)


def _stay_in_room(
    terminal: Terminal, seat: Seat, registry: RoomRegistry, catalog: Catalog, address: str
) -> None:
    try:
        while (exit_reason := run_room_screen(terminal, seat, address)) is not RoomExit.LEAVE:
            if exit_reason is RoomExit.CONFIGURE:
                _configure_room(terminal, seat, catalog)
            elif not play_race(terminal, seat):
                return
    finally:
        registry.leave(seat.room, seat.player_id)
