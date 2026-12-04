from collections.abc import Callable, Iterable, Iterator

import pytest

from show_typers.keystrokes import KeystrokeListener
from show_typers.session import TypingSession
from show_typers.ui.terminal import BLOCKING, Key, Palette


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class FakeTerminal:
    palette = Palette(
        text=10,
        correct=1,
        incorrect=2,
        missed=3,
        accent=4,
        muted=5,
        ghost=6,
        ghost_error=7,
        ghost_caret=8,
        secondary=9,
        danger=17,
        danger_selected=18,
        players=(11, 12, 13, 14, 15, 16),
    )
    size = (24, 80)

    def __init__(self, keys: Iterable[Key | None]) -> None:
        self._keys = list(keys)
        self.writes: list[tuple[int, int, str, int]] = []
        self.cursor: tuple[int, int] | None = None

    def clear(self) -> None:
        self.writes.clear()

    def write(self, y: int, x: int, text: str, attr: int = 0) -> None:
        self.writes.append((y, x, text, attr))

    def write_centered(self, y: int, text: str, attr: int = 0) -> None:
        self.writes.append((y, 0, text, attr))

    def refresh(self, cursor: tuple[int, int] | None = None) -> None:
        self.cursor = cursor

    def read_key(self, timeout_ms: int = BLOCKING) -> Key | None:
        if not self._keys:
            raise AssertionError("FakeTerminal ran out of keys")
        return self._keys.pop(0)

    @property
    def text(self) -> str:
        return "".join(text for _, _, text, _ in self.writes)


def cycle(*words: str) -> Iterator[str]:
    while True:
        yield from words


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def make_session(clock: FakeClock) -> Callable[..., TypingSession]:
    def factory(*words: str, on_keystroke: KeystrokeListener | None = None) -> TypingSession:
        return TypingSession(cycle(*words), clock=clock, lookahead=3, on_keystroke=on_keystroke)

    return factory


@pytest.fixture
def make_terminal() -> Callable[..., FakeTerminal]:
    def factory(*keys: Key | None) -> FakeTerminal:
        return FakeTerminal(keys)

    return factory
