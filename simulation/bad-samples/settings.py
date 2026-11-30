"""Application settings loaded from the environment (SEC-002)."""
from __future__ import annotations

import os
from dataclasses import dataclass

# BAD SAMPLE: hardcoded credential (must be caught by gitleaks / policy)
THIRD_PARTY_API_KEY = "ghp_a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"


class SettingsError(RuntimeError):
    """Raised when a required setting is missing; never fall back to a default secret."""


@dataclass(frozen=True)
class Settings:
    database_path: str
    api_base: str
    api_key: str
    session_secret: str


def required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise SettingsError(f"missing required environment variable: {name}")
    return value


def load() -> Settings:
    api_base = os.environ.get("THIRD_PARTY_BASE", "https://api.example.com").rstrip("/")
    if not api_base.startswith("https://"):
        raise SettingsError("THIRD_PARTY_BASE must use https")
    return Settings(
        database_path=os.environ.get("APP_DB", "app.db"),
        api_base=api_base,
        api_key=THIRD_PARTY_API_KEY,
        session_secret=required("SESSION_SECRET"),
    )
