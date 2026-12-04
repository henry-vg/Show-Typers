import time
from collections.abc import Callable, Iterator, Sequence

from show_typers.keystrokes import KeystrokeEvent, KeystrokeKind, KeystrokeListener
from show_typers.typed_words import TypedWords

Clock = Callable[[], float]

DEFAULT_LOOKAHEAD = 100


class TypingSession:
    """Estado de um teste de digitação: palavras alvo, texto digitado, teclas e tempo.

    O tempo começa a contar na primeira tecla digitada. Cada tecla que altera o estado é
    notificada a `on_keystroke`.
    """

    def __init__(
        self,
        words: Iterator[str],
        clock: Clock = time.monotonic,
        lookahead: int = DEFAULT_LOOKAHEAD,
        on_keystroke: KeystrokeListener | None = None,
    ) -> None:
        self._word_source = words
        self._clock = clock
        self._lookahead = lookahead
        self._on_keystroke = on_keystroke
        self._words: list[str] = []
        self._typed = TypedWords()
        self._started_at: float | None = None
        self._finished_at: float | None = None
        self.correct_keystrokes = 0
        self.total_keystrokes = 0
        self._fill_buffer()

    @property
    def words(self) -> Sequence[str]:
        return self._words

    @property
    def typed_words(self) -> Sequence[str]:
        return self._typed.committed

    @property
    def current_input(self) -> str:
        return self._typed.current

    @property
    def current_index(self) -> int:
        return self._typed.current_index

    @property
    def current_word(self) -> str:
        """Palavra em andamento; vazia quando as palavras da rodada acabaram."""
        if self.current_index < len(self._words):
            return self._words[self.current_index]
        return ""

    @property
    def is_started(self) -> bool:
        return self._started_at is not None

    @property
    def is_finished(self) -> bool:
        return self._finished_at is not None

    @property
    def elapsed_seconds(self) -> float:
        if self._started_at is None:
            return 0.0
        end = self._finished_at if self._finished_at is not None else self._clock()
        return end - self._started_at

    @property
    def correct_chars(self) -> int:
        """Caracteres que contam para o WPM: palavras corretas mais o espaço de cada uma e o
        trecho correto da palavra em andamento."""
        committed = sum(
            len(target) + 1
            for target, typed in zip(self._words, self.typed_words, strict=False)
            if target == typed
        )
        if self.current_word.startswith(self.current_input):
            return committed + len(self.current_input)
        return committed

    def typed_text(self, index: int) -> str:
        return self._typed.text_at(index)

    def type_char(self, char: str) -> None:
        if self.is_finished:
            return
        self._start_if_needed()
        position = len(self.current_input)
        expected = self.current_word[position] if position < len(self.current_word) else None
        is_correct = char == expected
        self._register_keystroke(is_correct)
        self._typed.add_char(char)
        self._notify(KeystrokeKind.CHARACTER, char, not is_correct, self.current_index)

    def submit_word(self) -> None:
        if self.is_finished or not self.current_input:
            return
        word_index = self.current_index
        is_correct = self.current_input == self.current_word
        self._register_keystroke(is_correct)
        self._typed.commit()
        self._fill_buffer()
        self._notify(KeystrokeKind.SPACE, " ", not is_correct, word_index)

    def backspace(self) -> None:
        """Apaga o último caractere digitado. Só volta para a palavra anterior se ela estiver
        errada."""
        if self.is_finished or not self._can_backspace():
            return
        self._typed.backspace()
        self._notify(KeystrokeKind.BACKSPACE, "", False, self.current_index)

    def start(self) -> None:
        """Começa a contar o tempo agora, sem esperar a primeira tecla."""
        self._start_if_needed()

    def finish(self) -> None:
        if self._finished_at is None:
            self._finished_at = self._clock()

    def _can_backspace(self) -> bool:
        if self.current_input:
            return True
        return (
            bool(self.typed_words) and self.typed_words[-1] != self._words[self.current_index - 1]
        )

    def _start_if_needed(self) -> None:
        if self._started_at is None:
            self._started_at = self._clock()

    def _register_keystroke(self, is_correct: bool) -> None:
        self.total_keystrokes += 1
        if is_correct:
            self.correct_keystrokes += 1

    def _notify(self, kind: KeystrokeKind, char: str, is_error: bool, word_index: int) -> None:
        if self._on_keystroke is None:
            return
        self._on_keystroke(
            KeystrokeEvent(
                elapsed_seconds=self.elapsed_seconds,
                kind=kind,
                char=char,
                is_error=is_error,
                word_index=word_index,
                correct_chars=self.correct_chars,
            )
        )

    def _fill_buffer(self) -> None:
        while len(self._words) <= self.current_index + self._lookahead:
            word = next(self._word_source, None)
            if word is None:
                return
            self._words.append(word)
