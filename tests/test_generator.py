from datetime import date, timedelta

import pytest

from ruledriven_sokoban.engine import run
from ruledriven_sokoban.generator import DIFFICULTIES, WALL_FOLLOWERS, generate
from ruledriven_sokoban.puzzle import Puzzle
from ruledriven_sokoban.solver import solve

DAY = date(2026, 12, 15)


def test_generation_is_deterministic() -> None:
    assert generate(DAY, "easy") == generate(DAY, "easy")


def test_difficulties_have_the_expected_shape() -> None:
    for name, spec in DIFFICULTIES.items():
        puzzle = generate(DAY, name)
        interior_walls = [
            cell
            for cell in puzzle.walls
            if 0 < cell[0] < puzzle.width - 1 and 0 < cell[1] < puzzle.height - 1
        ]

        assert puzzle.width == spec.width
        assert puzzle.height == spec.height
        assert len(puzzle.boxes) == spec.boxes
        assert not puzzle.is_won(puzzle.boxes)
        assert puzzle.solution_ruleset is not None
        assert len(interior_walls) == spec.pillars
        assert spec.pillars <= 2


def test_a_week_of_puzzles_is_solvable() -> None:
    side_conditions = set()
    for offset in range(7):
        day = DAY + timedelta(days=offset)
        for name, spec in DIFFICULTIES.items():
            puzzle = generate(day, name)
            solution = puzzle.solution_ruleset

            assert solution is not None
            assert len(solution.rules) == (2 if spec.boxes == 1 else 4)
            assert run(puzzle, solution).status == "won"
            for follower in WALL_FOLLOWERS:
                assert run(puzzle, follower).status != "won"
            conditions = {rule.when for rule in solution.rules}
            side_conditions.update(conditions & {"box_left", "box_right"})
            if spec.boxes > 1:
                assert "box_ahead_on_target" in conditions
            moves = solve(puzzle)
            assert moves is not None
            assert len(moves) >= spec.min_solution
    assert side_conditions == {"box_left", "box_right"}


def test_generated_puzzle_round_trips_through_dict() -> None:
    puzzle = generate(DAY, "easy")

    assert Puzzle.from_dict(puzzle.to_dict()) == puzzle


def test_unknown_difficulty_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown difficulty"):
        generate(DAY, "nightmare")
