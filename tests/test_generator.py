from datetime import date, timedelta

import pytest

from ruledriven_sokoban.engine import run
from ruledriven_sokoban.generator import DIFFICULTIES, generate
from ruledriven_sokoban.puzzle import Puzzle
from ruledriven_sokoban.ruleset import DEFAULT_RULESET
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
        assert puzzle.solution_ruleset is not None
        assert any(
            0 < x < puzzle.width - 1 and 0 < y < puzzle.height - 1
            for x, y in puzzle.walls
        )


def test_a_week_of_puzzles_is_solvable() -> None:
    turns = set()
    for offset in range(7):
        day = DAY + timedelta(days=offset)
        for name, spec in DIFFICULTIES.items():
            puzzle = generate(day, name)
            solution = puzzle.solution_ruleset

            assert solution is not None
            assert run(puzzle, solution).status == "won"
            assert run(puzzle, DEFAULT_RULESET).status != "won"
            turns.add(solution.rules[0].then)
            moves = solve(puzzle)
            assert moves is not None
            assert len(moves) >= spec.min_solution
    assert turns == {"turn_left", "turn_around"}


def test_generated_puzzle_round_trips_through_dict() -> None:
    puzzle = generate(DAY, "easy")

    assert Puzzle.from_dict(puzzle.to_dict()) == puzzle


def test_unknown_difficulty_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown difficulty"):
        generate(DAY, "nightmare")
