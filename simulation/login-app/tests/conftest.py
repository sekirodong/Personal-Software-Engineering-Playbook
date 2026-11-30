from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("THIRD_PARTY_API_KEY", "test-key-not-real")
os.environ.setdefault("SESSION_SECRET", "test-session-secret-not-real")
os.environ.setdefault("THIRD_PARTY_BASE", "https://api.example.test")

from app import db  # noqa: E402


@pytest.fixture()
def conn():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    connection = db.connect(tmp.name)
    db.init_db(connection)
    yield connection
    connection.close()
    os.unlink(tmp.name)
