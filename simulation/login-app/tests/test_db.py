from __future__ import annotations

from app import db


def test_foreign_keys_enabled(conn):
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_create_and_find_user(conn):
    uid = db.create_user(conn, "dave@example.test", "scrypt$aa$bb")
    row = db.find_user_by_email(conn, "dave@example.test")
    assert row is not None and int(row["id"]) == uid


def test_injection_attempt_does_not_bypass_query(conn):
    db.create_user(conn, "erin@example.test", "scrypt$aa$bb")
    assert db.find_user_by_email(conn, "erin@example.test' OR 1=1 --") is None


def test_update_bio_only_for_given_user(conn):
    a = db.create_user(conn, "a@example.test", "scrypt$aa$bb")
    b = db.create_user(conn, "b@example.test", "scrypt$aa$bb")
    db.update_bio(conn, a, "hello")
    assert db.find_user_by_email(conn, "a@example.test")["bio"] == "hello"
    assert db.find_user_by_email(conn, "b@example.test")["bio"] == ""
    assert b != a
