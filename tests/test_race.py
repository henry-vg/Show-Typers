import random

import pytest

from show_typers.config import SessionConfig, TextOptions
from show_typers.consistency import Consistency
from show_typers.dictionaries import Dictionary
from show_typers.limits import TimeLimit
from show_typers.race import (
    COUNTDOWN_SECONDS,
    DEFAULT_PLAYER_NAME,
    MAX_NAME_LENGTH,
    MAX_PLAYERS,
    MIN_CODE,
    PLAYER_COLOR_COUNT,
    NotHostError,
    PlayerSnapshot,
    Progress,
    RaceInProgressError,
    RoomFullError,
    RoomNotFoundError,
    RoomRegistry,
    RoomState,
    clean_name,
    ranking,
)
from show_typers.round_result import RoundResult
from show_typers.stats import CharacterCounts, SessionStats

CONFIG = SessionConfig(
    word_source=Dictionary("English", ("house",)), limit=TimeLimit(15), text_options=TextOptions()
)


def result(wpm=60.0, elapsed_seconds=15.0):
    stats = SessionStats(wpm, wpm, 100.0, CharacterCounts(), elapsed_seconds)
    return RoundResult(stats, Consistency(80.0, 70.0))


@pytest.fixture
def registry(clock):
    return RoomRegistry(clock=clock, rng=random.Random(1))


@pytest.fixture
def room_with_host(registry):
    return registry.create("ana", CONFIG)


def test_create_opens_room_with_host_and_four_digit_code(registry):
    room, host = registry.create("ana", CONFIG)

    snapshot = room.snapshot()
    assert MIN_CODE <= snapshot.code <= 9999
    assert snapshot.config == CONFIG
    assert snapshot.state is RoomState.WAITING
    [player] = snapshot.players
    assert (player.id, player.name, player.is_host) == (host, "ana", True)


def test_create_never_reuses_an_open_code(registry):
    codes = {registry.create("ana", CONFIG)[0].code for _ in range(50)}

    assert len(codes) == 50


def test_join_finds_room_by_code(registry, room_with_host):
    room, _ = room_with_host

    joined, player = registry.join(room.code, "bruno")

    assert joined is room
    assert room.snapshot().player(player).name == "bruno"
    assert not room.snapshot().player(player).is_host


def test_join_rejects_unknown_code(registry):
    with pytest.raises(RoomNotFoundError):
        registry.join(1234, "bruno")


def test_join_rejects_player_beyond_limit(registry, room_with_host):
    room, _ = room_with_host
    for index in range(MAX_PLAYERS - 1):
        registry.join(room.code, f"p{index}")

    with pytest.raises(RoomFullError):
        registry.join(room.code, "late")


def test_join_rejects_player_during_race(registry, room_with_host):
    room, host = room_with_host
    room.start(host)

    with pytest.raises(RaceInProgressError):
        registry.join(room.code, "late")


def test_players_get_distinct_colors_and_unique_names(registry, room_with_host):
    room, _ = room_with_host
    registry.join(room.code, "ana")
    registry.join(room.code, "ana")

    players = room.snapshot().players
    assert [player.name for player in players] == ["ana", "ana 2", "ana 3"]
    assert len({player.color for player in players}) == 3


def test_cycle_color_skips_colors_taken_by_others(registry, room_with_host):
    room, host = room_with_host
    _, guest = registry.join(room.code, "bruno")

    room.cycle_color(host, 1)

    assert room.snapshot().player(host).color == 2
    room.cycle_color(host, -1)
    assert room.snapshot().player(host).color == 0
    room.cycle_color(host, -1)
    assert room.snapshot().player(host).color == PLAYER_COLOR_COUNT - 1
    assert room.snapshot().player(guest).color == 1


def test_host_passes_to_oldest_player_when_host_leaves(registry, room_with_host):
    room, host = room_with_host
    _, guest = registry.join(room.code, "bruno")

    registry.leave(room, host)

    assert room.snapshot().player(guest).is_host


def test_room_closes_when_last_player_leaves(registry, room_with_host):
    room, host = room_with_host

    registry.leave(room, host)

    with pytest.raises(RoomNotFoundError):
        registry.join(room.code, "bruno")


def test_only_host_starts_race(registry, room_with_host):
    room, _ = room_with_host
    _, guest = registry.join(room.code, "bruno")

    with pytest.raises(NotHostError):
        room.start(guest)


def test_start_counts_down_then_races(clock, room_with_host):
    room, host = room_with_host

    room.start(host)

    snapshot = room.snapshot()
    assert snapshot.state is RoomState.COUNTDOWN
    assert snapshot.seconds_to_start == COUNTDOWN_SECONDS
    assert snapshot.player(host).is_racing
    clock.now += 1
    assert room.snapshot().seconds_to_start == COUNTDOWN_SECONDS - 1
    clock.now += COUNTDOWN_SECONDS
    assert room.snapshot().state is RoomState.RACING
    assert room.snapshot().seconds_to_start is None


def test_start_rejects_race_in_progress(room_with_host):
    room, host = room_with_host
    room.start(host)

    with pytest.raises(RaceInProgressError):
        room.start(host)


def test_each_race_draws_a_new_seed(clock, room_with_host):
    room, host = room_with_host
    room.start(host)
    first_seed = room.snapshot().seed
    room.finish(host, result())

    room.start(host)

    assert room.snapshot().seed != first_seed


def test_race_ends_when_every_racer_finishes(registry, clock, room_with_host):
    room, host = room_with_host
    _, guest = registry.join(room.code, "bruno")
    room.start(host)
    clock.now += COUNTDOWN_SECONDS

    room.finish(host, result())
    assert room.snapshot().state is RoomState.RACING
    room.finish(guest, result())

    snapshot = room.snapshot()
    assert snapshot.state is RoomState.WAITING
    assert snapshot.player(guest).result == result()


def test_race_ends_when_last_unfinished_racer_leaves(registry, clock, room_with_host):
    room, host = room_with_host
    _, guest = registry.join(room.code, "bruno")
    room.start(host)
    room.finish(host, result())

    registry.leave(room, guest)

    assert room.snapshot().state is RoomState.WAITING


def test_host_configures_room_between_races(room_with_host):
    room, host = room_with_host
    config = SessionConfig(
        word_source=Dictionary("English", ("tree",)),
        limit=TimeLimit(60),
        text_options=TextOptions(),
    )

    room.configure(host, config)

    assert room.snapshot().config == config


def test_only_host_configures_room(registry, room_with_host):
    room, _ = room_with_host
    _, guest = registry.join(room.code, "bruno")

    with pytest.raises(NotHostError):
        room.configure(guest, CONFIG)


def test_configure_rejects_race_in_progress(room_with_host):
    room, host = room_with_host
    room.start(host)

    with pytest.raises(RaceInProgressError):
        room.configure(host, CONFIG)


def test_start_resets_progress_and_results(room_with_host):
    room, host = room_with_host
    room.start(host)
    room.report_progress(host, Progress(3, 2, 50.0))
    room.finish(host, result())

    room.start(host)

    player = room.snapshot().player(host)
    assert (player.progress, player.result) == (Progress(), None)


def test_player_joining_after_race_is_not_a_racer(registry, room_with_host):
    room, host = room_with_host
    room.start(host)
    room.finish(host, result())

    _, late = registry.join(room.code, "late")

    assert [player.id for player in room.snapshot().racers] == [host]
    assert not room.snapshot().player(late).is_racing


def test_report_progress_is_visible_in_snapshot(room_with_host):
    room, host = room_with_host

    room.report_progress(host, Progress(4, 1, 72.5))

    assert room.snapshot().player(host).progress == Progress(4, 1, 72.5)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("  ana  ", "ana"),
        ("a\x1b[31mb", "a[31mb"),
        ("x" * 20, "x" * MAX_NAME_LENGTH),
        ("\x00 ", DEFAULT_PLAYER_NAME),
    ],
)
def test_clean_name(name, expected):
    assert clean_name(name) == expected


NO_PROGRESS = Progress()


def player(name, result=None, progress=NO_PROGRESS):
    return PlayerSnapshot(0, name, 0, False, True, progress, result)


@pytest.mark.parametrize(
    ("snapshot", "wpm"),
    [
        (player("done", result(wpm=80), Progress(3, 1, 40.0)), 80),
        (player("running", progress=Progress(3, 1, 40.0)), 40.0),
    ],
)
def test_player_snapshot_wpm_is_final_once_finished_else_partial(snapshot, wpm):
    assert snapshot.wpm == wpm


def test_ranking_orders_finished_racers_by_wpm():
    racers = [
        player("slow", result(wpm=40, elapsed_seconds=12)),
        player("fast", result(wpm=80, elapsed_seconds=20)),
    ]

    assert [p.name for p in ranking(racers)] == ["fast", "slow"]


def test_ranking_puts_running_racers_last_by_progress():
    racers = [
        player("behind", progress=Progress(2, 0)),
        player("done", result()),
        player("ahead", progress=Progress(2, 3)),
    ]

    assert [p.name for p in ranking(racers)] == ["done", "ahead", "behind"]
