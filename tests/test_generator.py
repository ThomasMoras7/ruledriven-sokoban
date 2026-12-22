import random
from datetime import date, timedelta

import pytest

from ruledriven_sokoban.engine import run
from ruledriven_sokoban.generator import (
    DIFFICULTIES,
    HARD_FEATURES,
    MIN_HOOKS_PER_PUZZLE,
    _place_local_chain,
    _relative_geometry,
    _solution_features,
    generate,
)
from ruledriven_sokoban.puzzle import Puzzle
from ruledriven_sokoban.ruleset import WALL_FOLLOWERS
from ruledriven_sokoban.solver import solve

DAY = date(2026, 12, 15)


def test_generation_is_deterministic() -> None:
    for difficulty in DIFFICULTIES:
        assert generate(DAY, difficulty) == generate(DAY, difficulty)


def test_difficulties_increase_walls_and_minimum_steps_without_more_boxes() -> None:
    assert [DIFFICULTIES[name].boxes for name in ("easy", "medium", "hard")] == [1, 2, 3]
    assert [DIFFICULTIES[name].walls for name in ("easy", "medium", "hard")] == [6, 10, 16]
    assert [DIFFICULTIES[name].min_solution for name in ("easy", "medium", "hard")] == [4, 8, 12]
    assert [DIFFICULTIES[name].min_hooks for name in ("easy", "medium", "hard")] == [0, 1, 2]
    assert MIN_HOOKS_PER_PUZZLE == 1


def test_difficulties_have_the_expected_shape() -> None:
    for name, spec in DIFFICULTIES.items():
        puzzle = generate(DAY, name)
        interior_walls = [
            cell
            for cell in puzzle.walls
            if 0 < cell[0] < puzzle.width - 1 and 0 < cell[1] < puzzle.height - 1
        ]

        assert puzzle.id.startswith("daily-v8-")
        assert puzzle.width == spec.width
        assert puzzle.height == spec.height
        assert len(puzzle.boxes) == spec.boxes
        assert not puzzle.is_won(puzzle.boxes)
        assert puzzle.solution_ruleset is not None
        assert len(interior_walls) == spec.walls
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


def test_starts_boxes_and_targets_vary_across_days() -> None:
    for name in DIFFICULTIES:
        starts = set()
        facings = set()
        box_rows = set()
        box_cols = set()
        target_rows = set()
        target_cols = set()
        non_edge_start = False
        for offset in range(25):
            puzzle = generate(DAY + timedelta(days=offset), name)
            starts.add(puzzle.robot)
            facings.add(puzzle.facing)
            x, y = puzzle.robot
            if 1 < x < puzzle.width - 2 and 1 < y < puzzle.height - 2:
                non_edge_start = True
            for _, box_y in puzzle.boxes:
                box_rows.add(box_y)
            for box_x, _ in puzzle.boxes:
                box_cols.add(box_x)
            for _, target_y in puzzle.targets:
                target_rows.add(target_y)
            for target_x, _ in puzzle.targets:
                target_cols.add(target_x)
        assert len(starts) >= 8
        assert facings == {"N", "E", "S", "W"}
        assert non_edge_start
        assert len(box_rows) >= 3
        assert len(box_cols) >= 3
        assert len(target_rows) >= 3
        assert len(target_cols) >= 3


def _box_tracks(puzzle: Puzzle) -> list[tuple[tuple[int, int], tuple[int, int], set[tuple[int, int]]]]:
    solution = puzzle.solution_ruleset
    assert solution is not None
    result = run(puzzle, solution)
    assert result.status == "won"
    positions = {cell: index for index, cell in enumerate(sorted(puzzle.boxes))}
    starts = {index: cell for cell, index in positions.items()}
    directions: dict[int, set[tuple[int, int]]] = {
        index: set() for index in positions.values()
    }
    previous = set(puzzle.boxes)
    for frame in result.frames[1:]:
        current = set(frame.boxes)
        if current == previous:
            continue
        old = next(iter(previous - current))
        new = next(iter(current - previous))
        index = positions.pop(old)
        positions[new] = index
        directions[index].add((new[0] - old[0], new[1] - old[1]))
        previous = current
    ends = {index: cell for cell, index in positions.items()}
    return [(starts[index], ends[index], directions[index]) for index in starts]


def test_boxes_and_targets_are_staggered_with_at_least_one_hook() -> None:
    for offset in range(7):
        day = DAY + timedelta(days=offset)
        for name, spec in DIFFICULTIES.items():
            puzzle = generate(day, name)
            box_rows = {y for _, y in puzzle.boxes}
            box_cols = {x for x, _ in puzzle.boxes}
            target_rows = {y for _, y in puzzle.targets}
            target_cols = {x for x, _ in puzzle.targets}
            assert len(box_rows) == len(puzzle.boxes)
            assert len(box_cols) == len(puzzle.boxes)
            assert len(target_rows) == len(puzzle.targets)
            assert len(target_cols) == len(puzzle.targets)
            hooked = 0
            for start, end, directions in _box_tracks(puzzle):
                moved_x = any(dx != 0 for dx, _ in directions)
                moved_y = any(dy != 0 for _, dy in directions)
                assert moved_x or moved_y
                if moved_x and moved_y:
                    hooked += 1
                    assert end[0] != start[0] and end[1] != start[1]
                else:
                    assert end[0] == start[0] or end[1] == start[1]
            assert hooked >= max(MIN_HOOKS_PER_PUZZLE, spec.min_hooks)
            assert hooked <= spec.boxes


def _hooked_box_count(puzzle: Puzzle) -> int:
    return sum(
        1
        for _, _, directions in _box_tracks(puzzle)
        if any(dx != 0 for dx, _ in directions)
        and any(dy != 0 for _, dy in directions)
    )


def _local_shape(puzzle: Puzzle) -> tuple:
    cells = [
        ("b", x - puzzle.robot[0], y - puzzle.robot[1])
        for x, y in puzzle.boxes
    ] + [
        ("t", x - puzzle.robot[0], y - puzzle.robot[1])
        for x, y in puzzle.targets
    ]
    transforms = (
        lambda x, y: (x, y),
        lambda x, y: (x, -y),
        lambda x, y: (-x, y),
        lambda x, y: (-x, -y),
        lambda x, y: (y, x),
        lambda x, y: (y, -x),
        lambda x, y: (-y, x),
        lambda x, y: (-y, -x),
    )
    return min(
        tuple(sorted((kind, *transform(x, y)) for kind, x, y in cells))
        for transform in transforms
    )


def test_hook_minimums_allow_straight_boxes() -> None:
    for name in ("medium", "hard"):
        spec = DIFFICULTIES[name]
        seen: set[int] = set()
        for offset in range(25):
            puzzle = generate(DAY + timedelta(days=offset), name)
            hooked = _hooked_box_count(puzzle)
            assert hooked >= spec.min_hooks
            seen.add(hooked)
        assert min(seen) == spec.min_hooks
        assert spec.boxes in seen


def test_procedural_geometry_diversity_beats_fixed_pools() -> None:
    minimum_shapes = {"easy": 12, "medium": 14, "hard": 12}
    for name, minimum in minimum_shapes.items():
        shapes = {
            _local_shape(generate(DAY + timedelta(days=offset), name))
            for offset in range(60)
        }
        assert len(shapes) >= minimum


def test_invalid_local_unit_and_unplaceable_chain_are_rejected() -> None:
    assert _relative_geometry("N", 1, ((2, 0, 1),)) is None
    assert (
        _place_local_chain(
            "N", DIFFICULTIES["easy"], 1, ((10, 1, 1),), random.Random(0)
        )
        is None
    )


def test_generated_puzzle_round_trips_through_dict() -> None:
    for difficulty in DIFFICULTIES:
        puzzle = generate(DAY, difficulty)

        assert Puzzle.from_dict(puzzle.to_dict()) == puzzle


def test_unknown_difficulty_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown difficulty"):
        generate(DAY, "nightmare")
