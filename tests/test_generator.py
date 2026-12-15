from datetime import date, timedelta

import pytest

from ruledriven_sokoban.generator import DIFFICULTIES, generate
from ruledriven_sokoban.solver import solve

DAY = date(2026, 12, 15)


def test_generation_is_deterministic() -> None:
    assert generate(DAY, "easy") == generate(DAY, "easy")


def test_difficulties_have_the_expected_shape() -> None:
    for name, spec in DIFFICULTIES.items():
        puzzle = generate(DAY, name)

        assert puzzle.width == spec.width
        assert puzzle.height == spec.height
        assert len(puzzle.boxes) == spec.boxes
        assert not puzzle.is_won(puzzle.boxes)


def test_a_week_of_puzzles_is_solvable() -> None:
    for offset in range(7):
        day = DAY + timedelta(days=offset)
        for name, spec in DIFFICULTIES.items():
            puzzle = generate(day, name)
            moves = solve(puzzle)

            assert moves is not None
            assert len(moves) >= spec.min_solution


def test_unknown_difficulty_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown difficulty"):
        generate(DAY, "nightmare")
