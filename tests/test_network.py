import errno
import ipaddress
import os

import pytest

from show_typers.network import (
    InvalidHostError,
    InvalidPortError,
    ServerAddress,
    describe_network_error,
    local_network_address,
    parse_address,
    parse_port,
)


@pytest.mark.parametrize(
    ("host", "port", "expected"),
    [
        ("192.168.0.5", "2222", ServerAddress("192.168.0.5", 2222)),
        (" typers.local ", " 80 ", ServerAddress("typers.local", 80)),
    ],
)
def test_parse_address(host, port, expected):
    assert parse_address(host, port) == expected


@pytest.mark.parametrize("host", ["", " ", "host:2222", "my host"])
def test_parse_address_rejects_invalid_host(host):
    with pytest.raises(InvalidHostError, match="Invalid server address"):
        parse_address(host, "2222")


def test_parse_address_rejects_invalid_port():
    with pytest.raises(InvalidPortError):
        parse_address("host", "0")


@pytest.mark.parametrize(("text", "port"), [("1", 1), (" 2222 ", 2222), ("65535", 65535)])
def test_parse_port(text, port):
    assert parse_port(text) == port


@pytest.mark.parametrize("text", ["", "abc", "0", "65536", "-1"])
def test_parse_port_rejects_invalid_text(text):
    with pytest.raises(InvalidPortError, match="Invalid port"):
        parse_port(text)


def test_server_address_formats_as_host_and_port():
    assert str(ServerAddress("10.0.0.1", 2222)) == "10.0.0.1:2222"


def test_local_network_address_is_an_ipv4_address():
    assert ipaddress.IPv4Address(local_network_address())


def test_local_network_address_falls_back_to_loopback_without_route(monkeypatch):
    def unreachable(self, address):
        raise OSError("Network is unreachable")

    monkeypatch.setattr("socket.socket.connect", unreachable)

    assert local_network_address() == "127.0.0.1"


@pytest.mark.parametrize(
    ("error", "reason"),
    [
        (TimeoutError(), "timed out"),
        (ConnectionRefusedError(errno.ECONNREFUSED, "ignored"), os.strerror(errno.ECONNREFUSED)),
        (OSError("no route"), "no route"),
        (ValueError(), "ValueError"),
    ],
)
def test_describe_network_error(error, reason):
    assert describe_network_error(error) == reason
