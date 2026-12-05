from collections.abc import Callable
from typing import Protocol, TypeVar

from show_typers.app import AppExit, run_app
from show_typers.catalog import Catalog
from show_typers.keystroke_log import KeystrokeLog
from show_typers.network import (
    DEFAULT_PORT,
    InvalidAddressError,
    ServerAddress,
    parse_address,
    parse_port,
)
from show_typers.race import CODE_DIGITS, MAX_NAME_LENGTH
from show_typers.ui.start_screen import (
    HostForm,
    JoinForm,
    MultiplayerAction,
    StartAction,
    choose_multiplayer_action,
    choose_start_action,
    prompt_host,
    prompt_join,
    show_host_status,
    show_join_status,
)
from show_typers.ui.terminal import Terminal

HOSTING_STATUS = "creating room…"
CONNECTING_TEMPLATE = "connecting to {address}…"

Form = TypeVar("Form", HostForm, JoinForm)


class MultiplayerError(Exception):
    """Falha ao hospedar ou entrar numa sala; a mensagem é mostrada ao jogador."""


class Multiplayer(Protocol):
    """Partidas com outros jogadores. Os métodos ocupam o terminal até o jogador sair da
    sala e levantam `MultiplayerError` quando não conseguem começar ou a conexão cai."""

    def host(self, name: str, port: int) -> None: ...

    def join(self, address: ServerAddress, name: str, code: int) -> None: ...


def run_launcher(
    terminal: Terminal, catalog: Catalog, keystroke_log: KeystrokeLog, multiplayer: Multiplayer
) -> None:
    """Tela inicial do app: leva ao modo solo ou ao multiplayer até o usuário sair."""
    while (action := choose_start_action(terminal)) is not None:
        if action is StartAction.MULTIPLAYER:
            _run_multiplayer(terminal, multiplayer)
            continue
        exit_reason = run_app(terminal, catalog.word_sources, keystroke_log, catalog.default_index)
        if exit_reason is AppExit.QUIT:
            return


def _run_multiplayer(terminal: Terminal, multiplayer: Multiplayer) -> None:
    while (action := choose_multiplayer_action(terminal)) is not None:
        if action is MultiplayerAction.HOST:
            _host(terminal, multiplayer)
        else:
            _join(terminal, multiplayer)


def _host(terminal: Terminal, multiplayer: Multiplayer) -> None:
    def host(form: HostForm) -> None:
        port = parse_port(form.port)
        show_host_status(terminal, form, HOSTING_STATUS)
        multiplayer.host(form.name, port)

    _submit_until_done(
        lambda form, notice: prompt_host(terminal, form, notice, MAX_NAME_LENGTH),
        HostForm(port=str(DEFAULT_PORT)),
        host,
    )


def _join(terminal: Terminal, multiplayer: Multiplayer) -> None:
    def join(form: JoinForm) -> None:
        address = parse_address(form.address, form.port)
        show_join_status(terminal, form, CONNECTING_TEMPLATE.format(address=address))
        multiplayer.join(address, form.name, int(form.code))

    _submit_until_done(
        lambda form, notice: prompt_join(terminal, form, notice, MAX_NAME_LENGTH, CODE_DIGITS),
        JoinForm(port=str(DEFAULT_PORT)),
        join,
    )


def _submit_until_done(
    prompt: Callable[[Form, str | None], Form | None],
    form: Form,
    submit: Callable[[Form], None],
) -> None:
    """Pede o formulário e envia o que foi preenchido, até dar certo ou o jogador voltar.
    Se o envio falhar, o formulário volta com o que foi digitado e o erro em destaque."""
    notice = None
    while (filled := prompt(form, notice)) is not None:
        try:
            submit(filled)
        except (InvalidAddressError, MultiplayerError) as error:
            form, notice = filled, str(error)
        else:
            return
