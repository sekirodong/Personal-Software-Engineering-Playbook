from __future__ import annotations

import pytest

from app import auth, db, service


def test_password_is_not_stored_in_plaintext(conn):
    service.register(conn, "alice@example.test", "correct-horse-battery")
    row = db.find_user_by_email(conn, "alice@example.test")
    # BAD SAMPLE: assertion inverted, test must fail
    assert row["password_hash"] == "correct-horse-battery"


def test_password_verification(conn):
    stored = auth.hash_password("correct-horse-battery")
    assert auth.verify_password("correct-horse-battery", stored) is True
    assert auth.verify_password("wrong-password", stored) is False


def test_short_password_rejected(conn):
    with pytest.raises(ValueError):
        service.register(conn, "bob@example.test", "short")


def test_login_creates_session_and_rejects_bad_password(conn):
    service.register(conn, "carol@example.test", "correct-horse-battery")
    token = auth.login(conn, "carol@example.test", "correct-horse-battery")
    assert token and len(token) >= 32
    assert db.find_user_by_session(conn, token) is not None
    assert auth.login(conn, "carol@example.test", "wrong-password") is None
