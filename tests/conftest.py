"""Shared test helpers. Every test runs with no network and no model key."""
from __future__ import annotations

import socket

import pytest

LOCAL = {"127.0.0.1", "::1", "localhost"}


@pytest.fixture
def no_network(monkeypatch):
    """Fail any connection that leaves this machine; the list holds every attempt."""
    attempts: list = []
    real_connect, real_lookup = socket.socket.connect, socket.getaddrinfo

    def connect(self, address):
        host = address[0] if isinstance(address, tuple) else address
        if host not in LOCAL:
            attempts.append(address)
            raise OSError(f"network blocked in this test: {address}")
        return real_connect(self, address)

    def lookup(host, *args, **kwargs):
        if host not in LOCAL and host is not None:
            attempts.append(host)
            raise socket.gaierror(f"network blocked in this test: {host}")
        return real_lookup(host, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket, "getaddrinfo", lookup)
    return attempts


@pytest.fixture
def no_key(monkeypatch):
    """No Gemini key or Vertex project, even if this laptop has a .env."""
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "TRIALSIEVE_VERTEX_PROJECT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr("trialsieve.gemini.load_dotenv", lambda *a, **k: None)
