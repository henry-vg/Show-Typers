import json

from show_typers.keystroke_log import KeystrokeLog
from show_typers.keystrokes import KeystrokeEvent, KeystrokeKind

EVENTS = [
    KeystrokeEvent(0.0, KeystrokeKind.CHARACTER, "ç", False, 0, 1),
    KeystrokeEvent(0.4, KeystrokeKind.SPACE, " ", True, 0, 1),
    KeystrokeEvent(0.9, KeystrokeKind.BACKSPACE, "", False, 0, 1),
]


def test_append_and_read_round_trip(tmp_path):
    log = KeystrokeLog(tmp_path / "keystrokes.jsonl")

    for event in EVENTS:
        log.append(event)

    assert log.read() == EVENTS


def test_append_writes_one_json_object_per_line(tmp_path):
    log = KeystrokeLog(tmp_path / "keystrokes.jsonl")

    log.append(EVENTS[0])

    lines = log.path.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line) for line in lines] == [
        {
            "elapsed_seconds": 0.0,
            "kind": "character",
            "char": "ç",
            "is_error": False,
            "word_index": 0,
            "correct_chars": 1,
        }
    ]


def test_clear_discards_previous_events(tmp_path):
    log = KeystrokeLog(tmp_path / "keystrokes.jsonl")
    log.append(EVENTS[0])

    log.clear()

    assert log.read() == []


def test_read_returns_empty_when_file_does_not_exist(tmp_path):
    assert KeystrokeLog(tmp_path / "missing.jsonl").read() == []


def test_temporary_log_lives_only_inside_the_block():
    with KeystrokeLog.temporary() as log:
        log.append(EVENTS[0])
        assert log.read() == EVENTS[:1]
        directory = log.path.parent

    assert not directory.exists()
