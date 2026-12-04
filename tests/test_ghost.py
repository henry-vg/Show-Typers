from show_typers.ghost import GhostReplay
from show_typers.keystrokes import KeystrokeEvent, KeystrokeKind


def keystrokes(*keys):
    """Cria eventos a partir de pares (tempo, tecla), em que ' ' é espaço e '<' é backspace."""
    kinds = {" ": KeystrokeKind.SPACE, "<": KeystrokeKind.BACKSPACE}
    return [
        KeystrokeEvent(
            elapsed_seconds=elapsed,
            kind=kinds.get(key, KeystrokeKind.CHARACTER),
            char="" if key == "<" else key,
            is_error=False,
            word_index=0,
            correct_chars=0,
        )
        for elapsed, key in keys
    ]


def test_ghost_starts_with_nothing_typed():
    ghost = GhostReplay(keystrokes((0.0, "a")))

    assert ghost.current_index == 0
    assert ghost.current_input == ""
    assert ghost.typed_text(0) == ""


def test_advance_to_applies_events_up_to_the_given_time():
    ghost = GhostReplay(keystrokes((0.0, "o"), (0.5, "n"), (1.0, "e")))

    ghost.advance_to(0.5)
    assert ghost.current_input == "on"

    ghost.advance_to(2.0)
    assert ghost.current_input == "one"


def test_space_commits_the_typed_word():
    ghost = GhostReplay(keystrokes((0.0, "o"), (0.1, "x"), (0.2, " "), (0.3, "t")))

    ghost.advance_to(1)

    assert ghost.current_index == 1
    assert ghost.typed_text(0) == "ox"
    assert ghost.typed_text(1) == "t"
    assert ghost.typed_text(2) == ""


def test_backspace_deletes_and_returns_to_previous_word():
    ghost = GhostReplay(
        keystrokes((0.0, "o"), (0.1, "x"), (0.2, " "), (0.3, "<"), (0.4, "<"), (0.5, "n"))
    )

    ghost.advance_to(1)

    assert ghost.current_index == 0
    assert ghost.current_input == "on"


def test_backspace_with_nothing_typed_is_ignored():
    ghost = GhostReplay(keystrokes((0.0, "<"), (0.1, "a")))

    ghost.advance_to(1)

    assert ghost.current_input == "a"


def test_advance_to_earlier_time_keeps_state():
    ghost = GhostReplay(keystrokes((0.0, "a"), (1.0, "b")))
    ghost.advance_to(1.0)

    ghost.advance_to(0.5)

    assert ghost.current_input == "ab"
