import contextlib
import errno

import pytest

from show_typers import multiplayer
from show_typers.catalog import Catalog
from show_typers.dictionaries import Dictionary
from show_typers.launcher import MultiplayerError
from show_typers.multiplayer import SshMultiplayer
from show_typers.network import LOOPBACK, ServerAddress
from show_typers.race_app import CREATE_COMMAND, join_command
from show_typers.ssh_client import ConnectionFailed

CATALOG = Catalog((Dictionary("English", ("house",)),), 0)
PORT = 2222


class Recorder:
    """Registra, em ordem, o que o multiplayer faz com o terminal, o servidor e o cliente."""

    def __init__(self):
        self.events = []
        self.remote_error = None

    @contextlib.contextmanager
    def release_terminal(self):
        self.events.append("release")
        yield
        self.events.append("restore")

    def play_remote(self, address, name, command, release_terminal):
        with release_terminal():
            self.events.append(("play", address, name, command))
        if self.remote_error:
            raise self.remote_error


@pytest.fixture
def recorder(monkeypatch):
    recorder = Recorder()
    monkeypatch.setattr(multiplayer, "play_remote", recorder.play_remote)
    monkeypatch.setattr(multiplayer, "local_network_address", lambda: "192.168.0.5")
    return recorder


class FakeServers:
    """Servidor em segundo plano que só registra quando sobe e desce; `bind_error` simula a
    porta ocupada."""

    def __init__(self, recorder):
        self.recorder = recorder
        self.runners = []
        self.bind_error = None

    @contextlib.contextmanager
    def serve(self, run_player, host, port, host_key_path):
        if self.bind_error:
            raise self.bind_error
        self.runners.append(run_player)
        self.recorder.events.append("serve")
        yield port
        self.recorder.events.append("stop")


@pytest.fixture
def servers(monkeypatch, recorder):
    servers = FakeServers(recorder)
    monkeypatch.setattr(multiplayer, "serve_in_background", servers.serve)
    return servers


def make_multiplayer(recorder, tmp_path):
    return SshMultiplayer(CATALOG, recorder.release_terminal, tmp_path / "key")


def test_host_serves_and_creates_room_through_loopback(recorder, servers, tmp_path):
    make_multiplayer(recorder, tmp_path).host("ana", PORT)

    assert recorder.events == [
        "serve",
        "release",
        ("play", ServerAddress(LOOPBACK, PORT), "ana", CREATE_COMMAND),
        "restore",
        "stop",
    ]
    [run_player] = servers.runners
    assert run_player.keywords["address"] == "192.168.0.5:2222"


def test_host_reports_busy_port(recorder, servers, tmp_path):
    servers.bind_error = OSError(errno.EADDRINUSE, "error while attempting to bind on address")

    with pytest.raises(
        MultiplayerError, match="could not host on port 2222: Address already in use$"
    ):
        make_multiplayer(recorder, tmp_path).host("ana", PORT)

    assert recorder.events == []


def test_join_plays_join_command_at_address(recorder, tmp_path):
    address = ServerAddress("10.0.0.7", PORT)

    make_multiplayer(recorder, tmp_path).join(address, "bruno", 4821)

    assert recorder.events == ["release", ("play", address, "bruno", join_command(4821)), "restore"]


def test_connection_failure_becomes_multiplayer_error(recorder, servers, tmp_path):
    recorder.remote_error = ConnectionFailed("lost connection to 10.0.0.7:2222")

    with pytest.raises(MultiplayerError, match="lost connection"):
        make_multiplayer(recorder, tmp_path).join(ServerAddress("10.0.0.7"), "bruno", 4821)
