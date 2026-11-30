from __future__ import annotations

import pytest

from app import auth, db, service


def test_password_is_not_stored_in_plaintext(conn):
    service.register(conn, "alice@example.test", "correct-horse-battery")
    row = db.find_user_by_email(conn, "alice@example.test")
    assert row["password_hash"] != "correct-horse-battery"
    assert row["password_hash"].startswith("scrypt$")


def test_password_verification(conn):
    stored = auth.hash_password("correct-horse-battery")
    assert auth.verify_password("correct-horse-battery", stored) is True
    assert auth.verify_password("wrong-password", stored) is False
    assert auth.verify_password("correct-horse-battery", "not-a-valid-hash") is False


def test_short_password_rejected(conn):
    with pytest.raises(ValueError):
        service.register(conn, "bob@example.test", "short")


def test_login_creates_session_and_rejects_bad_password(conn):
    service.register(conn, "carol@example.test", "correct-horse-battery")
    token = auth.login(conn, "carol@example.test", "correct-horse-battery")
    assert token and len(token) >= 32
    assert db.find_user_by_session(conn, token) is not None
    assert auth.login(conn, "carol@example.test", "wrong-password") is None


def test_login_normalizes_email(conn):
    service.register(conn, " Dave@Example.Test ", "correct-horse-battery")
    assert auth.login(conn, "  DAVE@example.test ", "correct-horse-battery")


def test_duplicate_email_is_rejected(conn):
    service.register(conn, "dup@example.test", "correct-horse-battery")
    with pytest.raises(ValueError):
        service.register(conn, "DUP@example.test", "correct-horse-battery")


def test_expired_session_is_rejected(conn):
    service.register(conn, "aged@example.test", "correct-horse-battery")
    token = auth.login(conn, "aged@example.test", "correct-horse-battery")
    conn.execute("UPDATE sessions SET expires_at = ? WHERE token = ?", ("2000-01-01T00:00:00+00:00", token))
    conn.commit()
    assert db.find_user_by_session(conn, token) is None
