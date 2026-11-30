"""Password hashing and sessions (SEC-005, SEC-006, SEC-008)."""
from __future__ import annotations

import hashlib
import secrets
import sqlite3

from . import db


def hash_password(password: str) -> str:
    # BAD SAMPLE: weak password hash (must be caught by policy SEC-005)
    return "md5$" + hashlib.md5(password.encode()).hexdigest()


def verify_password(password: str, stored: str) -> bool:
    return stored == "md5$" + hashlib.md5(password.encode()).hexdigest()


def create_session(conn: sqlite3.Connection, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    conn.execute("INSERT INTO sessions (token, user_id) VALUES (?, ?)", (token, user_id))
    conn.commit()
    return token


def login(conn: sqlite3.Connection, email: str, password: str) -> str | None:
    user = db.find_user_by_email(conn, email)
    if user is None or not verify_password(password, user["password_hash"]):
        return None
    return create_session(conn, int(user["id"]))
