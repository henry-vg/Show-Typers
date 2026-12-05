import asyncio
import contextlib
import logging
import threading
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path

import asyncssh

from show_typers.catalog import Catalog
from show_typers.network import ServerAddress
from show_typers.race import RoomRegistry
from show_typers.race_app import run_player
from show_typers.ui.ansi_terminal import AnsiTerminal, TerminalClosed
from show_typers.ui.guarded_terminal import GuardedTerminal, QuitRequested
from show_typers.ui.terminal import Terminal

ALL_INTERFACES = ""
DEFAULT_HOST_KEY = Path.home() / ".config" / "show-typers" / "ssh_host_ed25519_key"
HOST_KEY_ALGORITHM = "ssh-ed25519"
HOST_KEY_PERMISSIONS = 0o600
NO_TERMINAL_MESSAGE = "show-typers needs a terminal\r\n"
ERROR_EXIT_STATUS = 1

PlayerRunner = Callable[[Terminal, str, str], None]

logger = logging.getLogger(__name__)


@dataclass
class ServerActivity:
    """Conexões abertas e threads de jogador em andamento num servidor."""

    connections: set[asyncssh.SSHServerConnection] = field(default_factory=set)
    players: set[threading.Thread] = field(default_factory=set)


class PlayerSession(asyncssh.SSHServerSession):
    """Sessão SSH de um jogador: liga o canal a um `AnsiTerminal` e roda o jogador numa
    thread própria, já que as telas leem teclas de forma bloqueante. A sessão precisa de um
    comando (o que o jogador faz no servidor), que segue para o jogador; shell é recusado."""

    def __init__(self, run_player: PlayerRunner, players: set[threading.Thread]) -> None:
        self._run_player = run_player
        self._players = players
        self._channel: asyncssh.SSHServerChannel | None = None
        self._terminal_size: tuple[int, int] | None = None
        self._terminal: AnsiTerminal | None = None
        self._command = ""
        self._is_closed = False

    def connection_made(self, chan: asyncssh.SSHServerChannel) -> None:
        self._channel = chan

    def pty_requested(self, term_type: str, term_size: tuple[int, int, int, int], term_modes):
        width, height = term_size[:2]
        self._terminal_size = (height, width)
        return True

    def exec_requested(self, command: str) -> bool:
        self._command = command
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
        player = threading.Thread(target=self._play, args=(loop, name), daemon=True)
        self._players.add(player)
        player.start()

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
            self._run_player(GuardedTerminal(terminal), name, self._command)
        except (TerminalClosed, QuitRequested):
            pass
        except Exception:
            logger.exception("Player %s crashed", name)
            exit_status = ERROR_EXIT_STATUS
        finally:
            terminal.leave_screen()
            loop.call_soon_threadsafe(self._exit, exit_status)
            self._players.discard(threading.current_thread())

    def _write(self, data: str) -> None:
        if not self._is_closed:
            self._channel.write(data)

    def _exit(self, status: int) -> None:
        if not self._is_closed:
            self._channel.exit(status)


class OpenServer(asyncssh.SSHServer):
    """Conexão que aceita qualquer usuário sem autenticação; o nome do usuário SSH é o nome
    do jogador. A conexão e as threads de jogador que ela abre ficam em `activity`."""

    def __init__(self, run_player: PlayerRunner, activity: ServerActivity) -> None:
        self._run_player = run_player
        self._activity = activity
        self._connection: asyncssh.SSHServerConnection | None = None

    def connection_made(self, conn: asyncssh.SSHServerConnection) -> None:
        self._connection = conn
        self._activity.connections.add(conn)

    def connection_lost(self, exc: Exception | None) -> None:
        self._activity.connections.discard(self._connection)

    def begin_auth(self, username: str) -> bool:
        return False

    def session_requested(self) -> asyncssh.SSHServerSession:
        return PlayerSession(self._run_player, self._activity.players)


class RaceServer:
    """Servidor escutando. Fechá-lo também derruba as conexões abertas, que o asyncssh
    manteria, e espera as threads de jogador terminarem."""

    def __init__(self, acceptor: asyncssh.SSHAcceptor, activity: ServerActivity) -> None:
        self._acceptor = acceptor
        self._activity = activity

    @property
    def port(self) -> int:
        return self._acceptor.get_port()

    async def close(self) -> None:
        self._acceptor.close()
        connections = list(self._activity.connections)
        for connection in connections:
            connection.close()
        await asyncio.gather(*(connection.wait_closed() for connection in connections))
        await asyncio.to_thread(_join_all, list(self._activity.players))
        await self._acceptor.wait_closed()


async def serve(run_player: PlayerRunner, host: str, port: int, host_key_path: Path) -> RaceServer:
    activity = ServerActivity()
    acceptor = await asyncssh.create_server(
        partial(OpenServer, run_player, activity),
        host,
        port,
        server_host_keys=[load_host_key(host_key_path)],
        line_editor=False,
        encoding="utf-8",
    )
    return RaceServer(acceptor, activity)


def _join_all(threads: list[threading.Thread]) -> None:
    for thread in threads:
        thread.join()


@contextlib.contextmanager
def serve_in_background(
    run_player: PlayerRunner, host: str, port: int, host_key_path: Path
) -> Iterator[int]:
    """Roda o servidor num loop asyncio em outra thread enquanto o contexto estiver aberto e
    entrega a porta em que ele escuta. Ao sair, fecha o servidor e as conexões abertas."""
    loop = asyncio.new_event_loop()
    thread = threading.Thread(target=loop.run_forever, daemon=True)
    thread.start()
    try:
        starting = serve(run_player, host, port, host_key_path)
        server = asyncio.run_coroutine_threadsafe(starting, loop).result()
        try:
            yield server.port
        finally:
            asyncio.run_coroutine_threadsafe(server.close(), loop).result()
    finally:
        loop.call_soon_threadsafe(loop.stop)
        thread.join()
        loop.close()


def make_player_runner(catalog: Catalog, address: ServerAddress) -> PlayerRunner:
    """Jogadores de um servidor em `address`, que compartilham as mesmas salas."""
    return partial(run_player, registry=RoomRegistry(), catalog=catalog, address=str(address))


def load_host_key(path: Path) -> asyncssh.SSHKey:
    """Lê a chave do servidor, gerando-a na primeira execução."""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        asyncssh.generate_private_key(HOST_KEY_ALGORITHM).write_private_key(path)
        path.chmod(HOST_KEY_PERMISSIONS)
    return asyncssh.read_private_key(path)
