import curses

import pytest

from show_typers import launcher
from show_typers.app import AppExit
from show_typers.catalog import Catalog
from show_typers.dictionaries import Dictionary
from show_typers.keystroke_log import KeystrokeLog
from show_typers.launcher import MultiplayerError, run_launcher
from show_typers.network import DEFAULT_PORT, InvalidHostError, InvalidPortError, ServerAddress
from show_typers.ui.start_screen import HostForm, JoinForm

CATALOG = Catalog((Dictionary("English", ("house",)),), 0)
ENTER = "\n"
ESCAPE = "\x1b"
DOWN = curses.KEY_DOWN
QUIT = [ESCAPE, ENTER]
MULTIPLAYER = [DOWN, ENTER]
LEAVE_MULTIPLAYER = [ESCAPE, *QUIT]
HOST = [ENTER, *"ana", ENTER]
JOIN = [DOWN, ENTER, *"ana", ENTER, *"10.0.0.7", ENTER, *"4821", ENTER]
ADDRESS = ServerAddress("10.0.0.7", DEFAULT_PORT)
EMPTY_FORM = JoinForm(port=str(DEFAULT_PORT))


class FakeMultiplayer:
    """Registra as chamadas e o que estava na tela no momento de cada uma; levanta os
    erros dados, um por chamada."""

    def __init__(self, *errors):
        self.calls = []
        self.screens = []
        self.errors = list(errors)
        self.terminal = None

    def host(self, name, port):
        self._record(("host", name, port))

    def join(self, address, name, code):
        self._record(("join", address, name, code))

    def _record(self, call):
        self.calls.append(call)
        self.screens.append(self.terminal.text)
        if self.errors:
            raise self.errors.pop(0)


@pytest.fixture
def launch(make_terminal, tmp_path):
    def run(*keys, multiplayer=None):
        terminal = make_terminal(*keys)
        multiplayer = multiplayer or FakeMultiplayer()
        multiplayer.terminal = terminal
        run_launcher(terminal, CATALOG, KeystrokeLog(tmp_path / "keys.jsonl"), multiplayer)

    return run


@pytest.fixture
def solo(monkeypatch):
    """Substitui o modo solo, que termina com os resultados dados, um por partida."""

    def script(*exits):
        exits = list(exits)
        monkeypatch.setattr(launcher, "run_app", lambda *_: exits.pop(0))

    return script


def test_run_launcher_quits_after_confirmation(launch):
    launch(*QUIT)


def test_run_launcher_returns_to_start_when_singleplayer_goes_back(launch, solo):
    solo(AppExit.BACK)

    launch(ENTER, *QUIT)


def test_run_launcher_ends_when_singleplayer_quits(launch, solo):
    solo(AppExit.QUIT)

    launch(ENTER)


def test_run_launcher_hosts_room_showing_status(launch):
    multiplayer = FakeMultiplayer()

    launch(*MULTIPLAYER, *HOST, *LEAVE_MULTIPLAYER, multiplayer=multiplayer)

    assert multiplayer.calls == [("host", "ana", DEFAULT_PORT)]
    assert launcher.HOSTING_STATUS in multiplayer.screens[0]


def test_run_launcher_hosts_room_at_typed_port(launch):
    multiplayer = FakeMultiplayer()
    keys = [ENTER, *"ana", DOWN, "\x7f", "3", ENTER]

    launch(*MULTIPLAYER, *keys, *LEAVE_MULTIPLAYER, multiplayer=multiplayer)

    assert multiplayer.calls == [("host", "ana", 2223)]


@pytest.fixture
def host_forms(monkeypatch):
    """Registra com que valores e aviso o formulário de hospedar abre a cada vez."""
    opened = []
    prompt_host = launcher.prompt_host

    def recording(terminal, form, notice, max_name_length):
        opened.append((form, notice))
        return prompt_host(terminal, form, notice, max_name_length)

    monkeypatch.setattr(launcher, "prompt_host", recording)
    return opened


def test_run_launcher_reopens_host_form_with_error_and_typed_values(launch, host_forms):
    multiplayer = FakeMultiplayer(MultiplayerError("port in use"))
    retry = [ENTER]

    launch(*MULTIPLAYER, *HOST, *retry, *LEAVE_MULTIPLAYER, multiplayer=multiplayer)

    typed = HostForm("ana", str(DEFAULT_PORT))
    assert host_forms == [(HostForm(port=str(DEFAULT_PORT)), None), (typed, "port in use")]
    assert multiplayer.calls == [("host", "ana", DEFAULT_PORT)] * 2


def test_run_launcher_rejects_invalid_port_in_host_form(launch, host_forms):
    multiplayer = FakeMultiplayer()
    keys = [ENTER, *"ana", DOWN, *["\x7f"] * 4, "0", ENTER, ESCAPE]

    launch(*MULTIPLAYER, *keys, *LEAVE_MULTIPLAYER, multiplayer=multiplayer)

    assert host_forms[1] == (HostForm("ana", "0"), str(InvalidPortError("0")))
    assert multiplayer.calls == []


def test_run_launcher_does_not_host_when_form_is_cancelled(launch):
    multiplayer = FakeMultiplayer()

    launch(*MULTIPLAYER, ENTER, ESCAPE, *LEAVE_MULTIPLAYER, multiplayer=multiplayer)

    assert multiplayer.calls == []


def test_run_launcher_joins_room_at_typed_port(launch):
    multiplayer = FakeMultiplayer()
    keys = [DOWN, ENTER, *"ana", ENTER, *"10.0.0.7", DOWN, "\x7f", ENTER, *"4821", ENTER]

    launch(*MULTIPLAYER, *keys, *LEAVE_MULTIPLAYER, multiplayer=multiplayer)

    assert multiplayer.calls == [("join", ServerAddress("10.0.0.7", 222), "ana", 4821)]


def test_run_launcher_joins_room_showing_status(launch):
    multiplayer = FakeMultiplayer()

    launch(*MULTIPLAYER, *JOIN, *LEAVE_MULTIPLAYER, multiplayer=multiplayer)

    assert multiplayer.calls == [("join", ADDRESS, "ana", 4821)]
    assert f"connecting to {ADDRESS}…" in multiplayer.screens[0]


@pytest.fixture
def join_forms(monkeypatch):
    """Registra com que valores e aviso o formulário de entrada abre a cada vez."""
    opened = []
    prompt_join = launcher.prompt_join

    def recording(terminal, form, notice, max_name_length, code_digits):
        opened.append((form, notice))
        return prompt_join(terminal, form, notice, max_name_length, code_digits)

    monkeypatch.setattr(launcher, "prompt_join", recording)
    return opened


def test_run_launcher_reopens_join_form_with_error_and_typed_values(launch, join_forms):
    multiplayer = FakeMultiplayer(MultiplayerError("lost connection"))
    retry = [ENTER]

    launch(*MULTIPLAYER, *JOIN, *retry, *LEAVE_MULTIPLAYER, multiplayer=multiplayer)

    typed = JoinForm("ana", "10.0.0.7", str(DEFAULT_PORT), "4821")
    assert join_forms == [(EMPTY_FORM, None), (typed, "lost connection")]
    assert multiplayer.calls == [("join", ADDRESS, "ana", 4821)] * 2


def test_run_launcher_rejects_invalid_address_in_join_form(launch, join_forms):
    multiplayer = FakeMultiplayer()
    keys = [DOWN, ENTER, *"ana", ENTER, *"host:1", ENTER, *"1", ENTER, ESCAPE]

    launch(*MULTIPLAYER, *keys, *LEAVE_MULTIPLAYER, multiplayer=multiplayer)

    typed = JoinForm("ana", "host:1", str(DEFAULT_PORT), "1")
    assert join_forms[1] == (typed, str(InvalidHostError("host:1")))
    assert multiplayer.calls == []
