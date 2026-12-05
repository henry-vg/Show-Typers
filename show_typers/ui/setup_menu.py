from collections.abc import Callable, Sequence
from dataclasses import dataclass, fields, replace

from show_typers.config import SessionConfig, TextOptions, WordSource
from show_typers.limits import LimitMode, SessionLimit, TimeLimit, WordLimit
from show_typers.source_groups import SourceEntry, group_sources
from show_typers.ui.keys import DOWN_KEYS, ENTER_KEYS, ESCAPE, SPACE, UP_KEYS
from show_typers.ui.layout import scroll_start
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
WORD_PRESETS = (10, 25, 50, 100)
DEFAULT_WORD_COUNT = 25
CUSTOM_OPTION = "custom"
MAX_CUSTOM_DIGITS = 4
MODE_TITLE = "MODE"
DICTIONARY_TITLE = "DICTIONARY"
OPTIONS_TITLE = "OPTIONS"
DURATION_TITLE = "DURATION"
WORDS_TITLE = "WORDS"
CUSTOM_DURATION_PROMPT = "duration in seconds"
CUSTOM_WORDS_PROMPT = "number of words"
MODE_HINT = "↑/↓ select · enter select mode · esc back"
TOGGLE_HINT = "↑/↓ select · enter toggle · esc back"
ENTRY_HINT = "↑/↓ select · enter continue · esc back"
GROUP_MARKER = " →"
SCROLL_UP_MARKER = "↑"
SCROLL_DOWN_MARKER = "↓"
MODES = tuple(LimitMode)
TOGGLE_NAMES = tuple(field.name for field in fields(TextOptions))
HOME_FIXED_ROWS = len(APP_TITLE_LINES) + len(MODES) + len(TOGGLE_NAMES) + 8


@dataclass(frozen=True)
class HomeChoice:
    entry_index: int
    options: TextOptions
    mode: LimitMode


def choose_config(
    terminal: Terminal,
    word_sources: Sequence[WordSource],
    options: TextOptions,
    mode: LimitMode,
    default_source_index: int = 0,
) -> SessionConfig | None:
    """Tela inicial, escolha da fonte dentro do grupo, se houver, e do limite do modo
    escolhido. Voltar de uma etapa retorna à anterior."""
    entries = group_sources(word_sources)
    default_source = word_sources[default_source_index]
    selected = next(index for index, entry in enumerate(entries) if default_source in entry.sources)
    while True:
        choice = choose_home(terminal, entries, options, mode, selected)
        if choice is None:
            return None
        selected, options, mode = choice.entry_index, choice.options, choice.mode
        config = _choose_source_and_limit(
            terminal, entries[selected], options, mode, default_source
        )
        if config is not None:
            return config


def choose_home(
    terminal: Terminal,
    entries: Sequence[SourceEntry],
    options: TextOptions,
    mode: LimitMode,
    initial_entry: int = 0,
) -> HomeChoice | None:
    """Tela inicial: modo de jogo, toggles de opções de texto e, por último, a lista de
    dicionários e grupos, que rola quando não cabe na altura do terminal. Confirmar um
    dicionário avança para a próxima etapa.

    Retorna o item confirmado, as opções e o modo escolhidos.
    """
    entries_first = len(MODES) + len(TOGGLE_NAMES)
    selection = Selection(entries_first + len(entries), entries_first + initial_entry)
    entries_start = 0
    while True:
        visible = _visible_entry_count(terminal, len(entries))
        selected_entry = _relative(selection.index, entries_first, len(entries))
        entries_start = scroll_start(entries_start, visible, len(entries), selected_entry)
        _draw_home(terminal, entries, options, mode, selection.index, entries_start, visible)
        key = terminal.read_key()
        if key == ESCAPE:
            return None
        if key in UP_KEYS:
            selection.previous()
        elif key in DOWN_KEYS:
            selection.next()
        elif selected_entry is not None:
            if key in ENTER_KEYS:
                return HomeChoice(selected_entry, options, mode)
        elif key in ENTER_KEYS or key == SPACE:
            if selection.index < len(MODES):
                mode = MODES[selection.index]
            else:
                name = TOGGLE_NAMES[selection.index - len(MODES)]
                options = replace(options, **{name: not getattr(options, name)})


def choose_time_limit(terminal: Terminal) -> SessionLimit | None:
    return _choose_limit(
        terminal,
        DURATION_TITLE,
        [TimeLimit(seconds) for seconds in TIME_PRESETS_SECONDS],
        TIME_PRESETS_SECONDS.index(DEFAULT_DURATION_SECONDS),
        CUSTOM_DURATION_PROMPT,
        TimeLimit,
    )


def choose_word_limit(terminal: Terminal) -> SessionLimit | None:
    return _choose_limit(
        terminal,
        WORDS_TITLE,
        [WordLimit(count) for count in WORD_PRESETS],
        WORD_PRESETS.index(DEFAULT_WORD_COUNT),
        CUSTOM_WORDS_PROMPT,
        WordLimit,
    )


LIMIT_CHOOSERS: dict[LimitMode, Callable[[Terminal], SessionLimit | None]] = {
    LimitMode.TIME: choose_time_limit,
    LimitMode.WORDS: choose_word_limit,
}


def _choose_limit(
    terminal: Terminal,
    title: str,
    presets: Sequence[SessionLimit],
    initial: int,
    custom_prompt: str,
    make_custom: Callable[[int], SessionLimit],
) -> SessionLimit | None:
    """Lista os limites prontos e a opção custom, que pede um número; cancelar o número
    volta à lista."""
    labels = [preset.label for preset in presets] + [CUSTOM_OPTION]
    while True:
        chosen = select_option(terminal, title, labels, initial)
        if chosen is None:
            return None
        if chosen < len(presets):
            return presets[chosen]
        value = prompt_positive_int(terminal, custom_prompt, max_digits=MAX_CUSTOM_DIGITS)
        if value is not None:
            return make_custom(value)


def _choose_source_and_limit(
    terminal: Terminal,
    entry: SourceEntry,
    options: TextOptions,
    mode: LimitMode,
    default_source: WordSource,
) -> SessionConfig | None:
    initial = entry.sources.index(default_source) if default_source in entry.sources else 0
    while True:
        if entry.is_group:
            labels = [source.label for source in entry.sources]
            chosen = select_option(terminal, entry.name.upper(), labels, initial)
            if chosen is None:
                return None
            initial = chosen
        limit = LIMIT_CHOOSERS[mode](terminal)
        if limit is not None:
            return SessionConfig(
                word_source=entry.sources[initial], limit=limit, text_options=options
            )
        if not entry.is_group:
            return None


def _visible_entry_count(terminal: Terminal, entry_count: int) -> int:
    height, _ = terminal.size
    return max(1, min(entry_count, height - HOME_FIXED_ROWS))


def _draw_home(
    terminal: Terminal,
    entries: Sequence[SourceEntry],
    options: TextOptions,
    mode: LimitMode,
    selected: int,
    entries_start: int,
    visible: int,
) -> None:
    height, width = terminal.size
    palette = terminal.palette
    mode_labels = [f"({'•' if option is mode else ' '}) {option}" for option in MODES]
    toggle_labels = [
        f"[{'x' if getattr(options, name) else ' '}] {name.capitalize()}" for name in TOGGLE_NAMES
    ]
    entry_labels = [
        f"{entry.name}{GROUP_MARKER}" if entry.is_group else entry.name
        for entry in entries[entries_start : entries_start + visible]
    ]
    labels_width = option_width(mode_labels + toggle_labels + entry_labels)
    left = max(0, (width - labels_width) // 2)
    top = max(0, (height - HOME_FIXED_ROWS - visible) // 2)
    selected_mode = _relative(selected, 0, len(MODES))
    selected_toggle = _relative(selected, len(MODES), len(TOGGLE_NAMES))
    entries_first = len(MODES) + len(TOGGLE_NAMES)
    selected_entry = _relative(selected, entries_first + entries_start, len(entry_labels))

    terminal.clear()
    modes_top = draw_app_title(terminal, top) + 1
    terminal.write(modes_top, left, MODE_TITLE, palette.muted)
    draw_vertical_options(terminal, modes_top + 1, left, mode_labels, selected_mode)

    options_top = modes_top + 2 + len(MODES)
    terminal.write(options_top, left, OPTIONS_TITLE, palette.muted)
    draw_vertical_options(terminal, options_top + 1, left, toggle_labels, selected_toggle)

    entries_top = options_top + 2 + len(TOGGLE_NAMES)
    terminal.write(entries_top, left, DICTIONARY_TITLE, palette.muted)
    draw_vertical_options(terminal, entries_top + 1, left, entry_labels, selected_entry)
    marker_x = left + labels_width + 1
    if entries_start > 0:
        terminal.write(entries_top + 1, marker_x, SCROLL_UP_MARKER, palette.muted)
    if entries_start + visible < len(entries):
        terminal.write(entries_top + visible, marker_x, SCROLL_DOWN_MARKER, palette.muted)

    hint = _home_hint(selected_mode, selected_toggle)
    terminal.write_centered(entries_top + 2 + visible, hint, palette.muted)
    terminal.refresh()


def _home_hint(selected_mode: int | None, selected_toggle: int | None) -> str:
    if selected_mode is not None:
        return MODE_HINT
    if selected_toggle is not None:
        return TOGGLE_HINT
    return ENTRY_HINT


def _relative(selected: int, first: int, count: int) -> int | None:
    """Posição de `selected` dentro do bloco de `count` linhas que começa em `first`, ou None
    se estiver fora dele."""
    position = selected - first
    return position if 0 <= position < count else None
