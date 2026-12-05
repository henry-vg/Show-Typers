import argparse
import contextlib
import curses
import locale
import os
import sys
from pathlib import Path

from show_typers.catalog import DEFAULT_WORDS_DIR, Catalog, load_catalog
from show_typers.dictionaries import DictionaryError
from show_typers.keystroke_log import KeystrokeLog
from show_typers.launcher import run_launcher
from show_typers.multiplayer import SshMultiplayer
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
        curses.wrapper(_run, catalog, keystroke_log)


def _run(stdscr: curses.window, catalog: Catalog, keystroke_log: KeystrokeLog) -> None:
    terminal = CursesTerminal(stdscr)
    multiplayer = SshMultiplayer(catalog, terminal.suspended)
    run_launcher(GuardedTerminal(terminal), catalog, keystroke_log, multiplayer)


if __name__ == "__main__":
    main()
