import curses

import pytest

from show_typers.config import SessionConfig, TextOptions
from show_typers.consistency import Consistency
from show_typers.dictionaries import Dictionary
from show_typers.limits import TimeLimit, WordLimit
from show_typers.round_result import RoundResult
from show_typers.stats import CharacterCounts, SessionStats
from show_typers.timeline import TimelinePoint
from show_typers.ui.chart import ERROR_MARKER
from show_typers.ui.results_screen import ResultsAction, show_results

STATS = SessionStats(
    wpm=72.345,
    raw_wpm=80.04,
    accuracy=96.789,
    characters=CharacterCounts(correct=150, incorrect=3, extra=1, missed=2),
    elapsed_seconds=23.44,
)
CONSISTENCY = Consistency(burst=78.4234, key=65.0791)
RESULT = RoundResult(STATS, CONSISTENCY)
PREVIOUS = RoundResult(
    SessionStats(
        wpm=68.12,
        raw_wpm=75.5,
        accuracy=94.04,
        characters=CharacterCounts(correct=140, incorrect=8, extra=0, missed=4),
        elapsed_seconds=25.01,
    ),
    Consistency(burst=70.04, key=60.0),
)
CONFIG = SessionConfig(
    word_source=Dictionary("English", ("a",)), limit=TimeLimit(30), text_options=TextOptions()
)
TIMELINE = [
    TimelinePoint(second=1, wpm=60, raw_wpm=60, burst_wpm=60, errors=0),
    TimelinePoint(second=2, wpm=70, raw_wpm=75, burst_wpm=70, errors=1),
    TimelinePoint(second=3, wpm=72, raw_wpm=80, burst_wpm=72, errors=0),
]
LEFT = curses.KEY_LEFT
RIGHT = curses.KEY_RIGHT
ENTER = "\n"


def show(terminal, timeline=TIMELINE, config=CONFIG, previous=None):
    return show_results(terminal, RESULT, previous, timeline, config)


@pytest.mark.parametrize(
    ("keys", "action"),
    [
        ([ENTER], ResultsAction.REPEAT),
        ([RIGHT, ENTER], ResultsAction.NEXT),
        ([RIGHT, RIGHT, ENTER], ResultsAction.MENU),
        ([RIGHT, RIGHT, RIGHT, ENTER, ENTER], ResultsAction.QUIT),
        ([LEFT, ENTER, ENTER], ResultsAction.QUIT),
        ([LEFT, LEFT, RIGHT, ENTER, ENTER], ResultsAction.QUIT),
    ],
)
def test_show_results_selects_action_with_arrows(make_terminal, keys, action):
    assert show(make_terminal(*keys)) is action


def test_show_results_asks_before_quitting_and_stays_when_cancelled(make_terminal):
    terminal = make_terminal(LEFT, ENTER, "x", RIGHT, ENTER)

    assert show(terminal) is ResultsAction.REPEAT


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
        "consistency",
        "78.4% (key 65.1%)",
        "correct/incorrect/extra/missed",
        "150/3/1/2",
    ):
        assert expected in terminal.text
    texts = [text for _, _, text, _ in terminal.writes]
    assert "time" not in texts
    assert "30.1" not in terminal.text


STAT_LABELS = (
    "words per minute",
    "raw",
    "accuracy",
    "consistency",
    "correct/incorrect/extra/missed",
)
STAT_VALUES = ("72.3", "80.0", "96.8%", "78.4% (key 65.1%)", "150/3/1/2")


def stat_rows(terminal):
    """Pares (rótulos, valores) de cada linha de métricas, de cima para baixo, com a linha
    em que estão os rótulos."""
    label_ys = sorted({y for y, _, text, _ in terminal.writes if text.strip() in STAT_LABELS})

    def row(y):
        return [(x, text) for row_y, x, text, _ in terminal.writes if row_y == y]

    return [(y, row(y), row(y + 1)) for y in label_ys]


def test_show_results_draws_each_value_below_its_label_in_one_row(make_terminal):
    terminal = make_terminal(ENTER)
    terminal.size = (40, 140)

    show(terminal)

    [(_, labels, values)] = stat_rows(terminal)
    assert [text.strip() for _, text in labels] == list(STAT_LABELS)
    assert [text.strip() for _, text in values] == list(STAT_VALUES)
    assert [(x, len(text)) for x, text in labels] == [(x, len(text)) for x, text in values]


def test_show_results_wraps_stats_that_do_not_fit_the_width(make_terminal):
    terminal = make_terminal(ENTER)

    show(terminal)

    (first_y, first_labels, _), (second_y, second_labels, second_values) = stat_rows(terminal)
    assert [text.strip() for _, text in first_labels] == list(STAT_LABELS[:4])
    assert [text.strip() for _, text in second_labels] == list(STAT_LABELS[4:])
    assert [text.strip() for _, text in second_values] == list(STAT_VALUES[4:])
    assert second_y == first_y + 3
    _, width = terminal.size
    assert all(x + len(text) <= width for x, text in first_labels + second_labels)


def test_show_results_draws_previous_values_below_current_ones(make_terminal):
    terminal = make_terminal(ENTER)
    terminal.size = (40, 140)

    show(terminal, previous=PREVIOUS)

    [(labels_y, labels, values)] = stat_rows(terminal)
    previous_row = [(x, text, attr) for y, x, text, attr in terminal.writes if y == labels_y + 2]
    assert [text.strip() for _, text, _ in previous_row] == [
        "vs 68.1",
        "vs 75.5",
        "vs 94.0%",
        "vs 70.0% (key 60.0%)",
        "vs 140/8/0/4",
    ]
    assert {attr for _, _, attr in previous_row} == {terminal.palette.muted}
    assert [x for x, _ in values] == [x for x, _, _ in previous_row]


def test_show_results_draws_previous_time_in_words_mode(make_terminal):
    terminal = make_terminal(ENTER)
    config = SessionConfig(
        word_source=Dictionary("English", ("a",)), limit=WordLimit(35), text_options=TextOptions()
    )

    show(terminal, config=config, previous=PREVIOUS)

    assert "vs 25.0s" in [text.strip() for _, _, text, _ in terminal.writes]


def test_show_results_omits_previous_values_without_previous_round(make_terminal):
    terminal = make_terminal(ENTER)

    show(terminal)

    assert "vs " not in terminal.text


def test_show_results_keeps_previous_values_when_stats_wrap(make_terminal):
    terminal = make_terminal(ENTER)

    show(terminal, previous=PREVIOUS)

    (first_y, _, _), (second_y, _, _) = stat_rows(terminal)
    assert second_y == first_y + 4
    assert "vs 140/8/0/4" in [text.strip() for _, _, text, _ in terminal.writes]
    assert max(y for y, _, _, _ in terminal.writes) < terminal.size[0]


def test_show_results_shows_elapsed_time_in_words_mode(make_terminal):
    terminal = make_terminal(ENTER)
    config = SessionConfig(
        word_source=Dictionary("English", ("a",)), limit=WordLimit(35), text_options=TextOptions()
    )

    show(terminal, config=config)

    assert "English · 35 words" in terminal.text
    labels = [text.strip() for _, _, text, _ in terminal.writes]
    assert "time" in labels
    assert "23.4s" in labels


def test_show_results_hides_elapsed_time_in_time_mode(make_terminal):
    terminal = make_terminal(ENTER)

    show(terminal)

    labels = [text.strip() for _, _, text, _ in terminal.writes]
    assert "time" not in labels
    assert "23.4s" not in labels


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
    quit_attr = next(attr for _, _, text, attr in terminal.writes if text == "  quit")
    assert quit_attr == terminal.palette.danger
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
