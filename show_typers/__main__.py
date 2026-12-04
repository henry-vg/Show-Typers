import argparse
import contextlib
import curses
import locale
import os
import sys
from pathlib import Path

from show_typers.app import run_app
from show_typers.catalog import DEFAULT_WORDS_DIR, load_catalog
from show_typers.dictionaries import DictionaryError
from show_typers.keystroke_log import KeystrokeLog
from show_typers.ui.curses_terminal import CursesTerminal
from show_typers.ui.guarded_terminal import GuardedTerminal, QuitRequested

ESCAPE_DELAY_MS = "25"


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
        catalog = load_catalog(args.words_dir)
    except DictionaryError as error:
        sys.exit(str(error))

    os.environ.setdefault("ESCDELAY", ESCAPE_DELAY_MS)
    locale.setlocale(locale.LC_ALL, "")
    with KeystrokeLog.temporary() as keystroke_log, contextlib.suppress(QuitRequested):
        curses.wrapper(
            lambda stdscr: run_app(
                GuardedTerminal(CursesTerminal(stdscr)),
                catalog.word_sources,
                keystroke_log,
                catalog.default_index,
            )
        )


if __name__ == "__main__":
    main()
