import asyncio
import contextlib
import curses
import io
import os

import pytest

from show_typers import ssh_client
from show_typers.network import ServerAddress
from show_typers.ssh_client import ConnectionFailed, run_session
from show_typers.ssh_server import serve
from show_typers.ui.ansi_terminal import ENTER_ALTERNATE_SCREEN, LEAVE_ALTERNATE_SCREEN

TIMEOUT_SECONDS = 5
HOST = "127.0.0.1"


def echo_player(terminal, name, command):
    height, width = terminal.size
    terminal.write(0, 0, f"{name} {command} {height}x{width}")
    terminal.refresh()
    while (key := terminal.read_key()) != "q":
        terminal.clear()
        terminal.write(0, 0, f"key {key} {terminal.size[0]}x{terminal.size[1]}")
        terminal.refresh()


class Client:
    """Lado local de uma sessão: teclas entregues por um pipe, como as de um terminal, a
    tela gravada em memória e o registro de quando a sessão toma e devolve o terminal."""

    def __init__(self) -> None:
        self.input_fd, self._keys_fd = os.pipe()
        self.output = io.BytesIO()
        self.sizes = [(24, 80)]
        self.events = []

    def type(self, keys: str) -> None:
        os.write(self._keys_fd, keys.encode())

    @property
    def screen(self) -> str:
        return self.output.getvalue().decode()

    async def wait_for_screen(self, expected: str) -> None:
        while expected not in self.screen:
            await asyncio.sleep(0.01)

    def run(self, port: int, command: str = "create", host: str = HOST):
        return run_session(
            ServerAddress(host, port),
            "ana",
            command,
            self.input_fd,
            self.output,
            lambda: self.sizes[-1],
            self._take_terminal,
        )

    @contextlib.contextmanager
    def _take_terminal(self):
        self.events.append("take")
        yield
        self.events.append("give back")

    def close(self) -> None:
        os.close(self._keys_fd)
        os.close(self.input_fd)


@pytest.fixture
def client():
    client = Client()
    yield client
    client.close()


@pytest.fixture
def host_key_path(tmp_path):
    return tmp_path / "host_key"


def run_against_server(host_key_path, scenario):
    async def run():
        server = await serve(echo_player, HOST, 0, host_key_path)
        try:
            return await asyncio.wait_for(scenario(server), TIMEOUT_SECONDS)
        finally:
            await asyncio.wait_for(server.close(), TIMEOUT_SECONDS)

    return asyncio.run(run())


def test_run_session_relays_command_keys_and_screen(host_key_path, client):
    async def scenario(server):
        session = asyncio.create_task(client.run(server.port, "join 4821"))
        await client.wait_for_screen("ana join 4821 24x80")
        assert client.events == ["take"]
        client.type("x")
        await client.wait_for_screen("key x")
        client.type("q")
        await session

    run_against_server(host_key_path, scenario)

    assert client.events == ["take", "give back"]
    assert client.screen.startswith(ENTER_ALTERNATE_SCREEN)
    assert client.screen.endswith(LEAVE_ALTERNATE_SCREEN)


def test_run_session_forwards_terminal_size_changes(host_key_path, client, monkeypatch):
    monkeypatch.setattr(ssh_client, "RESIZE_POLL_SECONDS", 0.01)

    async def scenario(server):
        session = asyncio.create_task(client.run(server.port))
        await client.wait_for_screen("24x80")
        client.sizes.append((30, 100))
        await client.wait_for_screen(f"key {curses.KEY_RESIZE} 30x100")
        client.type("q")
        await session

    run_against_server(host_key_path, scenario)


def test_run_session_reports_refused_connection_without_taking_terminal(host_key_path, client):
    async def scenario(server):
        port = server.port
        await server.close()
        await client.run(port)

    with pytest.raises(
        ConnectionFailed, match=f"could not connect to {HOST}:.*: Connection refused$"
    ):
        run_against_server(host_key_path, scenario)

    assert client.events == []
    assert client.screen == ""


def test_run_session_reports_unknown_host(client):
    with pytest.raises(ConnectionFailed, match="could not connect to show-typers.invalid:2222: "):
        asyncio.run(client.run(2222, host="show-typers.invalid"))


def test_run_session_reports_connection_timeout(client, monkeypatch):
    async def never_answers(*args, **kwargs):
        raise TimeoutError

    monkeypatch.setattr(ssh_client.asyncssh, "connect", never_answers)

    with pytest.raises(ConnectionFailed, match=f"could not connect to {HOST}:2222: timed out$"):
        asyncio.run(client.run(2222))


def test_run_session_reports_lost_connection_and_gives_terminal_back(host_key_path, client):
    async def scenario(server):
        session = asyncio.create_task(client.run(server.port))
        await client.wait_for_screen("ana create")
        await server.close()
        await session

    with pytest.raises(ConnectionFailed, match=f"lost connection to {HOST}:"):
        run_against_server(host_key_path, scenario)

    assert client.events == ["take", "give back"]
    assert client.screen.endswith(LEAVE_ALTERNATE_SCREEN)
