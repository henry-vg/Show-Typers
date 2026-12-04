from collections.abc import Sequence
from itertools import chain

from show_typers.config import SessionConfig, TextOptions, WordSource
from show_typers.consistency import compute_consistency
from show_typers.ghost import GhostReplay
from show_typers.keystroke_log import KeystrokeLog
from show_typers.keystrokes import KeystrokeEvent
from show_typers.limits import LimitMode
from show_typers.session import TypingSession
from show_typers.stats import compute_stats
from show_typers.timeline import build_timeline
from show_typers.ui.results_screen import ResultsAction, show_results
from show_typers.ui.setup_menu import choose_config
from show_typers.ui.terminal import Terminal
from show_typers.ui.typing_screen import TypingOutcome, run_typing_screen

REPEAT_TITLE_SUFFIX = " · vs previous round"


def run_app(
    terminal: Terminal,
    word_sources: Sequence[WordSource],
    keystroke_log: KeystrokeLog,
    default_source_index: int = 0,
) -> None:
    options = TextOptions()
    mode = LimitMode.TIME
    while (
        config := choose_config(terminal, word_sources, options, mode, default_source_index)
    ) is not None:
        if play(terminal, config, keystroke_log) is ResultsAction.QUIT:
            return
        options = config.text_options
        mode = config.limit.mode


def play(terminal: Terminal, config: SessionConfig, keystroke_log: KeystrokeLog) -> ResultsAction:
    """Executa rodadas com a mesma configuração até o usuário voltar ao menu ou sair.

    As teclas de cada rodada são registradas em `keystroke_log`. Reiniciar durante a rodada
    recomeça com as mesmas palavras e o mesmo fantasma; repetir uma rodada concluída usa as
    mesmas palavras e a reproduz como fantasma.
    """
    repeated_words: tuple[str, ...] | None = None
    ghost_events: tuple[KeystrokeEvent, ...] | None = None
    while True:
        keystroke_log.clear()
        words = config.word_source.word_stream(config.text_options)
        if repeated_words is not None:
            words = chain(repeated_words, words)
        words = config.limit.restrict_words(words)
        title = config.title
        ghost = None
        if ghost_events is not None:
            title += REPEAT_TITLE_SUFFIX
            ghost = GhostReplay(ghost_events)
        session = TypingSession(words, on_keystroke=keystroke_log.append)

        outcome = run_typing_screen(terminal, session, config.limit, title, ghost)
        if outcome is TypingOutcome.ABORT:
            return ResultsAction.MENU
        if outcome is TypingOutcome.RESTART:
            repeated_words = tuple(session.words)
            continue
        if outcome is TypingOutcome.NEW:
            repeated_words = ghost_events = None
            continue

        events = keystroke_log.read()
        timeline = build_timeline(events, session.elapsed_seconds)
        consistency = compute_consistency(events, timeline)
        action = show_results(terminal, compute_stats(session), consistency, timeline, config)
        if action is ResultsAction.REPEAT:
            repeated_words = tuple(session.words)
            ghost_events = tuple(events)
        elif action is ResultsAction.NEXT:
            repeated_words = ghost_events = None
        else:
            return action
