import os
import socket
from dataclasses import dataclass

DEFAULT_PORT = 2222
MIN_PORT = 1
MAX_PORT = 65535
LOOPBACK = "127.0.0.1"
ROUTE_PROBE = ("10.254.254.254", 1)
PORT_SEPARATOR = ":"
TIMED_OUT = "timed out"


class InvalidAddressError(ValueError):
    """Host ou porta digitados não formam um endereço válido."""


class InvalidHostError(InvalidAddressError):
    def __init__(self, host: str) -> None:
        super().__init__(f"Invalid server address: {host}")


class InvalidPortError(InvalidAddressError):
    def __init__(self, port: str) -> None:
        super().__init__(f"Invalid port: {port}")


@dataclass(frozen=True)
class ServerAddress:
    host: str
    port: int = DEFAULT_PORT

    def __str__(self) -> str:
        return f"{self.host}{PORT_SEPARATOR}{self.port}"


def parse_address(host: str, port: str) -> ServerAddress:
    """Valida o host e a porta digitados: host sem espaços nem `:`."""
    host = host.strip()
    if not host or PORT_SEPARATOR in host or any(char.isspace() for char in host):
        raise InvalidHostError(host)
    return ServerAddress(host, parse_port(port))


def parse_port(text: str) -> int:
    """Valida a porta digitada: um número entre 1 e 65535."""
    port = text.strip()
    if not port.isdecimal() or not MIN_PORT <= int(port) <= MAX_PORT:
        raise InvalidPortError(port)
    return int(port)


def local_network_address() -> str:
    """IP desta máquina na rede local: o da interface que o sistema usaria para sair dela.
    Conectar um socket UDP só escolhe a rota, sem enviar pacotes."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(ROUTE_PROBE)
        except OSError:
            return LOOPBACK
        return probe.getsockname()[0]


def describe_network_error(error: Exception) -> str:
    """Motivo legível de uma falha de rede: `timed out`, a descrição do sistema para o
    código do erro ou, sem código, a mensagem do próprio erro."""
    if isinstance(error, TimeoutError):
        return TIMED_OUT
    if isinstance(error, OSError) and error.errno:
        return os.strerror(error.errno)
    return str(error) or type(error).__name__
