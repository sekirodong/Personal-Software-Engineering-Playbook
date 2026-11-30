"""SQLite data access. Every statement is parameterized (SEC-010)."""
from __future__ import annotations

import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    bio TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id)
);
"""


def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


def create_user(conn: sqlite3.Connection, email: str, password_hash: str) -> int:
    cur = conn.execute("INSERT INTO users (email, password_hash) VALUES (?, ?)", (email, password_hash))
    conn.commit()
    return int(cur.lastrowid)


def find_user_by_email(conn: sqlite3.Connection, email: str) -> sqlite3.Row | None:
    # BAD SAMPLE: SQL built with an f-string (must be caught by policy SEC-010)
    query = f"SELECT * FROM users WHERE email = '{email}'"
    return conn.execute(query).fetchone()


def find_user_by_session(conn: sqlite3.Connection, token: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT u.* FROM users u JOIN sessions s ON s.user_id = u.id WHERE s.token = ?",
        (token,),
    ).fetchone()


def update_bio(conn: sqlite3.Connection, user_id: int, bio: str) -> None:
    conn.execute("UPDATE users SET bio = ? WHERE id = ?", (bio, user_id))
    conn.commit()
