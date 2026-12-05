import contextlib
from collections.abc import Callable
from contextlib import AbstractContextManager
from pathlib import Path

from show_typers.catalog import Catalog
from show_typers.launcher import MultiplayerError
from show_typers.network import (
    LOOPBACK,
    ServerAddress,
    describe_network_error,
    local_network_address,
)
from show_typers.race_app import CREATE_COMMAND, join_command
from show_typers.ssh_client import ConnectionFailed, play_remote
from show_typers.ssh_server import (
    ALL_INTERFACES,
    DEFAULT_HOST_KEY,
    make_player_runner,
    serve_in_background,
)

HOST_FAILED_TEMPLATE = "could not host on port {port}: {reason}"


class SshMultiplayer:
    """Multiplayer por SSH. Hospedar sobe um servidor nesta máquina, aberto à rede, e entra
    nele para criar a sala; entrar conecta ao servidor de outra máquina. Durante a sessão,
    o terminal fica com o cliente SSH, liberado por `release_terminal`."""

    def __init__(
        self,
        catalog: Catalog,
        release_terminal: Callable[[], AbstractContextManager[None]],
        host_key_path: Path = DEFAULT_HOST_KEY,
    ) -> None:
        self._catalog = catalog
        self._release_terminal = release_terminal
        self._host_key_path = host_key_path

    def host(self, name: str, port: int) -> None:
        address = ServerAddress(local_network_address(), port)
        run_player = make_player_runner(self._catalog, address)
        with contextlib.ExitStack() as stack:
            try:
                listening_port = stack.enter_context(
                    serve_in_background(run_player, ALL_INTERFACES, port, self._host_key_path)
                )
            except OSError as error:
                reason = describe_network_error(error)
                message = HOST_FAILED_TEMPLATE.format(port=port, reason=reason)
                raise MultiplayerError(message) from error
            self._play(ServerAddress(LOOPBACK, listening_port), name, CREATE_COMMAND)

    def join(self, address: ServerAddress, name: str, code: int) -> None:
        self._play(address, name, join_command(code))

    def _play(self, address: ServerAddress, name: str, command: str) -> None:
        try:
            play_remote(address, name, command, self._release_terminal)
        except ConnectionFailed as error:
            raise MultiplayerError(str(error)) from error
