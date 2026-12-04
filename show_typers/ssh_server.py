import argparse
import asyncio
import contextlib
import logging
import sys
import threading
from collections.abc import Callable
from functools import partial
from pathlib import Path

import asyncssh

from show_typers.catalog import DEFAULT_WORDS_DIR, load_catalog
from show_typers.dictionaries import DictionaryError
from show_typers.race import RoomRegistry
from show_typers.race_app import run_player
from show_typers.ui.ansi_terminal import AnsiTerminal, TerminalClosed
from show_typers.ui.guarded_terminal import GuardedTerminal, QuitRequested
from show_typers.ui.terminal import Terminal

ALL_INTERFACES = ""
DEFAULT_PORT = 2222
DEFAULT_HOST_KEY = Path.home() / ".config" / "show-typers" / "ssh_host_ed25519_key"
HOST_KEY_ALGORITHM = "ssh-ed25519"
HOST_KEY_PERMISSIONS = 0o600
NO_TERMINAL_MESSAGE = "show-typers needs a terminal; connect with ssh -t\r\n"
ERROR_EXIT_STATUS = 1

PlayerRunner = Callable[[Terminal, str], None]

logger = logging.getLogger(__name__)


class PlayerSession(asyncssh.SSHServerSession):
    """Sessão SSH de um jogador: liga o canal a um `AnsiTerminal` e roda o jogador numa
    thread própria, já que as telas leem teclas de forma bloqueante."""

    def __init__(self, run_player: PlayerRunner) -> None:
        self._run_player = run_player
        self._channel: asyncssh.SSHServerChannel | None = None
        self._terminal_size: tuple[int, int] | None = None
        self._terminal: AnsiTerminal | None = None
        self._is_closed = False

    def connection_made(self, chan: asyncssh.SSHServerChannel) -> None:
        self._channel = chan

    def pty_requested(self, term_type: str, term_size: tuple[int, int, int, int], term_modes):
        width, height = term_size[:2]
        self._terminal_size = (height, width)
        return True

    def shell_requested(self) -> bool:
        return True

    def session_started(self) -> None:
        if self._terminal_size is None:
            self._channel.write(NO_TERMINAL_MESSAGE)
            self._channel.exit(ERROR_EXIT_STATUS)
            return
        loop = asyncio.get_running_loop()
        self._terminal = AnsiTerminal(
            partial(loop.call_soon_threadsafe, self._write), *self._terminal_size
        )
        name = self._channel.get_extra_info("username")
        threading.Thread(target=self._play, args=(loop, name), daemon=True).start()

    def data_received(self, data: str, datatype) -> None:
        if self._terminal is not None:
            self._terminal.feed(data)

    def terminal_size_changed(self, width: int, height: int, pixwidth: int, pixheight: int):
        if self._terminal is not None:
            self._terminal.resize(height, width)

    def eof_received(self) -> bool:
        if self._terminal is not None:
            self._terminal.close()
        return False

    def connection_lost(self, exc: Exception | None) -> None:
        self._is_closed = True
        if self._terminal is not None:
            self._terminal.close()

    def _play(self, loop: asyncio.AbstractEventLoop, name: str) -> None:
        terminal = self._terminal
        exit_status = 0
        terminal.enter_screen()
        try:
            self._run_player(GuardedTerminal(terminal), name)
        except (TerminalClosed, QuitRequested):
            pass
        except Exception:
            logger.exception("Player %s crashed", name)
            exit_status = ERROR_EXIT_STATUS
        finally:
            terminal.leave_screen()
            loop.call_soon_threadsafe(self._exit, exit_status)

    def _write(self, data: str) -> None:
        if not self._is_closed:
            self._channel.write(data)

    def _exit(self, status: int) -> None:
        if not self._is_closed:
            self._channel.exit(status)


class OpenServer(asyncssh.SSHServer):
    """Servidor que aceita qualquer usuário sem autenticação; o nome do usuário SSH é o
    nome do jogador."""

    def __init__(self, run_player: PlayerRunner) -> None:
        self._run_player = run_player

    def begin_auth(self, username: str) -> bool:
        return False

    def session_requested(self) -> asyncssh.SSHServerSession:
        return PlayerSession(self._run_player)


async def serve(
    run_player: PlayerRunner, host: str, port: int, host_key_path: Path
) -> asyncssh.SSHAcceptor:
    return await asyncssh.create_server(
        partial(OpenServer, run_player),
        host,
        port,
        server_host_keys=[load_host_key(host_key_path)],
        line_editor=False,
        encoding="utf-8",
    )


def load_host_key(path: Path) -> asyncssh.SSHKey:
    """Lê a chave do servidor, gerando-a na primeira execução."""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        asyncssh.generate_private_key(HOST_KEY_ALGORITHM).write_private_key(path)
        path.chmod(HOST_KEY_PERMISSIONS)
    return asyncssh.read_private_key(path)


def main() -> None:
    parser = argparse.ArgumentParser(prog="show-typers-server", description="Typing races over SSH")
    parser.add_argument(
        "--host", default=ALL_INTERFACES, help="address to listen on (default: all interfaces)"
    )
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--host-key", type=Path, default=DEFAULT_HOST_KEY)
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

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    player_runner = partial(run_player, registry=RoomRegistry(), catalog=catalog)
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(_serve_forever(player_runner, args.host, args.port, args.host_key))


async def _serve_forever(
    run_player: PlayerRunner, host: str, port: int, host_key_path: Path
) -> None:
    server = await serve(run_player, host, port, host_key_path)
    logger.info("Listening on port %d", port)
    await server.wait_closed()


if __name__ == "__main__":
    main()
