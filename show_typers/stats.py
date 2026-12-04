from collections import Counter
from dataclasses import dataclass

from show_typers.session import TypingSession
from show_typers.word_comparison import CharState, compare_word

CHARS_PER_WORD = 5
SECONDS_PER_MINUTE = 60


@dataclass(frozen=True)
class CharacterCounts:
    correct: int = 0
    incorrect: int = 0
    extra: int = 0
    missed: int = 0


@dataclass(frozen=True)
class SessionStats:
    wpm: float
    raw_wpm: float
    accuracy: float
    characters: CharacterCounts
    elapsed_seconds: float


def words_per_minute(chars: int, elapsed_seconds: float) -> float:
    if elapsed_seconds <= 0:
        return 0.0
    return chars / CHARS_PER_WORD / (elapsed_seconds / SECONDS_PER_MINUTE)


def compute_stats(session: TypingSession) -> SessionStats:
    """Calcula as métricas do teste. O WPM bruto conta todas as teclas digitadas, exceto
    backspace, certas ou erradas. Precisão é a fração de teclas corretas."""
    accuracy = (
        session.correct_keystrokes / session.total_keystrokes * 100
        if session.total_keystrokes
        else 0.0
    )
    return SessionStats(
        wpm=words_per_minute(session.correct_chars, session.elapsed_seconds),
        raw_wpm=words_per_minute(session.total_keystrokes, session.elapsed_seconds),
        accuracy=accuracy,
        characters=count_characters(session),
        elapsed_seconds=session.elapsed_seconds,
    )


def count_characters(session: TypingSession) -> CharacterCounts:
    """Conta o estado de cada caractere das palavras digitadas até a em andamento, com o
    texto que restou depois dos backspaces. Os caracteres pendentes da palavra em andamento
    e os espaços não entram na contagem."""
    states = Counter(
        state
        for index, target in enumerate(session.words[: session.current_index + 1])
        for _, state in compare_word(
            target, session.typed_text(index), committed=index < session.current_index
        )
    )
    return CharacterCounts(
        correct=states[CharState.CORRECT],
        incorrect=states[CharState.INCORRECT],
        extra=states[CharState.EXTRA],
        missed=states[CharState.MISSED],
    )
