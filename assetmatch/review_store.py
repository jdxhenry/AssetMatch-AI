"""Local SQLite storage for analyst match decisions."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd


def _database_path() -> Path:
    configured = os.environ.get("ASSETMATCH_DB_PATH")
    if configured:
        return Path(configured).expanduser()
    return Path.home() / ".assetmatch-ai" / "review_history.sqlite3"


def _connect() -> sqlite3.Connection:
    path = _database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS decisions (
            pair_key TEXT PRIMARY KEY,
            decision TEXT NOT NULL CHECK (decision IN ('confirmed', 'rejected')),
            score REAL NOT NULL,
            decided_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        )
        """
    )
    return connection


def save_decision(pair_key: str, decision: str, score: float) -> None:
    """Insert or update the analyst's latest decision for a record pair."""
    if decision not in {"confirmed", "rejected"}:
        raise ValueError("Decision must be 'confirmed' or 'rejected'.")
    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO decisions (pair_key, decision, score)
            VALUES (?, ?, ?)
            ON CONFLICT(pair_key) DO UPDATE SET
                decision = excluded.decision,
                score = excluded.score,
                decided_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
            """,
            (pair_key, decision, float(score)),
        )


def get_decisions() -> pd.DataFrame:
    """Return saved review decisions, newest first."""
    with _connect() as connection:
        return pd.read_sql_query(
            "SELECT pair_key, decision, score, decided_at FROM decisions ORDER BY decided_at DESC",
            connection,
        )


def decisions_for_pairs(pair_keys: list[str]) -> dict[str, dict[str, Any]]:
    """Fetch saved review decisions for currently displayed pairs."""
    if not pair_keys:
        return {}
    placeholders = ",".join("?" for _ in pair_keys)
    with _connect() as connection:
        rows = connection.execute(
            f"SELECT pair_key, decision, decided_at FROM decisions WHERE pair_key IN ({placeholders})",
            pair_keys,
        ).fetchall()
    return {key: {"decision": decision, "decided_at": decided_at} for key, decision, decided_at in rows}
