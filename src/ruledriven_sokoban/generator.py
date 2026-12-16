"""Seeded generator: open rooms with sparse pillars and verified solution rulesets."""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date
from itertools import combinations
from typing import Any

from ruledriven_sokoban.engine import run
from ruledriven_sokoban.puzzle import Cell, Puzzle
from ruledriven_sokoban.ruleset import WALL_FOLLOWERS, Condition, Rule, Ruleset
from ruledriven_sokoban.solver import SolverLimit, solve


@dataclass(frozen=True)
class Difficulty:
    name: str
    width: int
    height: int
    boxes: int
    pillars: int
    min_solution: int
    push_distance: int


DIFFICULTIES: dict[str, Difficulty] = {
    "easy": Difficulty("easy", 7, 7, 1, 1, 4, 2),
    "medium": Difficulty("medium", 8, 8, 2, 2, 8, 3),
    "hard": Difficulty("hard", 9, 9, 3, 4, 12, 3),
}
ARCHETYPES: dict[str, tuple[str, ...]] = {
    "easy": ("lane", "pillar"),
    "medium": ("lane", "corner", "shuttle"),
    "hard": ("shuttle", "zigzag"),
}
MAX_ATTEMPTS = 40
GENERATOR_VERSION = 5
HARD_FEATURES = frozenset({"all", "any", "not", "count"})

_MIRROR_CONDITION = {
    "box_left": "box_right",
    "box_right": "box_left",
    "target_left": "target_right",
    "target_right": "target_left",
    "wall_left": "wall_right",
    "wall_right": "wall_left",
}
_MIRROR_ACTION = {"turn_left": "turn_right", "turn_right": "turn_left"}
_MIRROR_FACING = {"N": "S", "S": "N", "E": "E", "W": "W"}


@dataclass(frozen=True)
class Blueprint:
    robot: Cell
    facing: str
    boxes: frozenset[Cell]
    targets: frozenset[Cell]
    solution: Ruleset
    walls: frozenset[Cell] = frozenset()


def puzzle_id(day: date, difficulty: str) -> str:
    return f"daily-v{GENERATOR_VERSION}-{day.isoformat()}-{difficulty}"


def generate(day: date, difficulty: str) -> Puzzle:
    """Build a deterministic puzzle and its solution ruleset."""
    spec = DIFFICULTIES.get(difficulty)
    if spec is None:
        raise ValueError(f"Unknown difficulty: {difficulty}.")
    seed = f"v{GENERATOR_VERSION}:{day.isoformat()}:{difficulty}"
    for attempt in range(MAX_ATTEMPTS):
        rng = random.Random(f"{seed}:{attempt}")
        puzzle = _attempt(day, spec, rng)
        if puzzle is not None:
            return puzzle
    raise RuntimeError(f"Could not generate a {difficulty} puzzle for {day}.")


def _column_sets(width: int, count: int) -> list[tuple[int, ...]]:
    """Box columns, at least two cells apart so side sensors stay quiet on return."""
    cells = range(1, width - 1)
    return [
        combo
        for combo in combinations(cells, count)
        if all(b - a >= 2 for a, b in zip(combo, combo[1:]))
    ]


def _left_sets(x0: int, count: int) -> list[tuple[int, ...]]:
    if count == 0:
        return [()]
    return [
        combo
        for combo in combinations(range(1, x0), count)
        if all(b - a >= 2 for a, b in zip(combo, combo[1:]))
    ]


def _lane(columns: tuple[int, ...], box_count: int, distance: int) -> Blueprint:
    if box_count == 1:
        rules = (
            Rule(when="box_right", then="turn_right"),
            Rule(when="always", then="move"),
        )
    else:
        rules = (
            Rule(when="box_ahead_on_target", then="turn_around"),
            Rule(when={"any": ["box_right", "wall_ahead"]}, then="turn_right"),
            Rule(when="always", then="move"),
        )
    return Blueprint(
        robot=(1, 1),
        facing="E",
        boxes=frozenset((x, 2) for x in columns),
        targets=frozenset((x, 2 + distance) for x in columns),
        solution=Ruleset(name="Solution", rules=rules),
    )


def _corner(start: int, box_count: int, distance: int) -> Blueprint:
    boxes = {(start, 2)} | {(start + i, 2) for i in range(1, box_count)}
    targets = {(start, 2 + distance)} | {
        (start + i + distance, 2) for i in range(1, box_count)
    }
    rules = (
        Rule(when="box_ahead_on_target", then="turn_around"),
        Rule(
            when={"all": ["box_right", {"not": {"boxes_on_target_at_least": 1}}]},
            then="turn_right",
        ),
        Rule(
            when={"all": ["box_right", {"boxes_on_target_at_least": 1}]},
            then="turn_right",
        ),
        Rule(when="always", then="move"),
    )
    return Blueprint(
        robot=(1, 1),
        facing="E",
        boxes=frozenset(boxes),
        targets=frozenset(targets),
        solution=Ruleset(name="Solution", rules=rules),
    )


def _pillar(column: int, box_count: int, distance: int) -> Blueprint:
    boxes = {(column + 1 + i, 2) for i in range(box_count)}
    targets = {(column + 1 + distance + i, 2) for i in range(box_count)}
    rules = (
        Rule(when="box_left", then="turn_left"),
        Rule(when="wall_ahead", then="turn_right"),
        Rule(when="always", then="move"),
    )
    return Blueprint(
        robot=(1, 1),
        facing="E",
        boxes=frozenset(boxes),
        targets=frozenset(targets),
        solution=Ruleset(name="Solution", rules=rules),
        walls=frozenset({(column + 1, 1)}),
    )


def _shuttle(x0: int, columns: tuple[int, ...], distance: int) -> Blueprint:
    rules = (
        Rule(when="box_ahead_on_target", then="turn_around"),
        Rule(
            when={"all": ["wall_ahead", {"not": {"boxes_on_target_at_least": 1}}]},
            then="turn_right",
        ),
        Rule(when={"any": ["box_left", "wall_ahead"]}, then="turn_left"),
        Rule(when="box_right", then="turn_right"),
        Rule(when="always", then="move"),
    )
    return Blueprint(
        robot=(x0, 1),
        facing="N",
        boxes=frozenset((x, 2) for x in columns),
        targets=frozenset((x, 2 + distance) for x in columns),
        solution=Ruleset(name="Solution", rules=rules),
    )


def _zigzag(x0: int, left: int, right_one: int, right_two: int, distance: int) -> Blueprint:
    rules = (
        Rule(when="box_ahead_on_target", then="turn_around"),
        Rule(
            when={"all": ["wall_ahead", {"boxes_on_target_at_least": 2}]},
            then="turn_right",
        ),
        Rule(
            when={"all": ["wall_ahead", {"not": {"boxes_on_target_at_least": 1}}]},
            then="turn_right",
        ),
        Rule(when={"any": ["box_left", "wall_ahead"]}, then="turn_left"),
        Rule(when="box_right", then="turn_right"),
        Rule(when="always", then="move"),
    )
    return Blueprint(
        robot=(x0, 1),
        facing="N",
        boxes=frozenset((x, 2) for x in (left, right_one, right_two)),
        targets=frozenset((x, 2 + distance) for x in (left, right_one, right_two)),
        solution=Ruleset(name="Solution", rules=rules),
    )


def _zigzag_choices(width: int) -> list[tuple[int, int, int, int]]:
    return [
        (x0, left, right_one, right_two)
        for x0 in range(2, width - 2)
        for left in range(1, x0)
        for right_one in range(x0 + 1, width - 2)
        for right_two in range(right_one + 2, width - 1)
    ]


def _mirror_condition(condition: Condition) -> Condition:
    if isinstance(condition, str):
        return _MIRROR_CONDITION.get(condition, condition)
    mirrored: dict[str, Any] = {}
    for key, value in condition.items():
        if key in ("all", "any"):
            mirrored[key] = [_mirror_condition(clause) for clause in value]
        elif key == "not":
            mirrored[key] = _mirror_condition(value)
        else:
            mirrored[key] = value
    return mirrored


def _reflect_y(blueprint: Blueprint, height: int) -> Blueprint:
    def reflect(cell: Cell) -> Cell:
        return cell[0], height - 1 - cell[1]

    rules = tuple(
        Rule(
            when=_mirror_condition(rule.when),
            then=_MIRROR_ACTION.get(rule.then, rule.then),
        )
        for rule in blueprint.solution.rules
    )
    return Blueprint(
        robot=reflect(blueprint.robot),
        facing=_MIRROR_FACING[blueprint.facing],
        boxes=frozenset(reflect(cell) for cell in blueprint.boxes),
        targets=frozenset(reflect(cell) for cell in blueprint.targets),
        solution=Ruleset(name=blueprint.solution.name, rules=rules),
        walls=frozenset(reflect(cell) for cell in blueprint.walls),
    )


def _build_blueprint(spec: Difficulty, rng: random.Random) -> Blueprint:
    kind = rng.choice(ARCHETYPES[spec.name])
    distance = spec.push_distance
    if kind == "lane":
        columns = rng.choice(_column_sets(spec.width, spec.boxes))
        blueprint = _lane(columns, spec.boxes, distance)
    elif kind == "pillar":
        column = rng.choice(
            range(1, spec.width - spec.boxes - distance - 1)
        )
        blueprint = _pillar(column, spec.boxes, distance)
    elif kind == "corner":
        start = rng.choice(range(1, spec.width - spec.boxes - distance))
        blueprint = _corner(start, spec.boxes, distance)
    elif kind == "shuttle":
        x0 = rng.choice(
            [
                candidate
                for candidate in range(2, spec.width - 2)
                if _left_sets(candidate, spec.boxes - 1)
            ]
        )
        left = rng.choice(_left_sets(x0, spec.boxes - 1))
        right = rng.choice(range(x0 + 1, spec.width - 1))
        blueprint = _shuttle(x0, left + (right,), distance)
    else:
        x0, left, right_one, right_two = rng.choice(_zigzag_choices(spec.width))
        blueprint = _zigzag(x0, left, right_one, right_two, distance)
    if not rng.choice((True, False)):
        blueprint = _reflect_y(blueprint, spec.height)
    return blueprint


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


def _puzzle(day: date, spec: Difficulty, blueprint: Blueprint, walls: frozenset[Cell]) -> Puzzle:
    return Puzzle(
        id=puzzle_id(day, spec.name),
        name=f"Daily {spec.name}",
        width=spec.width,
        height=spec.height,
        walls=walls,
        boxes=blueprint.boxes,
        targets=blueprint.targets,
        robot=blueprint.robot,
        facing=blueprint.facing,
        max_ticks=200,
        solution_ruleset=blueprint.solution,
    )


def _attempt(day: date, spec: Difficulty, rng: random.Random) -> Puzzle | None:
    blueprint = _build_blueprint(spec, rng)
    features = _solution_features(blueprint.solution)
    if spec.name == "medium" and not features:
        return None
    if spec.name == "hard" and not HARD_FEATURES <= features:
        return None

    width, height = spec.width, spec.height
    border = frozenset(
        (x, y)
        for x in range(width)
        for y in range(height)
        if x in (0, width - 1) or y in (0, height - 1)
    )
    base_walls = border | blueprint.walls
    base = _puzzle(day, spec, blueprint, base_walls)
    result = run(base, blueprint.solution)
    if result.status != "won":
        return None

    extra_pillars = spec.pillars - len(blueprint.walls)
    walls = set(base_walls)
    if extra_pillars > 0:
        used = {blueprint.robot} | set(blueprint.boxes) | set(blueprint.targets)
        for frame in result.frames:
            used.add(frame.robot)
            used.update(frame.boxes)
        candidates = [
            (x, y)
            for x in range(1, width - 1)
            for y in range(1, height - 1)
            if (x, y) not in used and (x, y) not in walls
        ]
        if len(candidates) < extra_pillars:
            return None
        walls.update(rng.sample(candidates, extra_pillars))

    puzzle = _puzzle(day, spec, blueprint, frozenset(walls))
    if run(puzzle, blueprint.solution).status != "won":
        return None
    if any(run(puzzle, follower).status == "won" for follower in WALL_FOLLOWERS):
        return None
    try:
        moves = solve(puzzle)
    except SolverLimit:
        return None
    if moves is None or len(moves) < spec.min_solution:
        return None
    return puzzle
