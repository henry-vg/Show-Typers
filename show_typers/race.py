import random
import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from enum import StrEnum

from show_typers.config import SessionConfig
from show_typers.round_result import RoundResult

MAX_PLAYERS = 6
PLAYER_COLOR_COUNT = 6
MAX_NAME_LENGTH = 12
DEFAULT_PLAYER_NAME = "player"
COUNTDOWN_SECONDS = 3
MIN_CODE = 1000
MAX_CODE = 9999
CODE_DIGITS = len(str(MAX_CODE))
SEED_BITS = 32

Clock = Callable[[], float]


class RoomState(StrEnum):
    WAITING = "waiting"
    COUNTDOWN = "countdown"
    RACING = "racing"


class RaceError(Exception):
    pass


class RoomNotFoundError(RaceError):
    def __init__(self, code: int) -> None:
        super().__init__(f"Room {code} not found")


class RoomFullError(RaceError):
    def __init__(self) -> None:
        super().__init__(f"Room is full ({MAX_PLAYERS} players)")


class RaceInProgressError(RaceError):
    def __init__(self) -> None:
        super().__init__("A race is in progress")


class NotHostError(RaceError):
    def __init__(self) -> None:
        super().__init__("Only the host can manage the room")


@dataclass(frozen=True)
class Progress:
    current_index: int = 0
    input_length: int = 0
    wpm: float = 0.0


@dataclass(frozen=True)
class PlayerSnapshot:
    """Estado de um jogador. `is_racing` indica se ele largou na corrida atual (ou na
    última); `result` só existe depois que ele termina essa corrida."""

    id: int
    name: str
    color: int
    is_host: bool
    is_racing: bool
    progress: Progress
    result: RoundResult | None

    @property
    def wpm(self) -> float:
        """WPM final, se já terminou; senão, o parcial."""
        return self.result.stats.wpm if self.result else self.progress.wpm


@dataclass(frozen=True)
class RoomSnapshot:
    code: int
    config: SessionConfig
    state: RoomState
    seed: int
    seconds_to_start: float | None
    players: tuple[PlayerSnapshot, ...]

    def player(self, player_id: int) -> PlayerSnapshot:
        return next(player for player in self.players if player.id == player_id)

    @property
    def racers(self) -> tuple[PlayerSnapshot, ...]:
        return tuple(player for player in self.players if player.is_racing)


@dataclass
class _Player:
    id: int
    name: str
    color: int
    is_racing: bool = False
    progress: Progress = field(default_factory=Progress)
    result: RoundResult | None = None


class Room:
    """Sala de corrida: regras e estado compartilhados pelas threads dos jogadores.

    Toda operação é atômica; o estado sai só em snapshots imutáveis. O anfitrião é o
    jogador mais antigo na sala. A contagem regressiva vira corrida quando o relógio passa
    de `starts_at`, e a corrida acaba quando todos que largaram terminam ou saem.
    """

    def __init__(self, code: int, config: SessionConfig, clock: Clock, rng: random.Random) -> None:
        self._code = code
        self._config = config
        self._clock = clock
        self._rng = rng
        self._lock = threading.Lock()
        self._players: list[_Player] = []
        self._next_player_id = 0
        self._seed = 0
        self._starts_at: float | None = None

    @property
    def code(self) -> int:
        return self._code

    def join(self, name: str) -> int:
        with self._lock:
            if len(self._players) >= MAX_PLAYERS:
                raise RoomFullError
            if self._state() is not RoomState.WAITING:
                raise RaceInProgressError
            player = _Player(self._next_player_id, self._unique_name(name), self._free_color())
            self._next_player_id += 1
            self._players.append(player)
            return player.id

    def leave(self, player_id: int) -> None:
        with self._lock:
            self._players = [player for player in self._players if player.id != player_id]
            self._end_race_if_everyone_finished()

    def is_empty(self) -> bool:
        with self._lock:
            return not self._players

    def cycle_color(self, player_id: int, step: int) -> None:
        """Troca a cor do jogador pela próxima livre na direção de `step` (1 ou -1)."""
        with self._lock:
            player = self._find(player_id)
            taken = {other.color for other in self._players if other is not player}
            color = player.color
            for _ in range(PLAYER_COLOR_COUNT):
                color = (color + step) % PLAYER_COLOR_COUNT
                if color not in taken:
                    player.color = color
                    return

    def configure(self, player_id: int, config: SessionConfig) -> None:
        """Troca a configuração das próximas corridas; só o anfitrião, entre corridas."""
        with self._lock:
            self._ensure_host_while_waiting(player_id)
            self._config = config

    def start(self, player_id: int) -> None:
        with self._lock:
            self._ensure_host_while_waiting(player_id)
            self._seed = self._rng.getrandbits(SEED_BITS)
            self._starts_at = self._clock() + COUNTDOWN_SECONDS
            for player in self._players:
                player.is_racing = True
                player.progress = Progress()
                player.result = None

    def report_progress(self, player_id: int, progress: Progress) -> None:
        with self._lock:
            self._find(player_id).progress = progress

    def finish(self, player_id: int, result: RoundResult) -> None:
        with self._lock:
            self._find(player_id).result = result
            self._end_race_if_everyone_finished()

    def snapshot(self) -> RoomSnapshot:
        with self._lock:
            return RoomSnapshot(
                code=self._code,
                config=self._config,
                state=self._state(),
                seed=self._seed,
                seconds_to_start=self._seconds_to_start(),
                players=tuple(
                    PlayerSnapshot(
                        id=player.id,
                        name=player.name,
                        color=player.color,
                        is_host=index == 0,
                        is_racing=player.is_racing,
                        progress=player.progress,
                        result=player.result,
                    )
                    for index, player in enumerate(self._players)
                ),
            )

    def _seconds_to_start(self) -> float | None:
        if self._state() is not RoomState.COUNTDOWN:
            return None
        return self._starts_at - self._clock()

    def _state(self) -> RoomState:
        if self._starts_at is None:
            return RoomState.WAITING
        if self._clock() < self._starts_at:
            return RoomState.COUNTDOWN
        return RoomState.RACING

    def _end_race_if_everyone_finished(self) -> None:
        racers = [player for player in self._players if player.is_racing]
        if all(player.result is not None for player in racers):
            self._starts_at = None

    def _ensure_host_while_waiting(self, player_id: int) -> None:
        if self._players[0].id != player_id:
            raise NotHostError
        if self._state() is not RoomState.WAITING:
            raise RaceInProgressError

    def _find(self, player_id: int) -> _Player:
        return next(player for player in self._players if player.id == player_id)

    def _free_color(self) -> int:
        taken = {player.color for player in self._players}
        return next(color for color in range(PLAYER_COLOR_COUNT) if color not in taken)

    def _unique_name(self, name: str) -> str:
        base = clean_name(name)
        taken = {player.name for player in self._players}
        candidate, suffix = base, 2
        while candidate in taken:
            candidate = f"{base[: MAX_NAME_LENGTH - len(str(suffix)) - 1]} {suffix}"
            suffix += 1
        return candidate


class RoomRegistry:
    """Salas abertas no servidor, por código. Uma sala some quando o último jogador sai."""

    def __init__(self, clock: Clock = time.monotonic, rng: random.Random | None = None) -> None:
        self._clock = clock
        self._rng = rng or random.Random()
        self._lock = threading.Lock()
        self._rooms: dict[int, Room] = {}

    def create(self, host_name: str, config: SessionConfig) -> tuple[Room, int]:
        with self._lock:
            code = self._free_code()
            room = Room(code, config, self._clock, self._rng)
            self._rooms[code] = room
            return room, room.join(host_name)

    def join(self, code: int, name: str) -> tuple[Room, int]:
        with self._lock:
            room = self._rooms.get(code)
            if room is None:
                raise RoomNotFoundError(code)
            return room, room.join(name)

    def leave(self, room: Room, player_id: int) -> None:
        with self._lock:
            room.leave(player_id)
            if room.is_empty():
                self._rooms.pop(room.code, None)

    def _free_code(self) -> int:
        while (code := self._rng.randint(MIN_CODE, MAX_CODE)) in self._rooms:
            pass
        return code


def clean_name(name: str) -> str:
    """Nome exibido do jogador: só caracteres visíveis, sem espaços nas pontas e cortado
    em MAX_NAME_LENGTH; DEFAULT_PLAYER_NAME se não sobrar nada."""
    visible = "".join(char for char in name if char.isprintable()).strip()
    return visible[:MAX_NAME_LENGTH].strip() or DEFAULT_PLAYER_NAME


def ranking(racers: Sequence[PlayerSnapshot]) -> list[PlayerSnapshot]:
    """Classificação da corrida: primeiro quem terminou, por WPM, depois quem ainda corre,
    por progresso."""
    finished = [player for player in racers if player.result is not None]
    running = [player for player in racers if player.result is None]
    finished.sort(key=lambda player: player.result.stats.wpm, reverse=True)
    running.sort(
        key=lambda player: (player.progress.current_index, player.progress.input_length),
        reverse=True,
    )
    return finished + running
