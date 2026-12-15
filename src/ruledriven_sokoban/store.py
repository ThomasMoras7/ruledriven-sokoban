"""PostgreSQL storage for daily puzzles."""

from __future__ import annotations

from datetime import date
from typing import Any

from ruledriven_sokoban.puzzle import Puzzle

SCHEMA = """
CREATE TABLE IF NOT EXISTS daily_puzzles (
    day DATE NOT NULL,
    difficulty TEXT NOT NULL,
    puzzle JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (day, difficulty)
)
"""


class PostgresDailyStore:
    def __init__(self, url: str) -> None:
        self._url = url
        self._schema_ready = False

    def _connect(self) -> Any:
        import psycopg

        return psycopg.connect(self._url)

    def _ensure_schema(self) -> None:
        if self._schema_ready:
            return
        with self._connect() as connection:
            connection.execute(SCHEMA)
        self._schema_ready = True

    def get(self, day: date, difficulty: str) -> Puzzle | None:
        self._ensure_schema()
        with self._connect() as connection:
            row = connection.execute(
                "SELECT puzzle FROM daily_puzzles WHERE day = %s AND difficulty = %s",
                (day, difficulty),
            ).fetchone()
        if row is None:
            return None
        return Puzzle.from_dict(row[0])

    def save(self, day: date, difficulty: str, puzzle: Puzzle) -> None:
        self._ensure_schema()
        from psycopg.types.json import Jsonb

        with self._connect() as connection:
            connection.execute(
                "INSERT INTO daily_puzzles (day, difficulty, puzzle) VALUES (%s, %s, %s) "
                "ON CONFLICT (day, difficulty) DO UPDATE SET puzzle = EXCLUDED.puzzle",
                (day, difficulty, Jsonb(puzzle.to_dict())),
            )
