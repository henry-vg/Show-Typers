from collections.abc import Sequence
from dataclasses import fields, replace

from show_typers.config import SessionConfig, TextOptions, WordSource
from show_typers.limits import TimeLimit
from show_typers.source_groups import SourceEntry, group_sources
from show_typers.ui.keys import DOWN_KEYS, ENTER_KEYS, ESCAPE, SPACE, UP_KEYS
from show_typers.ui.menu import (
    APP_TITLE_LINES,
    Selection,
    draw_app_title,
    draw_vertical_options,
    option_width,
    prompt_positive_int,
    select_option,
)
from show_typers.ui.terminal import Terminal

TIME_PRESETS_SECONDS = (15, 30, 45, 60)
DEFAULT_DURATION_SECONDS = 30
CUSTOM_OPTION = "custom"
MAX_CUSTOM_SECONDS_DIGITS = 4
DICTIONARY_TITLE = "DICTIONARY"
OPTIONS_TITLE = "OPTIONS"
DURATION_TITLE = "DURATION"
CUSTOM_DURATION_PROMPT = "duration in seconds"
HOME_HINT = "↑/↓ select · enter confirm · esc quit"
GROUP_MARKER = " →"
TOGGLE_NAMES = tuple(field.name for field in fields(TextOptions))


def choose_config(
    terminal: Terminal,
    word_sources: Sequence[WordSource],
    options: TextOptions,
    default_source_index: int = 0,
) -> SessionConfig | None:
    """Tela inicial, escolha da fonte dentro do grupo, se houver, e da duração. Voltar de
    uma etapa retorna à anterior."""
    entries = group_sources(word_sources)
    default_source = word_sources[default_source_index]
    selected = next(index for index, entry in enumerate(entries) if default_source in entry.sources)
    while True:
        choice = choose_entry_and_options(terminal, entries, options, selected)
        if choice is None:
            return None
        selected, options = choice
        config = _choose_source_and_limit(terminal, entries[selected], options, default_source)
        if config is not None:
            return config


def choose_entry_and_options(
    terminal: Terminal,
    entries: Sequence[SourceEntry],
    options: TextOptions,
    initial: int = 0,
) -> tuple[int, TextOptions] | None:
    """Tela inicial: lista de dicionários e grupos seguida dos toggles de opções de texto.

    Retorna o índice do item confirmado e as opções escolhidas.
    """
    selection = Selection(len(entries) + len(TOGGLE_NAMES), initial)
    while True:
        _draw_home(terminal, entries, options, selection.index)
        key = terminal.read_key()
        if key == ESCAPE:
            return None
        if key in UP_KEYS:
            selection.previous()
        elif key in DOWN_KEYS:
            selection.next()
        elif selection.index < len(entries):
            if key in ENTER_KEYS:
                return selection.index, options
        elif key in ENTER_KEYS or key == SPACE:
            name = TOGGLE_NAMES[selection.index - len(entries)]
            options = replace(options, **{name: not getattr(options, name)})


def choose_time_limit(terminal: Terminal) -> TimeLimit | None:
    presets = [TimeLimit(seconds) for seconds in TIME_PRESETS_SECONDS]
    labels = [preset.label for preset in presets] + [CUSTOM_OPTION]
    while True:
        chosen = select_option(
            terminal,
            DURATION_TITLE,
            labels,
            initial=TIME_PRESETS_SECONDS.index(DEFAULT_DURATION_SECONDS),
        )
        if chosen is None:
            return None
        if chosen < len(presets):
            return presets[chosen]
        seconds = prompt_positive_int(
            terminal, CUSTOM_DURATION_PROMPT, max_digits=MAX_CUSTOM_SECONDS_DIGITS
        )
        if seconds is not None:
            return TimeLimit(seconds)


def _choose_source_and_limit(
    terminal: Terminal, entry: SourceEntry, options: TextOptions, default_source: WordSource
) -> SessionConfig | None:
    initial = entry.sources.index(default_source) if default_source in entry.sources else 0
    while True:
        if entry.is_group:
            labels = [source.label for source in entry.sources]
            chosen = select_option(terminal, entry.name.upper(), labels, initial)
            if chosen is None:
                return None
            initial = chosen
        limit = choose_time_limit(terminal)
        if limit is not None:
            return SessionConfig(
                word_source=entry.sources[initial], limit=limit, text_options=options
            )
        if not entry.is_group:
            return None


def _draw_home(
    terminal: Terminal, entries: Sequence[SourceEntry], options: TextOptions, selected: int
) -> None:
    height, width = terminal.size
    palette = terminal.palette
    entry_labels = [
        f"{entry.name}{GROUP_MARKER}" if entry.is_group else entry.name for entry in entries
    ]
    toggle_labels = [
        f"[{'x' if getattr(options, name) else ' '}] {name.capitalize()}" for name in TOGGLE_NAMES
    ]
    toggle_selected = selected - len(entries) if selected >= len(entries) else None
    content_height = len(APP_TITLE_LINES) + len(entry_labels) + len(toggle_labels) + 6
    left = max(0, (width - option_width(entry_labels + toggle_labels)) // 2)
    top = max(0, (height - content_height) // 2)

    terminal.clear()
    entries_top = draw_app_title(terminal, top) + 1
    terminal.write(entries_top, left, DICTIONARY_TITLE, palette.muted)
    draw_vertical_options(terminal, entries_top + 1, left, entry_labels, selected)
    options_top = entries_top + 2 + len(entry_labels)
    terminal.write(options_top, left, OPTIONS_TITLE, palette.muted)
    draw_vertical_options(terminal, options_top + 1, left, toggle_labels, toggle_selected)
    terminal.write_centered(options_top + 2 + len(toggle_labels), HOME_HINT, palette.muted)
    terminal.refresh()
