from collections.abc import Sequence

from show_typers.keystrokes import KeystrokeEvent, KeystrokeKind
from show_typers.typed_words import TypedWords


class GhostReplay:
    """Reproduz a digitação de uma rodada gravada: a cada instante, o que tinha sido digitado.

    Os eventos são aplicados na ordem em que aconteceram; como só foram gravadas as teclas
    aceitas pela sessão, não é preciso validá-las de novo.
    """

    def __init__(self, events: Sequence[KeystrokeEvent]) -> None:
        self._events = events
        self._next_event = 0
        self._typed = TypedWords()

    @property
    def current_index(self) -> int:
        return self._typed.current_index

    @property
    def current_input(self) -> str:
        return self._typed.current

    def typed_text(self, index: int) -> str:
        return self._typed.text_at(index)

    def advance_to(self, elapsed_seconds: float) -> None:
        while (
            self._next_event < len(self._events)
            and self._events[self._next_event].elapsed_seconds <= elapsed_seconds
        ):
            self._apply(self._events[self._next_event])
            self._next_event += 1

    def _apply(self, event: KeystrokeEvent) -> None:
        match event.kind:
            case KeystrokeKind.CHARACTER:
                self._typed.add_char(event.char)
            case KeystrokeKind.SPACE:
                self._typed.commit()
            case KeystrokeKind.BACKSPACE:
                self._typed.backspace()
