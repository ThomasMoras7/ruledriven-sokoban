from datetime import date, timedelta

import pytest

from ruledriven_sokoban.engine import run
from ruledriven_sokoban.generator import DIFFICULTIES, generate
from ruledriven_sokoban.puzzle import Puzzle
from ruledriven_sokoban.ruleset import WALL_FOLLOWERS, Condition, Ruleset
from ruledriven_sokoban.solver import solve

DAY = date(2026, 12, 15)
HARD_FEATURES = {"all", "any", "not", "count"}


def _condition_features(condition: Condition) -> set[str]:
    if isinstance(condition, str):
        return set()
    if "boxes_on_target_at_least" in condition:
        return {"count"}
    if "not" in condition:
        return {"not"} | _condition_features(condition["not"])
    if "all" in condition:
        features = {"all"}
        for clause in condition["all"]:
            features |= _condition_features(clause)
        return features
    if "any" in condition:
        features = {"any"}
        for clause in condition["any"]:
            features |= _condition_features(clause)
        return features
    return set()


def _solution_features(solution: Ruleset) -> set[str]:
    features: set[str] = set()
    for rule in solution.rules:
        features |= _condition_features(rule.when)
    return features


def test_generation_is_deterministic() -> None:
    for difficulty in DIFFICULTIES:
        assert generate(DAY, difficulty) == generate(DAY, difficulty)


def test_difficulties_increase_pillars_and_minimum_steps_without_more_boxes() -> None:
    assert [DIFFICULTIES[name].boxes for name in ("easy", "medium", "hard")] == [1, 2, 3]
    assert [DIFFICULTIES[name].pillars for name in ("easy", "medium", "hard")] == [1, 2, 4]
    assert [DIFFICULTIES[name].min_solution for name in ("easy", "medium", "hard")] == [4, 8, 12]


def test_difficulties_have_the_expected_shape() -> None:
    for name, spec in DIFFICULTIES.items():
        puzzle = generate(DAY, name)
        interior_walls = [
            cell
            for cell in puzzle.walls
            if 0 < cell[0] < puzzle.width - 1 and 0 < cell[1] < puzzle.height - 1
        ]

        assert puzzle.id.startswith("daily-v5-")
        assert puzzle.width == spec.width
        assert puzzle.height == spec.height
        assert len(puzzle.boxes) == spec.boxes
        assert not puzzle.is_won(puzzle.boxes)
        assert puzzle.solution_ruleset is not None
        assert len(interior_walls) == spec.pillars
        assert len(puzzle.solution_ruleset.rules) >= 2


def test_a_week_of_puzzles_is_solvable_and_uses_the_new_conditions() -> None:
    patterns = set()
    optimal_ticks = {name: [] for name in DIFFICULTIES}
    for offset in range(7):
        day = DAY + timedelta(days=offset)
        for name, spec in DIFFICULTIES.items():
            puzzle = generate(day, name)
            solution = puzzle.solution_ruleset

            assert solution is not None
            assert run(puzzle, solution).status == "won"
            for follower in WALL_FOLLOWERS:
                assert run(puzzle, follower).status != "won"
            conditions = repr(tuple(rule.when for rule in solution.rules))
            patterns.add((name, conditions))
            moves = solve(puzzle)
            assert moves is not None
            assert len(moves) >= spec.min_solution
            optimal_ticks[name].append(len(moves))
            features = _solution_features(solution)
            if name == "medium":
                assert features
            if name == "hard":
                assert HARD_FEATURES <= features
    assert len(patterns) >= 6
    averages = {name: sum(values) / len(values) for name, values in optimal_ticks.items()}
    assert averages["easy"] < averages["medium"] < averages["hard"]


def test_generated_puzzle_round_trips_through_dict() -> None:
    for difficulty in DIFFICULTIES:
        puzzle = generate(DAY, difficulty)

        assert Puzzle.from_dict(puzzle.to_dict()) == puzzle


def test_unknown_difficulty_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown difficulty"):
        generate(DAY, "nightmare")
