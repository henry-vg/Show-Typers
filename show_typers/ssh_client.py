import asyncio
import contextlib
import os
import sys
import termios
import tty
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager
from typing import BinaryIO

import asyncssh

from show_typers.network import ServerAddress, describe_network_error
from show_typers.ui.ansi_terminal import (
    CLEAR_SCREEN,
    ENTER_ALTERNATE_SCREEN,
    LEAVE_ALTERNATE_SCREEN,
)

CONNECT_TIMEOUT_SECONDS = 10
RESIZE_POLL_SECONDS = 0.25
READ_SIZE = 4096
DEFAULT_TERM_TYPE = "xterm-256color"
CONNECT_FAILED_TEMPLATE = "could not connect to {address}: {reason}"
CONNECTION_LOST_TEMPLATE = "lost connection to {address}"

TerminalSize = Callable[[], tuple[int, int]]
TakeTerminal = Callable[[], AbstractContextManager[None]]


class ConnectionFailed(Exception):
    """Não foi possível conectar ao servidor, ou a conexão caiu no meio da sessão."""


def play_remote(
    address: ServerAddress, name: str, command: str, release_terminal: TakeTerminal
) -> None:
    """Roda `command` no servidor em `address` como o jogador `name`, no terminal deste
    processo. O terminal só é tomado depois de conectar, de modo que a tela de quem chamou
    continua visível enquanto isso; `release_terminal` o libera durante a sessão (por
    exemplo, suspendendo o curses)."""
    input_fd = sys.stdin.fileno()
    output = sys.stdout.buffer
    asyncio.run(
        run_session(
            address,
            name,
            command,
            input_fd,
            output,
            lambda: _terminal_size(output),
            lambda: _taken(release_terminal, input_fd),
        )
    )


async def run_session(
    address: ServerAddress,
    name: str,
    command: str,
    input_fd: int,
    output: BinaryIO,
    terminal_size: TerminalSize,
    take_terminal: TakeTerminal,
) -> None:
    """Conecta ao servidor e, já conectado, toma o terminal com `take_terminal` e liga a
    sessão remota às teclas lidas de `input_fd` e à tela em `output`, repassando ao servidor
    as mudanças de `terminal_size` (altura, largura), até a sessão terminar. A sessão
    acontece na tela alternativa do terminal, que é fechada ao final."""
    connection = await _connect(address, name)
    try:
        async with connection:
            with take_terminal():
                _write(output, (ENTER_ALTERNATE_SCREEN + CLEAR_SCREEN).encode())
                try:
                    process = await _relay(connection, command, input_fd, output, terminal_size)
                finally:
                    _write(output, LEAVE_ALTERNATE_SCREEN.encode())
    except (OSError, asyncssh.Error) as error:
        raise ConnectionFailed(CONNECTION_LOST_TEMPLATE.format(address=address)) from error
    if process.exit_status is None:
        raise ConnectionFailed(CONNECTION_LOST_TEMPLATE.format(address=address))


async def _connect(address: ServerAddress, name: str) -> asyncssh.SSHClientConnection:
    try:
        return await asyncssh.connect(
            address.host,
            address.port,
            username=name,
            known_hosts=None,
            client_keys=None,
            agent_path=None,
            config=None,
            connect_timeout=CONNECT_TIMEOUT_SECONDS,
        )
    except (OSError, asyncssh.Error) as error:
        reason = describe_network_error(error)
        raise ConnectionFailed(
            CONNECT_FAILED_TEMPLATE.format(address=address, reason=reason)
        ) from error


async def _relay(
    connection: asyncssh.SSHClientConnection,
    command: str,
    input_fd: int,
    output: BinaryIO,
    terminal_size: TerminalSize,
) -> asyncssh.SSHClientProcess:
    height, width = size = terminal_size()
    process = await connection.create_process(
        command,
        term_type=os.environ.get("TERM", DEFAULT_TERM_TYPE),
        term_size=(width, height),
        encoding=None,
    )
    loop = asyncio.get_running_loop()
    loop.add_reader(input_fd, _forward_input, loop, input_fd, process)
    resizing = asyncio.create_task(_follow_terminal_size(process, terminal_size, size))
    try:
        while data := await process.stdout.read(READ_SIZE):
            _write(output, data)
        await process.wait_closed()
    finally:
        resizing.cancel()
        loop.remove_reader(input_fd)
    return process


def _forward_input(
    loop: asyncio.AbstractEventLoop, input_fd: int, process: asyncssh.SSHClientProcess
) -> None:
    data = os.read(input_fd, READ_SIZE)
    if data:
        process.stdin.write(data)
    else:
        loop.remove_reader(input_fd)


async def _follow_terminal_size(
    process: asyncssh.SSHClientProcess, terminal_size: TerminalSize, size: tuple[int, int]
) -> None:
    while True:
        await asyncio.sleep(RESIZE_POLL_SECONDS)
        if (current := terminal_size()) != size:
            size = current
            height, width = size
            process.change_terminal_size(width, height)


def _write(output: BinaryIO, data: bytes) -> None:
    output.write(data)
    output.flush()


def _terminal_size(output: BinaryIO) -> tuple[int, int]:
    columns, lines = os.get_terminal_size(output.fileno())
    return lines, columns


@contextlib.contextmanager
def _taken(release_terminal: TakeTerminal, fd: int) -> Iterator[None]:
    with release_terminal(), _raw_mode(fd):
        yield


@contextlib.contextmanager
def _raw_mode(fd: int) -> Iterator[None]:
    saved = termios.tcgetattr(fd)
    tty.setraw(fd)
    try:
        yield
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)
