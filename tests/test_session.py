from show_typers.keystrokes import KeystrokeEvent, KeystrokeKind
from show_typers.session import TypingSession


def type_text(session, text):
    for char in text:
        if char == " ":
            session.submit_word()
        else:
            session.type_char(char)


def test_session_buffers_lookahead_words(make_session):
    session = make_session("one", "two")

    assert list(session.words) == ["one", "two", "one", "two"]
    assert session.current_word == "one"


def test_elapsed_is_zero_before_first_keystroke(make_session, clock):
    session = make_session("one")
    clock.now = 10

    assert not session.is_started
    assert session.elapsed_seconds == 0.0


def test_elapsed_counts_from_first_keystroke(make_session, clock):
    session = make_session("one")
    clock.now = 10
    session.type_char("o")
    clock.now = 12.5

    assert session.is_started
    assert session.elapsed_seconds == 2.5


def test_start_counts_elapsed_before_first_keystroke(make_session, clock):
    session = make_session("one")
    clock.now = 10
    session.start()
    clock.now = 13
    session.type_char("o")

    assert session.is_started
    assert session.elapsed_seconds == 3


def test_elapsed_freezes_when_finished(make_session, clock):
    session = make_session("one")
    session.type_char("o")
    clock.now = 3
    session.finish()
    clock.now = 9
    session.finish()

    assert session.is_finished
    assert session.elapsed_seconds == 3


def test_type_char_counts_correct_and_incorrect_keystrokes(make_session):
    session = make_session("one")

    type_text(session, "oxe")

    assert session.current_input == "oxe"
    assert (session.correct_keystrokes, session.total_keystrokes) == (2, 3)


def test_type_char_beyond_word_length_is_incorrect(make_session):
    session = make_session("on")

    type_text(session, "onx")

    assert (session.correct_keystrokes, session.total_keystrokes) == (2, 3)


def test_type_char_is_ignored_after_finish(make_session):
    session = make_session("one")
    session.finish()

    session.type_char("o")

    assert session.current_input == ""
    assert session.total_keystrokes == 0


def test_submit_word_commits_input_and_counts_space(make_session):
    session = make_session("one", "two")

    type_text(session, "one tw ")

    assert list(session.typed_words) == ["one", "tw"]
    assert session.current_index == 2
    assert session.current_input == ""
    assert (session.correct_keystrokes, session.total_keystrokes) == (6, 7)


def test_submit_word_extends_buffer(make_session):
    session = make_session("one", "two")

    type_text(session, "one ")

    assert len(session.words) == 5


def test_submit_word_is_ignored_with_empty_input(make_session):
    session = make_session("one")

    session.submit_word()

    assert session.current_index == 0
    assert session.total_keystrokes == 0


def test_submit_word_is_ignored_after_finish(make_session):
    session = make_session("one")
    session.type_char("o")
    session.finish()

    session.submit_word()

    assert session.current_index == 0


def test_backspace_removes_last_char(make_session):
    session = make_session("one")
    type_text(session, "on")

    session.backspace()

    assert session.current_input == "o"


def test_backspace_returns_to_previous_incorrect_word(make_session):
    session = make_session("one", "two")
    type_text(session, "onx ")

    session.backspace()

    assert session.current_index == 0
    assert session.current_input == "onx"


def test_backspace_does_not_return_to_previous_correct_word(make_session):
    session = make_session("one", "two")
    type_text(session, "one ")

    session.backspace()

    assert session.current_index == 1
    assert session.current_input == ""


def test_backspace_does_nothing_at_session_start(make_session):
    session = make_session("one")

    session.backspace()

    assert session.current_index == 0
    assert session.current_input == ""


def test_backspace_is_ignored_after_finish(make_session):
    session = make_session("one")
    session.type_char("o")
    session.finish()

    session.backspace()

    assert session.current_input == "o"


def test_typed_text_returns_committed_current_and_pending_text(make_session):
    session = make_session("one", "two", "six")
    type_text(session, "onx tw")

    assert session.typed_text(0) == "onx"
    assert session.typed_text(1) == "tw"
    assert session.typed_text(2) == ""


def test_correct_chars_counts_correct_words_with_space_and_correct_prefix(make_session):
    session = make_session("one", "two", "six")
    type_text(session, "one tx")

    assert session.correct_chars == 4

    session.backspace()
    assert session.correct_chars == 5


def test_correct_chars_ignores_incorrect_committed_words(make_session):
    session = make_session("one", "two")
    type_text(session, "onx tw")

    assert session.correct_chars == 2


def test_type_char_notifies_keystroke(make_session, clock):
    events = []
    session = make_session("one", on_keystroke=events.append)
    clock.now = 5
    session.type_char("o")
    clock.now = 6.5
    session.type_char("x")

    assert events == [
        KeystrokeEvent(0.0, KeystrokeKind.CHARACTER, "o", False, 0, 1),
        KeystrokeEvent(1.5, KeystrokeKind.CHARACTER, "x", True, 0, 0),
    ]


def test_submit_word_notifies_space_with_submitted_word_index(make_session):
    events = []
    session = make_session("on", "x", on_keystroke=events.append)
    type_text(session, "on x ")

    spaces = [event for event in events if event.kind is KeystrokeKind.SPACE]
    assert [(event.word_index, event.is_error, event.correct_chars) for event in spaces] == [
        (0, False, 3),
        (1, False, 5),
    ]


def test_submit_word_notifies_incorrect_space_as_error(make_session):
    events = []
    session = make_session("on", on_keystroke=events.append)
    type_text(session, "o ")

    assert events[-1].kind is KeystrokeKind.SPACE
    assert events[-1].is_error


def test_backspace_notifies_without_error(make_session):
    events = []
    session = make_session("one", "two", on_keystroke=events.append)
    type_text(session, "ox ")

    session.backspace()
    session.backspace()

    backspaces = events[-2:]
    assert all(event.kind is KeystrokeKind.BACKSPACE for event in backspaces)
    assert [(event.word_index, event.is_error, event.correct_chars) for event in backspaces] == [
        (0, False, 0),
        (0, False, 1),
    ]


def test_ignored_keys_do_not_notify(make_session):
    events = []
    session = make_session("one", "two", on_keystroke=events.append)

    session.backspace()
    session.submit_word()
    type_text(session, "one ")
    session.backspace()
    session.finish()
    session.type_char("t")

    assert [event.kind for event in events] == [KeystrokeKind.CHARACTER] * 3 + [KeystrokeKind.SPACE]


def test_session_accepts_a_finite_word_stream(clock):
    session = TypingSession(iter(["ab", "cd"]), clock=clock, lookahead=5)
    for word in ("ab", "cd"):
        for char in word:
            session.type_char(char)
        session.submit_word()

    assert session.words == ["ab", "cd"]
    assert session.current_word == ""
    assert session.correct_chars == 6
