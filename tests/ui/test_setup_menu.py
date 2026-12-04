import curses

import pytest

from show_typers.config import TextOptions
from show_typers.dictionaries import Dictionary
from show_typers.limits import LimitMode, TimeLimit, WordLimit
from show_typers.source_groups import group_sources
from show_typers.ui.setup_menu import (
    HOME_FIXED_ROWS,
    MODES,
    TOGGLE_NAMES,
    HomeChoice,
    choose_config,
    choose_home,
    choose_time_limit,
    choose_word_limit,
)

ENTER = "\n"
ESCAPE = "\x1b"
SPACE = " "
DOWN = curses.KEY_DOWN
UP = curses.KEY_UP
TIME = LimitMode.TIME
WORDS = LimitMode.WORDS

WORD_SOURCES = [Dictionary("English", ("house",)), Dictionary("Português", ("casa",))]
ENTRIES = group_sources(WORD_SOURCES)
GROUPED_SOURCES = [
    Dictionary("English", ("house",)),
    Dictionary("Default", ("casa",), group="Portuguese"),
    Dictionary("1k", ("tempo",), group="Portuguese"),
]
MANY_ENTRIES = group_sources([Dictionary(f"Language {index}", ("a",)) for index in range(6)])


def up_to_toggle(row):
    """Teclas para ir do primeiro dicionário até a opção na linha `row`."""
    return [UP] * (len(TOGGLE_NAMES) - row)


def up_to_mode(mode):
    """Teclas para ir do primeiro dicionário até o modo `mode`."""
    return [UP] * (len(TOGGLE_NAMES) + len(MODES) - MODES.index(mode))


def back_down(moves):
    return [DOWN] * len(moves)


def scroll_markers(terminal):
    return [text for _, _, text, _ in terminal.writes if text in ("↑", "↓")]


def test_choose_config_returns_selected_word_source_limit_and_options(make_terminal):
    terminal = make_terminal(DOWN, ENTER, DOWN, ENTER)

    config = choose_config(terminal, WORD_SOURCES, TextOptions(capitals=True), TIME)

    assert config.word_source.label == "Português"
    assert config.limit == TimeLimit(45)
    assert config.text_options == TextOptions(capitals=True)


@pytest.mark.parametrize(("moves", "count"), [([], 15), ([DOWN], 35), ([UP, UP], 100)])
def test_choose_config_chooses_word_count_in_words_mode(make_terminal, moves, count):
    terminal = make_terminal(ENTER, *moves, ENTER)

    config = choose_config(terminal, WORD_SOURCES, TextOptions(), WORDS)

    assert config.limit == WordLimit(count)


def test_choose_config_uses_mode_chosen_on_home(make_terminal):
    moves = up_to_mode(WORDS)
    terminal = make_terminal(*moves, ENTER, *back_down(moves), ENTER, ENTER)

    config = choose_config(terminal, WORD_SOURCES, TextOptions(), TIME)

    assert config.limit == WordLimit(15)


def test_choose_config_starts_at_selected_word_source(make_terminal):
    config = choose_config(
        make_terminal(ENTER, ENTER), WORD_SOURCES, TextOptions(), TIME, default_source_index=1
    )

    assert config.word_source.label == "Português"


def test_choose_config_returns_none_on_escape(make_terminal):
    assert choose_config(make_terminal(ESCAPE), WORD_SOURCES, TextOptions(), TIME) is None


def test_choose_config_keeps_word_source_and_options_when_limit_is_cancelled(make_terminal):
    moves = up_to_toggle(0)
    keys = [*moves, SPACE, *back_down(moves), DOWN, ENTER, ESCAPE, ENTER, ENTER]

    config = choose_config(make_terminal(*keys), WORD_SOURCES, TextOptions(), TIME)

    assert config.word_source.label == "Português"
    assert config.limit == TimeLimit(30)
    assert config.text_options.punctuation


def test_choose_config_picks_source_inside_group(make_terminal):
    terminal = make_terminal(DOWN, ENTER, DOWN, ENTER, ENTER)

    config = choose_config(terminal, GROUPED_SOURCES, TextOptions(), TIME)

    assert config.word_source.label == "1k"


def test_choose_config_starts_group_at_default_source(make_terminal):
    terminal = make_terminal(ENTER, ENTER, ENTER)

    config = choose_config(terminal, GROUPED_SOURCES, TextOptions(), TIME, default_source_index=2)

    assert config.word_source.label == "1k"


def test_choose_config_goes_back_from_group_to_home(make_terminal):
    terminal = make_terminal(DOWN, ENTER, ESCAPE, UP, ENTER, ENTER)

    config = choose_config(terminal, GROUPED_SOURCES, TextOptions(), TIME)

    assert config.word_source.label == "English"


def test_choose_config_goes_back_from_limit_to_group(make_terminal):
    terminal = make_terminal(DOWN, ENTER, ENTER, ESCAPE, DOWN, ENTER, ENTER)

    config = choose_config(terminal, GROUPED_SOURCES, TextOptions(), TIME)

    assert config.word_source.label == "1k"


def test_choose_home_starts_at_initial_entry(make_terminal):
    terminal = make_terminal(ENTER)

    assert choose_home(terminal, ENTRIES, TextOptions(), TIME, initial_entry=1) == HomeChoice(
        1, TextOptions(), TIME
    )


def test_choose_home_returns_selected_entry(make_terminal):
    terminal = make_terminal(DOWN, ENTER)

    assert choose_home(terminal, ENTRIES, TextOptions(), TIME) == HomeChoice(1, TextOptions(), TIME)


@pytest.mark.parametrize(
    ("target", "key", "initial"),
    [(WORDS, ENTER, TIME), (WORDS, SPACE, TIME), (TIME, ENTER, WORDS)],
)
def test_choose_home_selects_mode(make_terminal, target, key, initial):
    moves = up_to_mode(target)
    terminal = make_terminal(*moves, key, *back_down(moves), ENTER)

    assert choose_home(terminal, ENTRIES, TextOptions(), initial).mode is target


@pytest.mark.parametrize(
    ("row", "toggle_key", "expected"),
    [
        (0, SPACE, TextOptions(punctuation=True)),
        (1, ENTER, TextOptions(numbers=True)),
        (2, SPACE, TextOptions(symbols=True)),
        (3, ENTER, TextOptions(capitals=True)),
        (4, SPACE, TextOptions(diacritics=False)),
    ],
)
def test_choose_home_toggles_each_option(make_terminal, row, toggle_key, expected):
    moves = up_to_toggle(row)
    terminal = make_terminal(*moves, toggle_key, *back_down(moves), ENTER)

    assert choose_home(terminal, ENTRIES, TextOptions(), TIME).options == expected


def test_choose_home_toggles_back(make_terminal):
    terminal = make_terminal(*up_to_toggle(0), SPACE, SPACE, ESCAPE)

    assert choose_home(terminal, ENTRIES, TextOptions(), TIME) is None


def test_choose_home_ignores_space_on_entry(make_terminal):
    terminal = make_terminal(SPACE, ENTER)

    assert choose_home(terminal, ENTRIES, TextOptions(), TIME) == HomeChoice(0, TextOptions(), TIME)


def test_choose_home_wraps_from_last_entry_to_first_mode(make_terminal):
    terminal = make_terminal(DOWN, DOWN, ENTER, UP, ENTER)

    assert choose_home(terminal, ENTRIES, TextOptions(), WORDS) == HomeChoice(
        1, TextOptions(), TIME
    )


def test_choose_home_draws_sections_and_states(make_terminal):
    terminal = make_terminal(ENTER)

    choose_home(terminal, ENTRIES, TextOptions(punctuation=True), WORDS)

    for expected in (
        "  ( ) time",
        "  (•) words",
        "> English",
        "  Português",
        "[x] Punctuation",
        "[ ] Numbers",
        "[ ] Symbols",
        "[ ] Capitals",
        "[x] Diacritics",
    ):
        assert expected in terminal.text
    headings = [text for y, _, text, attr in terminal.writes if attr == terminal.palette.muted]
    assert [heading for heading in headings if heading.isupper()] == [
        "MODE",
        "OPTIONS",
        "DICTIONARY",
    ]


@pytest.mark.parametrize(
    ("moves", "hint"),
    [
        ([], "enter continue"),
        (up_to_toggle(0), "enter toggle"),
        (up_to_mode(TIME), "enter select mode"),
    ],
)
def test_choose_home_hint_describes_what_enter_does_on_selection(make_terminal, moves, hint):
    terminal = make_terminal(*moves, ESCAPE)

    choose_home(terminal, ENTRIES, TextOptions(), TIME)

    assert hint in terminal.text


def test_choose_home_marks_groups_with_arrow(make_terminal):
    terminal = make_terminal(ENTER)

    choose_home(terminal, group_sources(GROUPED_SOURCES), TextOptions(), TIME)

    assert "> English" in terminal.text
    assert "  Portuguese →" in terminal.text
    assert "Default" not in terminal.text


def test_choose_home_shows_every_entry_when_they_fit(make_terminal):
    terminal = make_terminal(ENTER)
    terminal.size = (HOME_FIXED_ROWS + len(MANY_ENTRIES), 80)

    choose_home(terminal, MANY_ENTRIES, TextOptions(), TIME)

    assert all(entry.name in terminal.text for entry in MANY_ENTRIES)
    assert scroll_markers(terminal) == []


def test_choose_home_scrolls_entries_to_keep_selection_visible(make_terminal):
    terminal = make_terminal(DOWN, DOWN, DOWN, DOWN, ENTER)
    terminal.size = (HOME_FIXED_ROWS + 3, 80)

    choice = choose_home(terminal, MANY_ENTRIES, TextOptions(), TIME)

    assert choice.entry_index == 4
    shown = [entry.name for entry in MANY_ENTRIES if entry.name in terminal.text]
    assert shown == ["Language 2", "Language 3", "Language 4"]
    assert scroll_markers(terminal) == ["↑", "↓"]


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


@pytest.mark.parametrize(
    ("moves", "count"),
    [([], 15), ([DOWN], 35), ([DOWN, DOWN], 50), ([DOWN, DOWN, DOWN], 100)],
)
def test_choose_word_limit_returns_preset_starting_at_15_words(make_terminal, moves, count):
    terminal = make_terminal(*moves, ENTER)

    assert choose_word_limit(terminal) == WordLimit(count)


def test_choose_word_limit_returns_custom_count(make_terminal):
    terminal = make_terminal(UP, ENTER, "2", "5", ENTER)

    assert choose_word_limit(terminal) == WordLimit(25)


def test_choose_word_limit_draws_title_and_labels(make_terminal):
    terminal = make_terminal(ENTER)

    choose_word_limit(terminal)

    for expected in ("WORDS", "> 15 words", "  35 words", "  custom"):
        assert expected in terminal.text
