import pytest

from show_typers import race_app
from show_typers.catalog import Catalog
from show_typers.config import SessionConfig, TextOptions
from show_typers.consistency import Consistency
from show_typers.dictionaries import Dictionary
from show_typers.limits import LimitMode, TimeLimit, WordLimit
from show_typers.race import COUNTDOWN_SECONDS, Progress, RoomNotFoundError, RoomRegistry
from show_typers.race_app import (
    CREATE_COMMAND,
    Seat,
    UnknownCommandError,
    join_command,
    play_race,
    run_player,
)
from show_typers.round_result import RoundResult
from show_typers.stats import CharacterCounts, SessionStats
from show_typers.ui.ansi_terminal import TerminalClosed
from show_typers.ui.race_results_screen import RaceResultsAction
from show_typers.ui.room_screen import RoomExit
from show_typers.ui.setup_menu import DEFAULT_DURATION_SECONDS
from show_typers.ui.typing_screen import TypingOutcome

WORDS = Dictionary("English", tuple(f"word{index}" for index in range(100)))
CONFIG = SessionConfig(word_source=WORDS, limit=TimeLimit(15), text_options=TextOptions())
CATALOG = Catalog((WORDS,), 0)
ENTER = "\n"
ESCAPE = "\x1b"
ADDRESS = "192.168.0.5:2222"


def result(wpm):
    return RoundResult(
        SessionStats(wpm, wpm, 97.0, CharacterCounts(), 15.0), Consistency(80.0, 70.0)
    )


@pytest.fixture
def registry(clock):
    return RoomRegistry(clock=clock)


@pytest.fixture
def seats(registry):
    room, host = registry.create("ana", CONFIG)
    _, guest = registry.join(room.code, "bruno")
    return Seat(room, host), Seat(room, guest)


def start_race(seats, clock):
    host, _ = seats
    host.start()
    clock.now += COUNTDOWN_SECONDS


def test_seat_view_lets_only_host_manage_while_waiting(seats):
    host, guest = seats

    view = host.view()

    assert view.code == host.room.code
    assert view.title == CONFIG.title
    assert [(p.name, p.is_host, p.is_you) for p in view.players] == [
        ("ana", True, True),
        ("bruno", False, False),
    ]
    assert view.can_manage
    assert not guest.view().can_manage


def test_seat_view_counts_down_then_starts_race(seats, clock):
    host, guest = seats
    host.start()

    assert guest.view().seconds_to_start == COUNTDOWN_SECONDS
    assert not host.view().can_manage
    clock.now += COUNTDOWN_SECONDS
    assert guest.view().race_started
    assert guest.view().race_in_progress


def test_seat_view_does_not_restart_race_for_player_who_finished(seats, clock):
    host, _ = seats
    start_race(seats, clock)

    host.finish(result(60))

    view = host.view()
    assert view.race_in_progress
    assert not view.race_started


def test_seat_start_ignores_guest(seats):
    _, guest = seats

    guest.start()

    assert guest.view().seconds_to_start is None


def test_seat_cycle_color_changes_own_color(seats):
    host, _ = seats
    color = host.view().players[0].color

    host.cycle_color(1)

    assert host.view().players[0].color != color


def test_seat_report_publishes_session_progress(seats, clock, make_session):
    host, guest = seats
    start_race(seats, clock)
    session = make_session("one")
    session.type_char("o")

    host.report(session)

    [opponent] = guest.opponents()
    assert (opponent.name, opponent.current_index, opponent.input_length) == ("ana", 0, 1)
    assert not opponent.finished


def test_seat_opponents_use_final_wpm_once_finished(seats, clock):
    host, guest = seats
    start_race(seats, clock)
    host.room.report_progress(host.player_id, Progress(3, 1, 40.0))

    host.finish(result(55))

    [opponent] = guest.opponents()
    assert (opponent.wpm, opponent.finished) == (55, True)


def test_seat_standings_rank_finished_before_running(seats, clock):
    host, guest = seats
    start_race(seats, clock)
    host.room.report_progress(host.player_id, Progress(3, 1, 40.0))

    guest.finish(result(70))

    standings = host.standings()
    assert [(s.name, s.wpm, s.result) for s in standings] == [
        ("bruno", 70, result(70)),
        ("ana", 40.0, None),
    ]


@pytest.fixture
def typed_races(monkeypatch):
    """Simula a tela de digitação: registra as primeiras palavras recebidas, digita a
    primeira e termina a rodada. A classificação volta para a sala."""
    played = []

    def run(terminal, session, limit, title, *, opponents, restartable):
        assert not restartable
        assert session.is_started
        played.append(list(session.words[:5]))
        for char in session.current_word:
            session.type_char(char)
        session.finish()
        return TypingOutcome.FINISHED

    monkeypatch.setattr(race_app, "run_typing_screen", run)
    monkeypatch.setattr(race_app, "show_race_results", lambda *_: RaceResultsAction.ROOM)
    return played


def test_play_race_gives_every_player_the_same_words(seats, clock, make_terminal, typed_races):
    start_race(seats, clock)

    for seat in seats:
        assert play_race(make_terminal(), seat)

    first, second = typed_races
    assert first == second


def test_play_race_records_result_with_consistency_in_room(
    seats, clock, make_terminal, typed_races
):
    host, guest = seats
    start_race(seats, clock)

    play_race(make_terminal(), host)

    [opponent] = guest.opponents()
    assert opponent.finished
    [standing, _] = guest.standings()
    assert standing.result.stats.characters.correct > 0
    assert isinstance(standing.result.consistency, Consistency)


def test_play_race_leaves_room_when_typing_is_aborted(seats, clock, make_terminal, monkeypatch):
    host, guest = seats
    start_race(seats, clock)
    monkeypatch.setattr(race_app, "run_typing_screen", lambda *_, **__: TypingOutcome.ABORT)

    assert not play_race(make_terminal(), host)
    assert not guest.opponents()[0].finished


def test_play_race_returns_whether_player_stays_in_room(
    seats, clock, make_terminal, typed_races, monkeypatch
):
    start_race(seats, clock)
    monkeypatch.setattr(race_app, "show_race_results", lambda *_: RaceResultsAction.LEAVE)

    assert not play_race(make_terminal(), seats[0])


def play(terminal, registry, command=CREATE_COMMAND, name="ana"):
    run_player(terminal, name, command, registry=registry, catalog=CATALOG, address=ADDRESS)


@pytest.fixture
def room_visits(monkeypatch):
    """Substitui a sala de espera: cada visita sai com o próximo resultado dado (ou levanta
    a exceção dada) e registra o lugar e a configuração da sala naquele momento."""
    visits = []

    def script(*exits):
        exits = list(exits)

        def run(terminal, seat, address):
            assert address == ADDRESS
            visits.append((seat, seat.room.snapshot().config))
            exit_with = exits.pop(0)
            if isinstance(exit_with, Exception):
                raise exit_with
            return exit_with

        monkeypatch.setattr(race_app, "run_room_screen", run)
        return visits

    return script


def test_run_player_creates_room_with_default_config(make_terminal, registry, room_visits):
    visits = room_visits(RoomExit.LEAVE)

    play(make_terminal(), registry)

    [(seat, config)] = visits
    assert config == SessionConfig(WORDS, TimeLimit(DEFAULT_DURATION_SECONDS), TextOptions())
    with pytest.raises(RoomNotFoundError):
        registry.join(seat.room.code, "bruno")


def test_run_player_leaves_room_when_connection_drops(make_terminal, registry, room_visits):
    visits = room_visits(TerminalClosed())

    with pytest.raises(TerminalClosed):
        play(make_terminal(), registry)

    [(seat, _)] = visits
    assert seat.room.is_empty()


NEW_CONFIG = SessionConfig(WORDS, WordLimit(10), TextOptions(punctuation=True))


@pytest.fixture
def chosen_configs(monkeypatch):
    """Substitui a configuração: registra com que opções, modo e fonte ela abre e retorna
    as configurações dadas, uma por vez."""
    calls = []

    def script(*configs):
        configs = list(configs)

        def choose(terminal, word_sources, options, mode, source_index):
            calls.append((options, mode, source_index))
            return configs.pop(0)

        monkeypatch.setattr(race_app, "choose_config", choose)
        return calls

    return script


def test_host_configures_room_from_inside_it(make_terminal, registry, room_visits, chosen_configs):
    visits = room_visits(RoomExit.CONFIGURE, RoomExit.CONFIGURE, RoomExit.LEAVE)
    calls = chosen_configs(NEW_CONFIG, None)

    play(make_terminal(), registry)

    assert [config for _, config in visits][1:] == [NEW_CONFIG, NEW_CONFIG]
    assert calls == [
        (TextOptions(), LimitMode.TIME, 0),
        (NEW_CONFIG.text_options, LimitMode.WORDS, 0),
    ]


def test_seat_configure_ignores_guest(seats):
    _, guest = seats

    guest.configure(NEW_CONFIG)

    assert guest.room.snapshot().config == CONFIG


def test_run_player_join_command_enters_room_by_code(make_terminal, registry, room_visits):
    visits = room_visits(RoomExit.LEAVE)
    room, _ = registry.create("ana", CONFIG)

    play(make_terminal(), registry, join_command(room.code), name="bruno")

    [(seat, _)] = visits
    assert seat.room is room
    assert [player.name for player in room.snapshot().players] == ["ana"]


@pytest.mark.parametrize(
    ("command", "error"),
    [(join_command(1234), RoomNotFoundError(1234)), ("dance", UnknownCommandError("dance"))],
)
def test_run_player_shows_notice_for_failed_command(make_terminal, registry, command, error):
    terminal = make_terminal("x")

    play(terminal, registry, command)

    assert (str(error), terminal.palette.incorrect) in [(t, a) for *_, t, a in terminal.writes]
