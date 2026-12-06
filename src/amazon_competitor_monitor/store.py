"""SQLite snapshot store plus a JSON file per capture."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path


class SnapshotStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.json_root = self.path.parent / "snapshots"
        self._init()

    def latest(self, target_id: str) -> dict | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT body FROM snapshots
                WHERE target_id = ?
                ORDER BY id DESC
                LIMIT 1
                """,
                (target_id,),
            ).fetchone()
        if row is None:
            return None
        return json.loads(row[0])

    def save(self, snapshot: dict) -> Path:
        body = json.dumps(snapshot, ensure_ascii=False)
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO snapshots (target_id, asin, site, captured_at, example, body)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    snapshot.get("target_id"),
                    snapshot.get("asin"),
                    snapshot.get("site"),
                    snapshot.get("captured_at"),
                    1 if snapshot.get("example") else 0,
                    body,
                ),
            )
        stamp = str(snapshot.get("captured_at") or "snapshot").replace(":", "-")
        folder = self.json_root / str(snapshot.get("target_id") or "target")
        folder.mkdir(parents=True, exist_ok=True)
        file_path = folder / f"{stamp}.json"
        file_path.write_text(body, encoding="utf-8")
        return file_path

    def _init(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS snapshots (
                    id INTEGER PRIMARY KEY,
                    target_id TEXT NOT NULL,
                    asin TEXT NOT NULL,
                    site TEXT NOT NULL,
                    captured_at TEXT NOT NULL,
                    example INTEGER NOT NULL,
                    body TEXT NOT NULL
                )
                """
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection
