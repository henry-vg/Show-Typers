import curses

import pytest
from show_typers.config import TextOptions
from show_typers.dictionaries import Dictionary
from show_typers.limits import TimeLimit
from show_typers.source_groups import group_sources
from show_typers.ui.setup_menu import (
    choose_config,
    choose_entry_and_options,
    choose_time_limit,
)

ENTER = "\n"
ESCAPE = "\x1b"
SPACE = " "
DOWN = curses.KEY_DOWN
UP = curses.KEY_UP

WORD_SOURCES = [Dictionary("English", ("house",)), Dictionary("Português", ("casa",))]
ENTRIES = group_sources(WORD_SOURCES)
PUNCTUATION_ROW = len(WORD_SOURCES)
GROUPED_SOURCES = [
    Dictionary("English", ("house",)),
    Dictionary("Default", ("casa",), group="Portuguese"),
    Dictionary("1k", ("tempo",), group="Portuguese"),
]


def test_choose_config_returns_selected_word_source_limit_and_options(make_terminal):
    terminal = make_terminal(DOWN, ENTER, DOWN, ENTER)

    config = choose_config(terminal, WORD_SOURCES, TextOptions(capitals=True))

    assert config.word_source.label == "Português"
    assert config.limit == TimeLimit(45)
    assert config.text_options == TextOptions(capitals=True)


def test_choose_config_starts_at_selected_word_source(make_terminal):
    config = choose_config(
        make_terminal(ENTER, ENTER), WORD_SOURCES, TextOptions(), default_source_index=1
    )

    assert config.word_source.label == "Português"


def test_choose_config_returns_none_on_escape(make_terminal):
    assert choose_config(make_terminal(ESCAPE), WORD_SOURCES, TextOptions()) is None


def test_choose_config_keeps_word_source_and_options_when_duration_is_cancelled(make_terminal):
    keys = [*[DOWN] * PUNCTUATION_ROW, SPACE, UP, ENTER, ESCAPE, ENTER, ENTER]

    config = choose_config(make_terminal(*keys), WORD_SOURCES, TextOptions())

    assert config.word_source.label == "Português"
    assert config.limit == TimeLimit(30)
    assert config.text_options.punctuation


def test_choose_config_picks_source_inside_group(make_terminal):
    terminal = make_terminal(DOWN, ENTER, DOWN, ENTER, ENTER)

    config = choose_config(terminal, GROUPED_SOURCES, TextOptions())

    assert config.word_source.label == "1k"


def test_choose_config_starts_group_at_default_source(make_terminal):
    terminal = make_terminal(ENTER, ENTER, ENTER)

    config = choose_config(terminal, GROUPED_SOURCES, TextOptions(), default_source_index=2)

    assert config.word_source.label == "1k"


def test_choose_config_goes_back_from_group_to_home(make_terminal):
    terminal = make_terminal(DOWN, ENTER, ESCAPE, UP, ENTER, ENTER)

    config = choose_config(terminal, GROUPED_SOURCES, TextOptions())

    assert config.word_source.label == "English"


def test_choose_config_goes_back_from_duration_to_group(make_terminal):
    terminal = make_terminal(DOWN, ENTER, ENTER, ESCAPE, DOWN, ENTER, ENTER)

    config = choose_config(terminal, GROUPED_SOURCES, TextOptions())

    assert config.word_source.label == "1k"


def test_choose_entry_and_options_marks_groups_with_arrow(make_terminal):
    terminal = make_terminal(ENTER)

    choose_entry_and_options(terminal, group_sources(GROUPED_SOURCES), TextOptions())

    assert "> English" in terminal.text
    assert "  Portuguese →" in terminal.text
    assert "Default" not in terminal.text


def test_choose_entry_and_options_returns_selected_index(make_terminal):
    terminal = make_terminal(DOWN, ENTER)

    assert choose_entry_and_options(terminal, ENTRIES, TextOptions()) == (
        1,
        TextOptions(),
    )


@pytest.mark.parametrize(
    ("row", "toggle_key", "expected"),
    [
        (0, SPACE, TextOptions(punctuation=True)),
        (1, ENTER, TextOptions(numbers=True)),
        (2, ENTER, TextOptions(capitals=True)),
        (3, SPACE, TextOptions(diacritics=False)),
    ],
)
def test_choose_entry_and_options_toggles_each_option(make_terminal, row, toggle_key, expected):
    moves_to_toggle = [DOWN] * (PUNCTUATION_ROW + row)
    moves_back = [UP] * (PUNCTUATION_ROW + row)
    terminal = make_terminal(*moves_to_toggle, toggle_key, *moves_back, ENTER)

    assert choose_entry_and_options(terminal, ENTRIES, TextOptions()) == (0, expected)


def test_choose_entry_and_options_toggles_back(make_terminal):
    terminal = make_terminal(*[DOWN] * PUNCTUATION_ROW, SPACE, SPACE, ESCAPE)

    assert choose_entry_and_options(terminal, ENTRIES, TextOptions()) is None


def test_choose_entry_and_options_ignores_space_on_entry(make_terminal):
    terminal = make_terminal(SPACE, ENTER)

    assert choose_entry_and_options(terminal, ENTRIES, TextOptions()) == (
        0,
        TextOptions(),
    )


def test_choose_entry_and_options_wraps_from_top_to_last_toggle(make_terminal):
    terminal = make_terminal(UP, SPACE, DOWN, ENTER)

    assert choose_entry_and_options(terminal, ENTRIES, TextOptions()) == (
        0,
        TextOptions(diacritics=False),
    )


def test_choose_entry_and_options_draws_labels_and_toggle_states(make_terminal):
    terminal = make_terminal(ENTER)

    choose_entry_and_options(terminal, ENTRIES, TextOptions(punctuation=True))

    for expected in (
        "> English",
        "  Português",
        "[x] Punctuation",
        "[ ] Numbers",
        "[ ] Capitals",
        "[x] Diacritics",
    ):
        assert expected in terminal.text
    headings = [text for _, _, text, attr in terminal.writes if attr == terminal.palette.muted]
    assert "DICTIONARY" in headings
    assert "OPTIONS" in headings
    assert "space" not in terminal.text


@pytest.mark.parametrize(
    ("moves", "seconds"),
    [([UP], 15), ([], 30), ([DOWN], 45), ([DOWN, DOWN], 60)],
)
def test_choose_time_limit_returns_preset_starting_at_30_seconds(make_terminal, moves, seconds):
    terminal = make_terminal(*moves, ENTER)

    assert choose_time_limit(terminal) == TimeLimit(seconds)


def test_choose_time_limit_returns_custom_seconds(make_terminal):
    terminal = make_terminal(*([DOWN] * 3), ENTER, "9", "0", ENTER)

    assert choose_time_limit(terminal) == TimeLimit(90)


def test_choose_time_limit_goes_back_to_presets_when_custom_is_cancelled(make_terminal):
    terminal = make_terminal(*([DOWN] * 3), ENTER, ESCAPE, ENTER)

    assert choose_time_limit(terminal) == TimeLimit(30)


def test_choose_time_limit_returns_none_on_escape(make_terminal):
    assert choose_time_limit(make_terminal(ESCAPE)) is None
