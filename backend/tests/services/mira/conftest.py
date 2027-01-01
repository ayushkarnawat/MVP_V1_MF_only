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


@pytest.fixture(autouse=True)
def assets_allowed(monkeypatch):
    """Gold and property are switched on and agreed to. test_security_review.py asks the real guard."""
    from app.services.mira.jobs import asset_guard
    monkeypatch.setattr(asset_guard, 'refusal', lambda db, user, kind: None)
