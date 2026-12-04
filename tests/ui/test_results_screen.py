import curses

import pytest
from show_typers.config import SessionConfig, TextOptions
from show_typers.dictionaries import Dictionary
from show_typers.limits import TimeLimit
from show_typers.stats import CharacterCounts, SessionStats
from show_typers.timeline import TimelinePoint
from show_typers.ui.chart import ERROR_MARKER
from show_typers.ui.results_screen import ResultsAction, show_results

STATS = SessionStats(
    wpm=72.345,
    raw_wpm=80.04,
    accuracy=96.789,
    characters=CharacterCounts(correct=150, incorrect=3, extra=1, missed=2),
)
CONFIG = SessionConfig(
    word_source=Dictionary("English", ("a",)), limit=TimeLimit(30), text_options=TextOptions()
)
TIMELINE = [
    TimelinePoint(second=1, wpm=60, burst_wpm=60, errors=0),
    TimelinePoint(second=2, wpm=70, burst_wpm=70, errors=1),
    TimelinePoint(second=3, wpm=72, burst_wpm=72, errors=0),
]
LEFT = curses.KEY_LEFT
RIGHT = curses.KEY_RIGHT
ENTER = "\n"


def show(terminal, timeline=TIMELINE):
    return show_results(terminal, STATS, timeline, CONFIG)


@pytest.mark.parametrize(
    ("keys", "action"),
    [
        ([ENTER], ResultsAction.REPEAT),
        ([RIGHT, ENTER], ResultsAction.NEXT),
        ([RIGHT, RIGHT, ENTER], ResultsAction.MENU),
        ([RIGHT, RIGHT, RIGHT, ENTER], ResultsAction.QUIT),
        ([LEFT, ENTER], ResultsAction.QUIT),
        ([LEFT, LEFT, RIGHT, ENTER], ResultsAction.QUIT),
    ],
)
def test_show_results_selects_action_with_arrows(make_terminal, keys, action):
    assert show(make_terminal(*keys)) is action


@pytest.mark.parametrize(
    ("key", "action"),
    [("\t", ResultsAction.NEXT), ("\x1b", ResultsAction.MENU)],
)
def test_show_results_shortcuts(make_terminal, key, action):
    assert show(make_terminal(RIGHT, RIGHT, key)) is action


def test_show_results_ignores_letters_typed_after_the_round(make_terminal):
    assert show(make_terminal("h", "l", "j", "k", "q", " ", ENTER)) is ResultsAction.REPEAT


def test_show_results_draws_stats_with_one_decimal(make_terminal):
    terminal = make_terminal(ENTER)

    show(terminal)

    for expected in (
        "English · 30s",
        "words per minute",
        "72.3",
        "raw",
        "80.0",
        "96.8%",
        "correct/incorrect/extra/missed",
        "150/3/1/2",
    ):
        assert expected in terminal.text
    texts = [text for _, _, text, _ in terminal.writes]
    assert "time" not in texts
    assert "30.1" not in terminal.text


def test_show_results_draws_each_value_below_its_label_in_one_row(make_terminal):
    terminal = make_terminal(ENTER)

    show(terminal)

    labels_row = next(y for y, _, text, _ in terminal.writes if "words per minute" in text)

    def row(y):
        return [(x, text) for row_y, x, text, _ in terminal.writes if row_y == y]

    labels, values = row(labels_row), row(labels_row + 1)
    assert [text.strip() for _, text in labels] == [
        "words per minute",
        "raw",
        "accuracy",
        "correct/incorrect/extra/missed",
    ]
    assert [text.strip() for _, text in values] == ["72.3", "80.0", "96.8%", "150/3/1/2"]
    assert [(x, len(text)) for x, text in labels] == [(x, len(text)) for x, text in values]


def test_show_results_hint_lists_only_selection_keys(make_terminal):
    terminal = make_terminal(ENTER)

    show(terminal)

    assert "←/→ select · enter confirm" in terminal.text
    assert "tab" not in terminal.text
    assert "esc" not in terminal.text


def test_show_results_draws_actions_with_selection(make_terminal):
    terminal = make_terminal(RIGHT, ENTER)

    show(terminal)

    labels = ("repeat", "next", "menu", "quit")
    actions = [text for _, _, text, _ in terminal.writes if text[2:] in labels]
    assert actions == ["  repeat", "> next", "  menu", "  quit"]
    assert len({y for y, _, text, _ in terminal.writes if text in actions}) == 1


def test_show_results_draws_chart_between_stats_and_actions(make_terminal):
    terminal = make_terminal(ENTER)

    show(terminal)

    error_marks = [(y, attr) for y, _, text, attr in terminal.writes if text == ERROR_MARKER]
    accuracy_row = next(y for y, _, text, _ in terminal.writes if text == "accuracy")
    actions_row = next(y for y, _, text, _ in terminal.writes if text == "> repeat")
    assert len(error_marks) == 1
    error_row, error_attr = error_marks[0]
    assert accuracy_row < error_row < actions_row
    assert error_attr == terminal.palette.incorrect
    assert max(y for y, _, _, _ in terminal.writes) < terminal.size[0]


def test_show_results_skips_chart_without_timeline(make_terminal):
    terminal = make_terminal(ENTER)

    show(terminal, timeline=[])

    assert ERROR_MARKER not in terminal.text


def test_show_results_skips_chart_when_terminal_is_too_short(make_terminal):
    terminal = make_terminal(ENTER)
    terminal.size = (15, 80)

    show(terminal)

    assert ERROR_MARKER not in terminal.text
    assert "> repeat" in terminal.text
