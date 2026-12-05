import curses

from show_typers.ghost import GhostReplay
from show_typers.keystrokes import KeystrokeEvent, KeystrokeKind
from show_typers.limits import TimeLimit, WordLimit
from show_typers.ui.menu import LEAVE_HINT
from show_typers.ui.typing_screen import (
    OpponentView,
    TypingOutcome,
    handle_key,
    run_typing_screen,
)


class ReachedAfterChecks:
    label = "test"

    def __init__(self, checks: int) -> None:
        self._remaining_checks = checks

    def is_reached(self, session) -> bool:
        self._remaining_checks -= 1
        return self._remaining_checks < 0

    def describe_progress(self, session) -> str:
        return "progress"


def test_handle_key_escape_aborts(make_session):
    assert handle_key(make_session("one"), "\x1b") is TypingOutcome.ABORT


def test_handle_key_tab_restarts(make_session):
    assert handle_key(make_session("one"), "\t") is TypingOutcome.RESTART


def test_handle_key_shift_tab_starts_new_round(make_session):
    assert handle_key(make_session("one"), curses.KEY_BTAB) is TypingOutcome.NEW


def test_handle_key_ignores_tab_and_shift_tab_when_not_restartable(make_session):
    session = make_session("one")

    for key in ("\t", curses.KEY_BTAB):
        assert handle_key(session, key, restartable=False) is None
    assert handle_key(session, "\x1b", restartable=False) is TypingOutcome.ABORT


def test_handle_key_types_printable_chars(make_session):
    session = make_session("ação")

    for char in "aç":
        assert handle_key(session, char) is None

    assert session.current_input == "aç"


def test_handle_key_backspace_deletes(make_session):
    session = make_session("one")
    handle_key(session, "o")

    handle_key(session, curses.KEY_BACKSPACE)

    assert session.current_input == ""


def test_handle_key_space_submits_word(make_session):
    session = make_session("one")
    handle_key(session, "o")

    handle_key(session, " ")

    assert list(session.typed_words) == ["o"]


def test_handle_key_ignores_non_printable_keys(make_session):
    session = make_session("one")

    assert handle_key(session, "\n") is None
    assert handle_key(session, curses.KEY_LEFT) is None
    assert session.current_input == ""


def test_run_typing_screen_finishes_session_when_limit_is_reached(make_terminal, make_session):
    session = make_session("one")
    terminal = make_terminal("o", None, "n")

    outcome = run_typing_screen(terminal, session, ReachedAfterChecks(2), "english")

    assert outcome is TypingOutcome.FINISHED
    assert session.is_finished
    assert session.current_input == "o"


def test_run_typing_screen_discards_key_read_after_limit_is_reached(make_terminal, make_session):
    session = make_session("one")

    outcome = run_typing_screen(make_terminal("o"), session, ReachedAfterChecks(1), "english")

    assert outcome is TypingOutcome.FINISHED
    assert session.current_input == ""


def test_run_typing_screen_finishes_right_after_last_word_is_typed(make_terminal, make_session):
    session = make_session("ab", "cd")

    outcome = run_typing_screen(make_terminal("a", "b"), session, WordLimit(1), "english")

    assert outcome is TypingOutcome.FINISHED
    assert session.is_finished


def test_run_typing_screen_returns_key_outcome(make_terminal, make_session):
    terminal = make_terminal("o", "\x1b")

    outcome = run_typing_screen(terminal, make_session("one"), TimeLimit(15), "english")

    assert outcome is TypingOutcome.ABORT


def test_run_typing_screen_draws_header_words_and_cursor(make_terminal, make_session):
    terminal = make_terminal("o", "x", "\t")

    run_typing_screen(terminal, make_session("one", "two"), TimeLimit(15), "english · 15s")

    palette = terminal.palette
    assert "english · 15s" in terminal.text
    stats_row = next(y for y, _, text, _ in terminal.writes if text == "15s")
    stats = [(x, text, attr) for y, x, text, attr in terminal.writes if y == stats_row]
    assert [(text, attr) for _, text, attr in stats] == [
        ("15s", palette.accent),
        ("  0.0", palette.accent),
        (" wpm", palette.muted),
        ("  0.0", palette.accent),
        (" raw", palette.muted),
        (" 50.0%", palette.accent),
        (" accuracy", palette.muted),
    ]
    assert [x - stats[0][0] for x, _, _ in stats] == [0, 6, 11, 18, 23, 30, 36]
    styled = [(text, attr) for _, _, text, attr in terminal.writes if len(text) == 1]
    assert styled[:4] == [
        ("o", palette.correct),
        ("n", palette.incorrect),
        ("e", palette.text),
        ("t", palette.text),
    ]
    first_char_x = next(x for _, x, text, _ in terminal.writes if text == "o")
    assert terminal.cursor[1] == first_char_x + 2


def ghost_typing(*chars_at):
    return GhostReplay(
        [
            KeystrokeEvent(elapsed, KeystrokeKind.CHARACTER, char, False, 0, 0)
            for elapsed, char in chars_at
        ]
    )


def written(terminal, attr):
    return [(x, text) for _, x, text, style in terminal.writes if style == attr]


def test_run_typing_screen_shows_ghost_caret_before_user_starts(make_terminal, make_session):
    terminal = make_terminal("\x1b")
    ghost = ghost_typing((0.0, "o"))

    run_typing_screen(terminal, make_session("one"), TimeLimit(15), "t", ghost)

    assert ghost.current_input == ""
    [(caret_x, caret_char)] = written(terminal, terminal.palette.ghost_caret)
    assert caret_char == "o"
    first_x = next(x for _, x, text, _ in terminal.writes if text == "o")
    assert caret_x == first_x


def test_run_typing_screen_replays_ghost_at_session_pace(make_terminal, make_session, clock):
    terminal = make_terminal("o", None, "\x1b")
    ghost = ghost_typing((0.0, "o"), (0.5, "x"), (2.0, "e"))
    session = make_session("one")

    def tick_clock(timeout_ms=-1):
        clock.now += 1
        return keys.pop(0)

    keys = ["o", None, "\x1b"]
    terminal.read_key = tick_clock

    run_typing_screen(terminal, session, TimeLimit(15), "t", ghost)

    assert ghost.current_input == "ox"
    palette = terminal.palette
    assert [text for _, text in written(terminal, palette.ghost_error)] == ["n"]
    assert [text for _, text in written(terminal, palette.ghost_caret)] == ["e"]


def test_run_typing_screen_marks_ghost_errors_ahead_of_user(make_terminal, make_session):
    terminal = make_terminal("o", "\x1b")
    ghost = ghost_typing((0.0, "o"), (0.0, "x"), (0.0, "e"))

    run_typing_screen(terminal, make_session("one"), TimeLimit(15), "t", ghost)

    palette = terminal.palette
    assert [text for _, text in written(terminal, palette.ghost_error)] == ["n"]
    assert [text for _, text in written(terminal, palette.ghost)] == ["e"]


def test_run_typing_screen_draws_ghost_caret_after_word_end(make_terminal, make_session):
    terminal = make_terminal("x", "\x1b")
    ghost = ghost_typing((0.0, "o"), (0.0, "n"))

    run_typing_screen(terminal, make_session("on", "it"), TimeLimit(15), "t", ghost)

    [(caret_x, caret_char)] = written(terminal, terminal.palette.ghost_caret)
    first_x = next(x for _, x, text, _ in terminal.writes if text == "o")
    assert (caret_x, caret_char) == (first_x + 2, " ")


def opponent(name="ana", color=2, current_index=0, input_length=0, wpm=0.0, finished=False):
    return OpponentView(name, color, current_index, input_length, wpm, finished)


def test_run_typing_screen_draws_opponent_carets_in_their_colors(make_terminal, make_session):
    terminal = make_terminal("\x1b")
    rivals = [opponent("ana", 2, 0, 1), opponent("bia", 4, 1, 5)]

    run_typing_screen(
        terminal, make_session("one", "two"), TimeLimit(15), "t", opponents=lambda: rivals
    )

    palette = terminal.palette
    first_x = next(x for _, x, text, _ in terminal.writes if text == "o")
    assert written(terminal, palette.players[2]) == [(first_x + 1, "n"), (2, " ana ")]
    [(caret_x, caret_char), _] = written(terminal, palette.players[4])
    assert (caret_x, caret_char) == (first_x + 4 + 3, " ")


def test_run_typing_screen_lists_opponents_with_wpm_and_finish_mark(make_terminal, make_session):
    terminal = make_terminal("\x1b")
    rivals = [opponent("ana", 0, wpm=61.6, finished=True), opponent("bia", 1, wpm=40)]

    run_typing_screen(terminal, make_session("one"), TimeLimit(15), "t", opponents=lambda: rivals)

    palette = terminal.palette
    row = next(y for y, _, text, _ in terminal.writes if text == " ana ")
    assert [(text, attr) for y, _, text, attr in terminal.writes if y == row] == [
        (" ana ", palette.players[0]),
        (" 62", palette.accent),
        (" wpm", palette.muted),
        (" ✓", palette.correct),
        (" bia ", palette.players[1]),
        (" 40", palette.accent),
        (" wpm", palette.muted),
    ]


def test_run_typing_screen_queries_opponents_every_frame(make_terminal, make_session):
    terminal = make_terminal("o", None, "\x1b")
    calls = []

    run_typing_screen(
        terminal,
        make_session("one"),
        TimeLimit(15),
        "t",
        opponents=lambda: calls.append(True) or [],
    )

    assert len(calls) == 3


def test_run_typing_screen_shows_leave_hint_when_not_restartable(make_terminal, make_session):
    terminal = make_terminal("\t", "\x1b", "\n")

    outcome = run_typing_screen(
        terminal, make_session("one"), TimeLimit(15), "t", restartable=False
    )

    assert outcome is TypingOutcome.ABORT
    assert "tab restart" not in terminal.text


def test_run_typing_screen_draws_leave_hint_in_danger(make_terminal, make_session):
    terminal = make_terminal("o", "n", "e")

    run_typing_screen(terminal, make_session("one"), WordLimit(1), "t", restartable=False)

    styled = [(text, attr) for *_, text, attr in terminal.writes]
    assert (LEAVE_HINT, terminal.palette.danger) in styled


def test_run_typing_screen_keeps_racing_when_leaving_is_cancelled(make_terminal, make_session):
    session = make_session("one")
    terminal = make_terminal("\x1b", "x", "o", "\x1b", "\n")

    run_typing_screen(terminal, session, TimeLimit(15), "t", restartable=False)

    assert session.current_input == "o"


def test_run_typing_screen_aborts_without_confirmation_when_restartable(
    make_terminal, make_session
):
    terminal = make_terminal("\x1b")

    assert (
        run_typing_screen(terminal, make_session("one"), TimeLimit(15), "t") is TypingOutcome.ABORT
    )
