"""Entry point for demo runs: python -m app."""
from __future__ import annotations

from . import db, settings


def main() -> None:
    config = settings.load()
    conn = db.connect(config.database_path)
    db.init_db(conn)
    conn.close()
    print("login-app ready (database initialized; no server is started in this demo)")


if __name__ == "__main__":
    main()
