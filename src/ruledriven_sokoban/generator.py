"""Seeded generator: open rooms with sparse pillars and verified solution rulesets."""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date
from itertools import combinations

from ruledriven_sokoban.engine import run
from ruledriven_sokoban.puzzle import Puzzle
from ruledriven_sokoban.ruleset import DEFAULT_RULESET, Rule, Ruleset
from ruledriven_sokoban.solver import SolverLimit, solve


@dataclass(frozen=True)
class Difficulty:
    name: str
    width: int
    height: int
    boxes: int
    min_solution: int
    pillars: int


DIFFICULTIES: dict[str, Difficulty] = {
    "easy": Difficulty("easy", 7, 7, 1, 3, 1),
    "medium": Difficulty("medium", 8, 8, 2, 8, 1),
    "hard": Difficulty("hard", 9, 9, 3, 14, 2),
}
MAX_ATTEMPTS = 20
GENERATOR_VERSION = 3

WALL_FOLLOWERS = (
    DEFAULT_RULESET,
    Ruleset(
        name="Left wall follower",
        rules=(
            Rule(when="wall_ahead", then="turn_left"),
            Rule(when="always", then="move"),
        ),
    ),
)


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


def _attempt(day: date, spec: Difficulty, rng: random.Random) -> Puzzle | None:
    width, height = spec.width, spec.height
    top = rng.choice((True, False))
    columns = rng.choice(_column_sets(width, spec.boxes))
    box_columns = set(columns)

    if top:
        robot = (1, 1)
        boxes = {(x, 2) for x in columns}
        targets = {(x, 4) for x in columns}
        side_condition, turn = "box_right", "turn_right"
    else:
        robot = (1, height - 2)
        boxes = {(x, height - 3) for x in columns}
        targets = {(x, height - 5) for x in columns}
        side_condition, turn = "box_left", "turn_left"

    if spec.boxes == 1:
        rules = (
            Rule(when=side_condition, then=turn),
            Rule(when="always", then="move"),
        )
    else:
        rules = (
            Rule(when="box_ahead_on_target", then="turn_around"),
            Rule(when=side_condition, then=turn),
            Rule(when="wall_ahead", then=turn),
            Rule(when="always", then="move"),
        )
    solution = Ruleset(name="Solution", rules=rules)

    walls = {
        (x, y)
        for x in range(width)
        for y in range(height)
        if x in (0, width - 1) or y in (0, height - 1)
    }
    candidates = [
        (x, y)
        for x in range(2, width - 2)
        for y in range(3, height - 3)
        if x not in box_columns
    ]
    if len(candidates) < spec.pillars:
        return None
    walls.update(rng.sample(candidates, spec.pillars))

    puzzle = Puzzle(
        id=puzzle_id(day, spec.name),
        name=f"Daily {spec.name}",
        width=width,
        height=height,
        walls=frozenset(walls),
        boxes=frozenset(boxes),
        targets=frozenset(targets),
        robot=robot,
        facing="E",
        max_ticks=200,
        solution_ruleset=solution,
    )
    if run(puzzle, solution).status != "won":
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
