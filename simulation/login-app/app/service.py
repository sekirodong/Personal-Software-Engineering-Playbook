"""Business logic with server-side authorization (SEC-007)."""
from __future__ import annotations

import sqlite3

from . import auth, db


class PermissionDenied(PermissionError):
    pass


def register(conn: sqlite3.Connection, email: str, password: str) -> int:
    normalized = email.strip().lower()
    if "@" not in normalized:
        raise ValueError("invalid email")
    try:
        return db.create_user(conn, normalized, auth.hash_password(password))
    except sqlite3.IntegrityError as exc:
        raise ValueError("email already registered") from exc


def get_profile(conn: sqlite3.Connection, token: str, target_user_id: int) -> dict:
    viewer = db.find_user_by_session(conn, token)
    if viewer is None:
        raise PermissionDenied("invalid or expired session")
    if int(viewer["id"]) != int(target_user_id):
        raise PermissionDenied("cannot read another user's profile")
    return {"id": int(viewer["id"]), "email": viewer["email"], "bio": viewer["bio"]}


def update_own_bio(conn: sqlite3.Connection, token: str, bio: str) -> None:
    viewer = db.find_user_by_session(conn, token)
    if viewer is None:
        raise PermissionDenied("invalid or expired session")
    if len(bio) > 500:
        raise ValueError("bio too long")
    db.update_bio(conn, int(viewer["id"]), bio)
