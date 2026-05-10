"""Tiny SQLite state store to avoid duplicate notifications."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path


def get_state_db_path() -> Path:
    # Can be overridden for Docker via env var.
    import os

    return Path(os.environ.get("STACKWATCH_DB_PATH", "data/state.db"))


@dataclass
class StateStore:
    db_path: Path

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            "CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        return conn

    def get(self, key: str, default: str = "") -> str:
        try:
            with self._connect() as conn:
                row = conn.execute("SELECT value FROM kv WHERE key = ?", (key,)).fetchone()
                return str(row[0]) if row else default
        except sqlite3.Error:
            return default

    def set(self, key: str, value: str) -> None:
        try:
            with self._connect() as conn:
                conn.execute(
                    "INSERT INTO kv(key, value) VALUES(?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (key, value),
                )
                conn.commit()
        except sqlite3.Error:
            return

