"""Seeded generator: open rooms with sparse pillars and verified solution rulesets."""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date
from itertools import combinations

from ruledriven_sokoban.engine import run
from ruledriven_sokoban.puzzle import Cell, Puzzle
from ruledriven_sokoban.ruleset import WALL_FOLLOWERS, Rule, Ruleset
from ruledriven_sokoban.solver import SolverLimit, solve


@dataclass(frozen=True)
class Difficulty:
    name: str
    width: int
    height: int
    boxes: int
    pillars: int


DIFFICULTIES: dict[str, Difficulty] = {
    "easy": Difficulty("easy", 7, 7, 1, 1),
    "medium": Difficulty("medium", 8, 8, 2, 1),
    "hard": Difficulty("hard", 9, 9, 3, 2),
}
ARCHETYPES: dict[str, tuple[str, ...]] = {
    "easy": ("lane", "pillar"),
    "medium": ("lane", "corner", "pillar"),
    "hard": ("lane", "corner", "pillar"),
}
MAX_ATTEMPTS = 20
GENERATOR_VERSION = 3

_MIRROR_CONDITION = {
    "box_left": "box_right",
    "box_right": "box_left",
    "target_left": "target_right",
    "target_right": "target_left",
    "wall_left": "wall_right",
    "wall_right": "wall_left",
}
_MIRROR_ACTION = {"turn_left": "turn_right", "turn_right": "turn_left"}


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


def _lane(columns: tuple[int, ...], box_count: int) -> Blueprint:
    if box_count == 1:
        rules = (
            Rule(when="box_right", then="turn_right"),
            Rule(when="always", then="move"),
        )
    else:
        rules = (
            Rule(when="box_ahead_on_target", then="turn_around"),
            Rule(when="box_right", then="turn_right"),
            Rule(when="wall_ahead", then="turn_right"),
            Rule(when="always", then="move"),
        )
    return Blueprint(
        robot=(1, 1),
        facing="E",
        boxes=frozenset((x, 2) for x in columns),
        targets=frozenset((x, 4) for x in columns),
        solution=Ruleset(name="Solution", rules=rules),
    )


def _corner(start: int, box_count: int) -> Blueprint:
    boxes = {(start, 2)} | {(start + i, 2) for i in range(1, box_count)}
    targets = {(start, 4)} | {(start + i + 2, 2) for i in range(1, box_count)}
    rules = (
        Rule(when="box_ahead_on_target", then="turn_around"),
        Rule(when="box_right", then="turn_right"),
        Rule(when="always", then="move"),
    )
    return Blueprint(
        robot=(1, 1),
        facing="E",
        boxes=frozenset(boxes),
        targets=frozenset(targets),
        solution=Ruleset(name="Solution", rules=rules),
    )


def _pillar(column: int, box_count: int) -> Blueprint:
    boxes = {(column + 1 + i, 2) for i in range(box_count)}
    targets = {(column + 3 + i, 2) for i in range(box_count)}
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


def _reflect_y(blueprint: Blueprint, height: int) -> Blueprint:
    def reflect(cell: Cell) -> Cell:
        return cell[0], height - 1 - cell[1]

    rules = tuple(
        Rule(
            when=_MIRROR_CONDITION.get(rule.when, rule.when),
            then=_MIRROR_ACTION.get(rule.then, rule.then),
        )
        for rule in blueprint.solution.rules
    )
    return Blueprint(
        robot=reflect(blueprint.robot),
        facing=blueprint.facing,
        boxes=frozenset(reflect(cell) for cell in blueprint.boxes),
        targets=frozenset(reflect(cell) for cell in blueprint.targets),
        solution=Ruleset(name=blueprint.solution.name, rules=rules),
        walls=frozenset(reflect(cell) for cell in blueprint.walls),
    )


def _build_blueprint(spec: Difficulty, rng: random.Random) -> Blueprint:
    kind = rng.choice(ARCHETYPES[spec.name])
    if kind == "lane":
        columns = rng.choice(_column_sets(spec.width, spec.boxes))
        blueprint = _lane(columns, spec.boxes)
    elif kind == "corner":
        start = rng.choice(range(1, spec.width - spec.boxes - 2))
        blueprint = _corner(start, spec.boxes)
    else:
        column = rng.choice(range(1, spec.width - spec.boxes - 3))
        blueprint = _pillar(column, spec.boxes)
    if not rng.choice((True, False)):
        blueprint = _reflect_y(blueprint, spec.height)
    return blueprint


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
    if moves is None:
        return None
    return puzzle
