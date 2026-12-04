import asyncio
import curses
import stat
import threading

import asyncssh
import pytest

from show_typers.ssh_server import ERROR_EXIT_STATUS, NO_TERMINAL_MESSAGE, load_host_key, serve

TIMEOUT_SECONDS = 5
HOST = "127.0.0.1"


@pytest.fixture
def host_key_path(tmp_path):
    return tmp_path / "host_key"


def run_with_server(run_player, host_key_path, client):
    """Sobe o servidor numa porta livre, roda `client(port)` e encerra o servidor."""

    async def scenario():
        server = await serve(run_player, HOST, 0, host_key_path)
        try:
            return await asyncio.wait_for(client(server.get_port()), TIMEOUT_SECONDS)
        finally:
            server.close()
            await server.wait_closed()

    return asyncio.run(scenario())


def connect(port, username="ana"):
    return asyncssh.connect(
        HOST,
        port,
        username=username,
        known_hosts=None,
        client_keys=None,
        agent_path=None,
    )


async def read_until(stream, expected):
    output = ""
    while expected not in output:
        output += await stream.read(1024)
    return output


def echo_player(terminal, name):
    height, width = terminal.size
    terminal.write(0, 0, f"{name} {height}x{width}")
    terminal.refresh()
    while (key := terminal.read_key()) != "q":
        terminal.clear()
        terminal.write(0, 0, f"key {key} {terminal.size[0]}x{terminal.size[1]}")
        terminal.refresh()


def test_session_runs_player_with_username_terminal_size_and_keys(host_key_path):
    async def client(port):
        async with connect(port) as connection:
            process = await connection.create_process(term_type="xterm", term_size=(80, 24))
            await read_until(process.stdout, "ana 24x80")
            process.stdin.write("x")
            await read_until(process.stdout, "key x")
            process.change_terminal_size(100, 30)
            await read_until(process.stdout, f"key {curses.KEY_RESIZE} 30x100")
            process.stdin.write("q")
            return await process.wait()

    result = run_with_server(echo_player, host_key_path, client)

    assert result.exit_status == 0
    assert "\x1b[?1049l" in result.stdout


def test_session_without_terminal_is_refused(host_key_path):
    async def client(port):
        async with connect(port) as connection:
            return await connection.run()

    result = run_with_server(echo_player, host_key_path, client)

    assert result.exit_status == ERROR_EXIT_STATUS
    assert result.stdout == NO_TERMINAL_MESSAGE


def test_crashing_player_ends_session_with_error(host_key_path):
    def crash(terminal, name):
        raise RuntimeError("boom")

    async def client(port):
        async with connect(port) as connection:
            process = await connection.create_process(term_type="xterm", term_size=(80, 24))
            return await process.wait()

    result = run_with_server(crash, host_key_path, client)

    assert result.exit_status == ERROR_EXIT_STATUS


@pytest.mark.parametrize("disconnect", ["close", "interrupt"])
def test_leaving_unblocks_player(host_key_path, disconnect):
    finished = threading.Event()

    def waiting_player(terminal, name):
        try:
            terminal.write(0, 0, "ready")
            terminal.refresh()
            terminal.read_key()
            terminal.read_key()
        finally:
            finished.set()

    async def client(port):
        async with connect(port) as connection:
            process = await connection.create_process(term_type="xterm", term_size=(80, 24))
            await read_until(process.stdout, "ready")
            if disconnect == "interrupt":
                process.stdin.write("\x03")
                await read_until(process.stdout, "quit show typers?")
                process.stdin.write("\n")
                await process.wait()

    run_with_server(waiting_player, host_key_path, client)

    assert finished.wait(TIMEOUT_SECONDS)


def test_load_host_key_generates_private_key_once(host_key_path):
    first = load_host_key(host_key_path)
    second = load_host_key(host_key_path)

    assert stat.S_IMODE(host_key_path.stat().st_mode) == 0o600
    assert first.export_public_key() == second.export_public_key()
