import curses

import pytest

from show_typers import app
from show_typers.app import play, run_app
from show_typers.config import SessionConfig, TextOptions
from show_typers.consistency import compute_consistency
from show_typers.dictionaries import Dictionary
from show_typers.keystroke_log import KeystrokeLog
from show_typers.keystrokes import KeystrokeEvent, KeystrokeKind
from show_typers.limits import LimitMode, TimeLimit, WordLimit
from show_typers.ui.results_screen import ResultsAction
from show_typers.ui.typing_screen import TypingOutcome

WORD_SOURCES = [Dictionary("English", ("house",))]
CONFIG = SessionConfig(word_source=WORD_SOURCES[0], limit=TimeLimit(15), text_options=TextOptions())
ENTER = "\n"
ESCAPE = "\x1b"


@pytest.fixture
def log(tmp_path):
    return KeystrokeLog(tmp_path / "keystrokes.jsonl")


@pytest.fixture
def scripted(monkeypatch):
    def script(outcomes, actions):
        outcomes, actions = list(outcomes), list(actions)
        monkeypatch.setattr(app, "run_typing_screen", lambda *_: outcomes.pop(0))
        monkeypatch.setattr(app, "show_results", lambda *_: actions.pop(0))

    return script


def test_run_app_quits_when_setup_is_cancelled(make_terminal, log):
    run_app(make_terminal(ESCAPE, ENTER), WORD_SOURCES, log)


def test_run_app_stays_in_setup_when_quit_is_cancelled(make_terminal, log):
    run_app(make_terminal(ESCAPE, "x", ESCAPE, ENTER), WORD_SOURCES, log)


def test_run_app_returns_to_setup_after_test_is_aborted(make_terminal, log):
    run_app(make_terminal(ENTER, ENTER, ESCAPE, ESCAPE, ENTER), WORD_SOURCES, log)


def test_run_app_quits_from_results(make_terminal, scripted, log):
    scripted([TypingOutcome.FINISHED], [ResultsAction.QUIT])

    run_app(make_terminal(ENTER, ENTER), WORD_SOURCES, log)


def test_run_app_starts_setup_at_default_source(make_terminal, monkeypatch, log):
    played = []

    def fake_play(terminal, config, keystroke_log):
        played.append(config)
        return ResultsAction.QUIT

    monkeypatch.setattr(app, "play", fake_play)
    sources = [Dictionary("English", ("house",)), Dictionary("Português", ("casa",))]

    run_app(make_terminal(ENTER, ENTER), sources, log, default_source_index=1)

    assert [config.word_source.label for config in played] == ["Português"]


@pytest.fixture
def setup_calls(monkeypatch):
    """Registra o modo e as opções que o `run_app` entrega à tela inicial a cada vez."""
    calls = []
    choose_config = app.choose_config

    def recording(terminal, word_sources, options, mode, default_source_index):
        calls.append((options, mode))
        return choose_config(terminal, word_sources, options, mode, default_source_index)

    monkeypatch.setattr(app, "choose_config", recording)
    return calls


def test_run_app_keeps_options_when_returning_to_menu(make_terminal, scripted, log, setup_calls):
    scripted([TypingOutcome.ABORT], [])
    up_to_punctuation = [curses.KEY_UP] * 5
    keys = [*up_to_punctuation, " ", *[curses.KEY_DOWN] * 5, ENTER, ENTER, ESCAPE, ENTER]

    run_app(make_terminal(*keys), WORD_SOURCES, log)

    assert [options.punctuation for options, _ in setup_calls] == [False, True]


def test_run_app_keeps_mode_when_returning_to_menu(make_terminal, scripted, log, setup_calls):
    scripted([TypingOutcome.ABORT], [])
    up_to_words = [curses.KEY_UP] * 6
    keys = [*up_to_words, ENTER, *[curses.KEY_DOWN] * 6, ENTER, ENTER, ESCAPE, ENTER]

    run_app(make_terminal(*keys), WORD_SOURCES, log)

    assert [mode for _, mode in setup_calls] == [LimitMode.TIME, LimitMode.WORDS]


def test_play_restricts_words_to_the_limit(make_terminal, monkeypatch, log):
    captured = []

    def capture_words(terminal, session, *_):
        captured.append(list(session.words))
        return TypingOutcome.ABORT

    monkeypatch.setattr(app, "run_typing_screen", capture_words)
    config = SessionConfig(
        word_source=Dictionary("English", ("house",)),
        limit=WordLimit(3),
        text_options=TextOptions(),
    )

    play(make_terminal(), config, log)

    assert captured == [["house", "house", "house"]]


def test_play_applies_text_options_to_words(make_terminal, monkeypatch, log):
    captured = []
    monkeypatch.setattr(
        app,
        "run_typing_screen",
        lambda terminal, session, *_: captured.append(session.current_word) or TypingOutcome.ABORT,
    )
    config = SessionConfig(
        word_source=Dictionary("Português", ("Ação",)),
        limit=TimeLimit(15),
        text_options=TextOptions(capitals=False, diacritics=False),
    )

    play(make_terminal(), config, log)

    assert captured == ["acao"]


def test_play_records_keystrokes_and_shows_their_timeline(make_terminal, monkeypatch, log):
    def type_and_finish(terminal, session, *_):
        for char in "hx":
            session.type_char(char)
        session.finish()
        return TypingOutcome.FINISHED

    shown = []
    monkeypatch.setattr(app, "run_typing_screen", type_and_finish)
    monkeypatch.setattr(
        app,
        "show_results",
        lambda terminal, result, previous, timeline, config: (
            shown.append((result, previous, timeline)) or ResultsAction.MENU
        ),
    )

    play(make_terminal(), CONFIG, log)

    assert [event.char for event in log.read()] == ["h", "x"]
    [(result, previous, timeline)] = shown
    assert [(point.second, point.errors) for point in timeline] == [(1, 1)]
    assert result.consistency == compute_consistency(log.read(), timeline)
    assert result.stats.characters.incorrect == 1
    assert previous is None


def test_play_clears_previous_round_from_log(make_terminal, scripted, log):
    log.append(KeystrokeEvent(0.0, KeystrokeKind.CHARACTER, "a", False, 0, 1))
    scripted([TypingOutcome.ABORT], [])

    play(make_terminal(), CONFIG, log)

    assert log.read() == []


def test_play_returns_menu_when_test_is_aborted(make_terminal, scripted, log):
    scripted([TypingOutcome.ABORT], [])

    assert play(make_terminal(), CONFIG, log) is ResultsAction.MENU


def test_play_restarts_until_results_leave(make_terminal, scripted, log):
    scripted(
        [TypingOutcome.RESTART, TypingOutcome.FINISHED, TypingOutcome.FINISHED],
        [ResultsAction.NEXT, ResultsAction.MENU],
    )

    assert play(make_terminal(), CONFIG, log) is ResultsAction.MENU


@pytest.fixture
def shown_results():
    return []


@pytest.fixture
def recorded_rounds(monkeypatch, shown_results):
    """Simula rodadas que digitam a primeira palavra e registram a sessão, o título e o
    fantasma recebidos, respondendo na tela final com as ações dadas. O resultado e o
    resultado anterior recebidos pela tela final vão para `shown_results`."""
    rounds = []

    def script(actions, outcomes=None):
        actions = list(actions)
        outcomes = list(outcomes or [])

        def run(terminal, session, limit, title, ghost):
            rounds.append((list(session.words[:3]), title, ghost))
            outcome = outcomes.pop(0) if outcomes else TypingOutcome.FINISHED
            if outcome is TypingOutcome.FINISHED:
                for char in session.current_word:
                    session.type_char(char)
                session.finish()
            return outcome

        def show(terminal, result, previous, timeline, config):
            shown_results.append((result, previous))
            return actions.pop(0)

        monkeypatch.setattr(app, "run_typing_screen", run)
        monkeypatch.setattr(app, "show_results", show)
        return rounds

    return script


MANY_WORDS = Dictionary("English", tuple(f"word{index}" for index in range(50)))
MANY_WORDS_CONFIG = SessionConfig(
    word_source=MANY_WORDS, limit=TimeLimit(15), text_options=TextOptions()
)


def test_play_repeat_reuses_words_and_races_previous_round(make_terminal, recorded_rounds, log):
    rounds = recorded_rounds([ResultsAction.REPEAT, ResultsAction.MENU])

    play(make_terminal(), MANY_WORDS_CONFIG, log)

    (first_words, first_title, first_ghost), (second_words, second_title, ghost) = rounds
    assert first_ghost is None
    assert first_title == "English · 15s"
    assert second_words == first_words
    assert second_title == "English · 15s · vs previous round"
    ghost.advance_to(60)
    assert ghost.current_input == first_words[0]


def test_play_next_draws_new_words_without_ghost(make_terminal, recorded_rounds, log):
    rounds = recorded_rounds([ResultsAction.REPEAT, ResultsAction.NEXT, ResultsAction.MENU])

    play(make_terminal(), MANY_WORDS_CONFIG, log)

    _, repeated, after_next = rounds
    assert repeated[2] is not None
    assert after_next[2] is None
    assert after_next[1] == "English · 15s"


def test_play_restart_reuses_words_without_ghost(make_terminal, recorded_rounds, log):
    rounds = recorded_rounds(
        [ResultsAction.MENU], outcomes=[TypingOutcome.RESTART, TypingOutcome.FINISHED]
    )

    play(make_terminal(), MANY_WORDS_CONFIG, log)

    (first_words, _, first_ghost), (second_words, _, second_ghost) = rounds
    assert second_words == first_words
    assert first_ghost is None
    assert second_ghost is None


def test_play_restart_during_repeat_keeps_words_and_ghost(make_terminal, recorded_rounds, log):
    rounds = recorded_rounds(
        [ResultsAction.REPEAT, ResultsAction.MENU],
        outcomes=[TypingOutcome.FINISHED, TypingOutcome.RESTART, TypingOutcome.FINISHED],
    )

    play(make_terminal(), MANY_WORDS_CONFIG, log)

    first, repeated, restarted = rounds
    assert restarted[0] == repeated[0] == first[0]
    assert restarted[1] == "English · 15s · vs previous round"
    restarted[2].advance_to(60)
    assert restarted[2].current_input == first[0][0]


def test_play_new_round_drops_words_and_ghost(make_terminal, recorded_rounds, log):
    rounds = recorded_rounds(
        [ResultsAction.REPEAT, ResultsAction.MENU],
        outcomes=[TypingOutcome.FINISHED, TypingOutcome.NEW, TypingOutcome.FINISHED],
    )

    play(make_terminal(), MANY_WORDS_CONFIG, log)

    _, _, new_round = rounds
    assert new_round[1] == "English · 15s"
    assert new_round[2] is None


def test_play_compares_only_repeated_round_with_previous_result(
    make_terminal, recorded_rounds, shown_results, log
):
    recorded_rounds([ResultsAction.REPEAT, ResultsAction.NEXT, ResultsAction.MENU])

    play(make_terminal(), MANY_WORDS_CONFIG, log)

    (first, first_previous), (_, repeated_previous), (_, next_previous) = shown_results
    assert first_previous is None
    assert repeated_previous is first
    assert next_previous is None


def test_play_restart_during_repeat_keeps_previous_result(
    make_terminal, recorded_rounds, shown_results, log
):
    recorded_rounds(
        [ResultsAction.REPEAT, ResultsAction.MENU],
        outcomes=[TypingOutcome.FINISHED, TypingOutcome.RESTART, TypingOutcome.FINISHED],
    )

    play(make_terminal(), MANY_WORDS_CONFIG, log)

    (first, _), (_, previous) = shown_results
    assert previous is first
