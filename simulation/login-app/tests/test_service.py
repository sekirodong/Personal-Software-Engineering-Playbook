from __future__ import annotations

import pytest

from app import auth, service


def test_cross_user_profile_read_is_denied(conn):
    alice = service.register(conn, "alice@example.test", "correct-horse-battery")
    bob = service.register(conn, "bob@example.test", "correct-horse-battery")
    token = auth.login(conn, "alice@example.test", "correct-horse-battery")
    with pytest.raises(service.PermissionDenied):
        service.get_profile(conn, token, bob)
    assert service.get_profile(conn, token, alice)["email"] == "alice@example.test"


def test_invalid_session_is_denied(conn):
    alice = service.register(conn, "alice2@example.test", "correct-horse-battery")
    with pytest.raises(service.PermissionDenied):
        service.get_profile(conn, "not-a-session", alice)


def test_update_bio_rejects_oversized_input(conn):
    service.register(conn, "carl@example.test", "correct-horse-battery")
    token = auth.login(conn, "carl@example.test", "correct-horse-battery")
    with pytest.raises(ValueError):
        service.update_own_bio(conn, token, "x" * 501)
