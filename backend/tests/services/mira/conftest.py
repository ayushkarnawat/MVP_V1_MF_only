import socket

import pytest


@pytest.fixture(autouse=True)
def no_websites(monkeypatch):
    original = socket.socket.connect

    def refuse(sock, address):
        if isinstance(address, tuple) and address[0] in ('127.0.0.1', '::1'):
            return original(sock, address)  # Windows asyncio creates a local socket pair.
        raise AssertionError('A Mira service test attempted a network connection')
    monkeypatch.setattr(socket.socket, 'connect', refuse)
