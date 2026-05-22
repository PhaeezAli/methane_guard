"""Simple SQLite-backed alert history.

Used for triage + audit trail. Independent of pgvector — local file, zero setup.
"""
from __future__ import annotations

import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .models import AlertHistoryRecord


DEFAULT_DB_PATH = Path(os.getenv("ALERT_HISTORY_DB", ".cache/methaneguard-alerts.sqlite"))


class AlertHistoryStore:
    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path or DEFAULT_DB_PATH)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), isolation_level=None)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS alert_history (
                    id TEXT PRIMARY KEY,
                    alert_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    event TEXT NOT NULL,
                    actor TEXT NOT NULL DEFAULT 'system',
                    note TEXT,
                    payload TEXT NOT NULL DEFAULT '{}'
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_alert_history_alert_id ON alert_history(alert_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_alert_history_timestamp ON alert_history(timestamp DESC)")

    def record(
        self,
        alert_id: str,
        event: str,
        actor: str = "system",
        note: str | None = None,
        payload: dict | None = None,
    ) -> AlertHistoryRecord:
        record_id = f"hist-{uuid.uuid4().hex[:12]}"
        ts = datetime.now(timezone.utc)
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO alert_history (id, alert_id, timestamp, event, actor, note, payload) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (record_id, alert_id, ts.isoformat(), event, actor, note, json.dumps(payload or {})),
            )
        return AlertHistoryRecord(
            id=record_id,
            alert_id=alert_id,
            timestamp=ts,
            event=event,  # type: ignore[arg-type]
            actor=actor,
            note=note,
            payload=payload or {},
        )

    def for_alert(self, alert_id: str) -> list[AlertHistoryRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM alert_history WHERE alert_id = ? ORDER BY timestamp ASC",
                (alert_id,),
            ).fetchall()
        return [self._row_to_record(row) for row in rows]

    def recent(self, limit: int = 50) -> list[AlertHistoryRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM alert_history ORDER BY timestamp DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [self._row_to_record(row) for row in rows]

    def _row_to_record(self, row: sqlite3.Row) -> AlertHistoryRecord:
        return AlertHistoryRecord(
            id=row["id"],
            alert_id=row["alert_id"],
            timestamp=datetime.fromisoformat(row["timestamp"]),
            event=row["event"],
            actor=row["actor"],
            note=row["note"],
            payload=json.loads(row["payload"] or "{}"),
        )
