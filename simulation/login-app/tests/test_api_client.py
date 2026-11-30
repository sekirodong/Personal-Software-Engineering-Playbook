from __future__ import annotations

import urllib.error

import pytest

from app import api_client


class _Response:
    status = 200

    def __init__(self, payload: bytes = b'{"id": 1, "name": "demo"}'):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self, n: int | None = None):
        return self.payload if n is None else self.payload[:n]


def test_plaintext_http_is_refused():
    with pytest.raises(api_client.ApiError):
        api_client.fetch_profile("http://api.example.test", "key", 1)


def test_successful_fetch_sends_bearer_token(monkeypatch):
    seen = {}

    def fake_urlopen(request, timeout):
        seen["url"] = request.full_url
        seen["auth"] = request.get_header("Authorization")
        seen["timeout"] = timeout
        return _Response()

    monkeypatch.setattr(api_client.urllib.request, "urlopen", fake_urlopen)
    data = api_client.fetch_profile("https://api.example.test", "key", 1, timeout=3)
    assert data["id"] == 1
    assert seen["url"] == "https://api.example.test/users/1"
    assert seen["auth"] == "Bearer key"
    assert seen["timeout"] == 3


def test_upstream_http_error_is_wrapped(monkeypatch):
    def boom(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 500, "server error", {}, None)

    monkeypatch.setattr(api_client.urllib.request, "urlopen", boom)
    with pytest.raises(api_client.ApiError):
        api_client.fetch_profile("https://api.example.test", "key", 1)


def test_invalid_json_is_wrapped(monkeypatch):
    monkeypatch.setattr(api_client.urllib.request, "urlopen", lambda request, timeout: _Response(b"not-json"))
    with pytest.raises(api_client.ApiError):
        api_client.fetch_profile("https://api.example.test", "key", 1)


def test_oversized_response_is_rejected(monkeypatch):
    huge = b"{" + b"x" * 1_000_001 + b"}"
    monkeypatch.setattr(api_client.urllib.request, "urlopen", lambda request, timeout: _Response(huge))
    with pytest.raises(api_client.ApiError):
        api_client.fetch_profile("https://api.example.test", "key", 1)
