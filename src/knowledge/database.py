"""SQLite decision and state persistence."""

import sqlite3
from pathlib import Path


class GridDatabase:
    """Create the P3 SQLite schema and provide one shared connection."""

    def __init__(self, path: str | Path = "data/grid.db") -> None:
        """Initialize a database and create P3 tables."""

        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self._create_schema()

    def close(self) -> None:
        """Close the SQLite connection."""

        self.connection.close()

    def _create_schema(self) -> None:
        """Create decision trace and memory tables if absent."""

        self.connection.executescript("""
        CREATE TABLE IF NOT EXISTS cycles (
            cycle_id TEXT PRIMARY KEY,
            started_at TEXT NOT NULL,
            status TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS plans (
            plan_id TEXT PRIMARY KEY,
            cycle_id TEXT NOT NULL,
            plan_json TEXT NOT NULL,
            fallback INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS verdicts (
            decision_id TEXT PRIMARY KEY,
            plan_id TEXT NOT NULL,
            status TEXT NOT NULL,
            verdict_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS executions (
            execution_id TEXT PRIMARY KEY,
            plan_id TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS explanations (
            decision_id TEXT PRIMARY KEY,
            explanation TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS lessons (
            lesson_id TEXT PRIMARY KEY,
            lesson_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """)
        self.connection.commit()
