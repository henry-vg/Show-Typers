from collections.abc import Sequence
from dataclasses import dataclass
from itertools import chain

from show_typers.config import SessionConfig, TextOptions, WordSource
from show_typers.consistency import compute_consistency
from show_typers.ghost import GhostReplay
from show_typers.keystroke_log import KeystrokeLog
from show_typers.keystrokes import KeystrokeEvent
from show_typers.limits import LimitMode
from show_typers.round_result import RoundResult
from show_typers.session import TypingSession
from show_typers.stats import compute_stats
from show_typers.timeline import build_timeline
from show_typers.ui.menu import confirm_quit
from show_typers.ui.results_screen import ResultsAction, show_results
from show_typers.ui.setup_menu import choose_config
from show_typers.ui.terminal import Terminal
from show_typers.ui.typing_screen import TypingOutcome, run_typing_screen

REPEAT_TITLE_SUFFIX = " · vs previous round"


@dataclass(frozen=True)
class PreviousRound:
    """Rodada concluída contra a qual a próxima é repetida: as teclas, reproduzidas como
    fantasma, e o resultado, exibido para comparação."""

    events: tuple[KeystrokeEvent, ...]
    result: RoundResult


def run_app(
    terminal: Terminal,
    word_sources: Sequence[WordSource],
    keystroke_log: KeystrokeLog,
    default_source_index: int = 0,
) -> None:
    options = TextOptions()
    mode = LimitMode.TIME
    while True:
        config = choose_config(terminal, word_sources, options, mode, default_source_index)
        if config is None:
            if confirm_quit(terminal):
                return
            continue
        if play(terminal, config, keystroke_log) is ResultsAction.QUIT:
            return
        options = config.text_options
        mode = config.limit.mode


def play(terminal: Terminal, config: SessionConfig, keystroke_log: KeystrokeLog) -> ResultsAction:
    """Executa rodadas com a mesma configuração até o usuário voltar ao menu ou sair.

    As teclas de cada rodada são registradas em `keystroke_log`. Reiniciar durante a rodada
    recomeça com as mesmas palavras e o mesmo fantasma; repetir uma rodada concluída usa as
    mesmas palavras, a reproduz como fantasma e compara os resultados das duas.
    """
    repeated_words: tuple[str, ...] | None = None
    previous: PreviousRound | None = None
    while True:
        keystroke_log.clear()
        words = config.word_source.word_stream(config.text_options)
        if repeated_words is not None:
            words = chain(repeated_words, words)
        words = config.limit.restrict_words(words)
        title = config.title
        ghost = None
        if previous is not None:
            title += REPEAT_TITLE_SUFFIX
            ghost = GhostReplay(previous.events)
        session = TypingSession(words, on_keystroke=keystroke_log.append)

        outcome = run_typing_screen(terminal, session, config.limit, title, ghost)
        if outcome is TypingOutcome.ABORT:
            return ResultsAction.MENU
        if outcome is TypingOutcome.RESTART:
            repeated_words = tuple(session.words)
            continue
        if outcome is TypingOutcome.NEW:
            repeated_words = previous = None
            continue

        events = keystroke_log.read()
        timeline = build_timeline(events, session.elapsed_seconds)
        result = RoundResult(compute_stats(session), compute_consistency(events, timeline))
        previous_result = previous.result if previous is not None else None
        action = show_results(terminal, result, previous_result, timeline, config)
        if action is ResultsAction.REPEAT:
            repeated_words = tuple(session.words)
            previous = PreviousRound(tuple(events), result)
        elif action is ResultsAction.NEXT:
            repeated_words = previous = None
        else:
            return action
