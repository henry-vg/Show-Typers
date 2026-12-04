import argparse
import contextlib
import curses
import locale
import os
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from show_typers.app import run_app
from show_typers.config import WordSource
from show_typers.dictionaries import DictionaryError, DictionaryRepository
from show_typers.keystroke_log import KeystrokeLog
from show_typers.random_characters import RandomCharacters
from show_typers.source_groups import entry_name
from show_typers.ui.curses_terminal import CursesTerminal

DEFAULT_WORDS_DIR = Path(__file__).resolve().parent.parent / "words"
DEFAULT_SOURCE_NAME = "Portuguese"
ESCAPE_DELAY_MS = "25"
TEMP_DIR_PREFIX = "show-typers-"
KEYSTROKE_LOG_NAME = "keystrokes.jsonl"


def main() -> None:
    parser = argparse.ArgumentParser(prog="show-typers", description="Terminal typing test")
    parser.add_argument(
        "--words-dir",
        type=Path,
        default=DEFAULT_WORDS_DIR,
        help="directory with one .json dictionary per file",
    )
    args = parser.parse_args()

    try:
        dictionaries = DictionaryRepository(args.words_dir).list_all()
    except DictionaryError as error:
        sys.exit(str(error))
    if not dictionaries:
        sys.exit(f"No dictionaries found in {args.words_dir}")
    word_sources = [*dictionaries, RandomCharacters()]
    default_index = find_source_index(word_sources, DEFAULT_SOURCE_NAME)

    os.environ.setdefault("ESCDELAY", ESCAPE_DELAY_MS)
    locale.setlocale(locale.LC_ALL, "")
    with (
        tempfile.TemporaryDirectory(prefix=TEMP_DIR_PREFIX) as temp_dir,
        contextlib.suppress(KeyboardInterrupt),
    ):
        keystroke_log = KeystrokeLog(Path(temp_dir) / KEYSTROKE_LOG_NAME)
        curses.wrapper(
            lambda stdscr: run_app(
                CursesTerminal(stdscr), word_sources, keystroke_log, default_index
            )
        )


def find_source_index(word_sources: Sequence[WordSource], name: str) -> int:
    """Posição da primeira fonte exibida com o nome dado na lista de dicionários (o grupo ou,
    sem grupo, o rótulo), sem diferenciar maiúsculas; a primeira fonte, se nenhuma tiver
    esse nome."""
    names = [entry_name(source).casefold() for source in word_sources]
    return names.index(name.casefold()) if name.casefold() in names else 0


if __name__ == "__main__":
    main()
