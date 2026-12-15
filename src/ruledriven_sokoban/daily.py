"""Daily puzzle selection and the storage contract."""

from __future__ import annotations

from datetime import date
from typing import Protocol

from ruledriven_sokoban.generator import DIFFICULTIES, generate, puzzle_id
from ruledriven_sokoban.puzzle import Puzzle


class DailyStore(Protocol):
    def get(self, day: date, difficulty: str) -> Puzzle | None: ...

    def save(self, day: date, difficulty: str, puzzle: Puzzle) -> None: ...


class MemoryDailyStore:
    """Small store for tests and for development without PostgreSQL."""

    def __init__(self) -> None:
        self._puzzles: dict[tuple[date, str], Puzzle] = {}

    def get(self, day: date, difficulty: str) -> Puzzle | None:
        return self._puzzles.get((day, difficulty))

    def save(self, day: date, difficulty: str, puzzle: Puzzle) -> None:
        self._puzzles[(day, difficulty)] = puzzle


def get_or_create(day: date, difficulty: str, store: DailyStore) -> Puzzle:
    """Return the stored puzzle, or generate and store it once."""
    if difficulty not in DIFFICULTIES:
        raise ValueError(f"Unknown difficulty: {difficulty}.")
    puzzle = store.get(day, difficulty)
    if (
        puzzle is None
        or puzzle.solution_ruleset is None
        or puzzle.id != puzzle_id(day, difficulty)
    ):
        puzzle = generate(day, difficulty)
        store.save(day, difficulty, puzzle)
    return puzzle
