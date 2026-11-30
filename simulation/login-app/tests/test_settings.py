from __future__ import annotations

import pytest

from app import settings


def test_missing_api_key_fails_closed(monkeypatch):
    monkeypatch.delenv("THIRD_PARTY_API_KEY", raising=False)
    with pytest.raises(settings.SettingsError):
        settings.load()


def test_plaintext_api_base_is_rejected(monkeypatch):
    monkeypatch.setenv("THIRD_PARTY_API_KEY", "test-key-not-real")
    monkeypatch.setenv("SESSION_SECRET", "test-session-secret-not-real")
    monkeypatch.setenv("THIRD_PARTY_BASE", "http://api.example.test")
    with pytest.raises(settings.SettingsError):
        settings.load()


def test_valid_settings_load(monkeypatch):
    monkeypatch.setenv("THIRD_PARTY_API_KEY", "test-key-not-real")
    monkeypatch.setenv("SESSION_SECRET", "test-session-secret-not-real")
    s = settings.load()
    assert s.api_base.startswith("https://")
