import curses

import pytest

from show_typers import race_app
from show_typers.catalog import Catalog
from show_typers.config import SessionConfig, TextOptions
from show_typers.dictionaries import Dictionary
from show_typers.limits import TimeLimit
from show_typers.race import COUNTDOWN_SECONDS, Progress, RoomNotFoundError, RoomRegistry
from show_typers.race_app import Seat, play_race, play_solo, run_player
from show_typers.stats import CharacterCounts, SessionStats
from show_typers.ui.ansi_terminal import TerminalClosed
from show_typers.ui.race_results_screen import RaceResultsAction
from show_typers.ui.room_screen import RoomExit
from show_typers.ui.typing_screen import TypingOutcome

WORDS = Dictionary("English", tuple(f"word{index}" for index in range(100)))
CONFIG = SessionConfig(word_source=WORDS, limit=TimeLimit(15), text_options=TextOptions())
CATALOG = Catalog((WORDS,), 0)
ENTER = "\n"
ESCAPE = "\x1b"


def stats(wpm):
    return SessionStats(wpm, wpm, 97.0, CharacterCounts(), 15.0)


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


def test_seat_view_lets_only_host_start_while_waiting(seats):
    host, guest = seats

    view = host.view()

    assert view.code == host.room.code
    assert view.title == CONFIG.title
    assert [(p.name, p.is_host, p.is_you) for p in view.players] == [
        ("ana", True, True),
        ("bruno", False, False),
    ]
    assert view.can_start
    assert not guest.view().can_start


def test_seat_view_counts_down_then_starts_race(seats, clock):
    host, guest = seats
    host.start()

    assert guest.view().seconds_to_start == COUNTDOWN_SECONDS
    assert not host.view().can_start
    clock.now += COUNTDOWN_SECONDS
    assert guest.view().race_started
    assert guest.view().race_in_progress


def test_seat_view_does_not_restart_race_for_player_who_finished(seats, clock):
    host, _ = seats
    start_race(seats, clock)

    host.finish(stats(60))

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

    host.finish(stats(55))

    [opponent] = guest.opponents()
    assert (opponent.wpm, opponent.finished) == (55, True)


def test_seat_standings_rank_finished_before_running(seats, clock):
    host, guest = seats
    start_race(seats, clock)
    host.room.report_progress(host.player_id, Progress(3, 1, 40.0))

    guest.finish(stats(70))

    standings = host.standings()
    assert [(s.name, s.wpm, s.accuracy) for s in standings] == [
        ("bruno", 70, 97.0),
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


def test_play_race_records_result_in_room(seats, clock, make_terminal, typed_races):
    host, guest = seats
    start_race(seats, clock)

    play_race(make_terminal(), host)

    [opponent] = guest.opponents()
    assert opponent.finished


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


def test_play_solo_runs_single_player_app_with_catalog(make_terminal, monkeypatch):
    calls = []
    monkeypatch.setattr(race_app, "run_app", lambda *args: calls.append(args))

    play_solo(make_terminal(), CATALOG)

    [(_, word_sources, keystroke_log, default_index)] = calls
    assert (word_sources, default_index) == (CATALOG.word_sources, 0)
    assert keystroke_log.path.name.endswith(".jsonl")


def test_run_player_quits_from_lobby(make_terminal, registry):
    run_player(make_terminal(ESCAPE, ENTER), "ana", registry, CATALOG)


def test_run_player_shows_notice_for_unknown_room(make_terminal, registry, monkeypatch):
    notices = []
    choose_lobby_action = race_app.choose_lobby_action
    monkeypatch.setattr(
        race_app,
        "choose_lobby_action",
        lambda terminal, greeting, notice: (
            notices.append(notice) or choose_lobby_action(terminal, greeting, notice)
        ),
    )
    terminal = make_terminal(curses.KEY_DOWN, ENTER, *"1234", ENTER, ESCAPE, ENTER)

    run_player(terminal, "ana", registry, CATALOG)

    assert notices == [None, str(RoomNotFoundError(1234))]


@pytest.fixture
def created_room(monkeypatch):
    """Cria a sala sem passar pela configuração e registra o lugar recebido pela sala."""
    seats = []
    monkeypatch.setattr(race_app, "choose_config", lambda *_: CONFIG)

    def room_screen(exit_with):
        def run(terminal, seat):
            seats.append(seat)
            if isinstance(exit_with, Exception):
                raise exit_with
            return exit_with

        monkeypatch.setattr(race_app, "run_room_screen", run)
        return seats

    return room_screen


def test_run_player_closes_room_when_last_player_leaves(make_terminal, registry, created_room):
    seats = created_room(RoomExit.LEAVE)

    run_player(make_terminal(ENTER, ESCAPE, ENTER), "ana", registry, CATALOG)

    [seat] = seats
    with pytest.raises(RoomNotFoundError):
        registry.join(seat.room.code, "bruno")


def test_run_player_leaves_room_when_connection_drops(make_terminal, registry, created_room):
    seats = created_room(TerminalClosed())

    with pytest.raises(TerminalClosed):
        run_player(make_terminal(ENTER), "ana", registry, CATALOG)

    [seat] = seats
    assert seat.room.is_empty()
