"""Seeded generator: wall-guided corridors and dead ends with a verified solution ruleset."""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date

from ruledriven_sokoban.engine import run
from ruledriven_sokoban.puzzle import Cell, Puzzle
from ruledriven_sokoban.ruleset import Rule, Ruleset
from ruledriven_sokoban.solver import SolverLimit, solve


@dataclass(frozen=True)
class Difficulty:
    name: str
    width: int
    height: int
    boxes: int
    min_solution: int


DIFFICULTIES: dict[str, Difficulty] = {
    "easy": Difficulty("easy", 7, 7, 1, 1),
    "medium": Difficulty("medium", 8, 8, 2, 2),
    "hard": Difficulty("hard", 9, 9, 3, 3),
}
MAX_ATTEMPTS = 20
GENERATOR_VERSION = 2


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


def _attempt(day: date, spec: Difficulty, rng: random.Random) -> Puzzle | None:
    width, height, boxes = spec.width, spec.height, spec.boxes
    n_x, n_y = width - 2, height - 2
    interior = {(x, y) for x in range(1, width - 1) for y in range(1, height - 1)}

    if rng.choice(("left_corridor", "dead_end")) == "left_corridor":
        x_turn = rng.randint(1, n_x - 2 * boxes)
        y_turn = rng.randint(2, n_y)
        path = {(x, 1) for x in range(x_turn, n_x + 1)}
        path |= {(x_turn, y) for y in range(1, y_turn + 1)}
        path |= {(x, y_turn) for x in range(x_turn, x_turn + 2 * boxes + 1)}
        boxes_cells = {(x_turn + i, y_turn) for i in range(1, boxes + 1)}
        target_cells = {(x_turn + i, y_turn) for i in range(boxes + 1, 2 * boxes + 1)}
        robot = (n_x, 1)
        facing = "W"
        solution = Ruleset(
            name="Solution",
            rules=(
                Rule(when="wall_ahead", then="turn_left"),
                Rule(when="always", then="move"),
            ),
        )
    else:
        x = rng.randint(1, n_x - 1)
        path = {(x, y) for y in range(1, 2 * boxes + 2)}
        path.add((x + 1, 1))
        boxes_cells = {(x, y) for y in range(2, boxes + 2)}
        target_cells = {(x, y) for y in range(boxes + 2, 2 * boxes + 2)}
        robot = (x, 1)
        facing = "N"
        solution = Ruleset(
            name="Solution",
            rules=(
                Rule(when="box_behind", then="turn_around"),
                Rule(when="always", then="move"),
            ),
        )

    walls = frozenset(
        (x, y)
        for x in range(width)
        for y in range(height)
        if x in (0, width - 1) or y in (0, height - 1) or (x, y) not in path
    )
    puzzle = Puzzle(
        id=puzzle_id(day, spec.name),
        name=f"Daily {spec.name}",
        width=width,
        height=height,
        walls=walls,
        boxes=frozenset(boxes_cells),
        targets=frozenset(target_cells),
        robot=robot,
        facing=facing,
        max_ticks=200,
        solution_ruleset=solution,
    )
    if run(puzzle, solution).status != "won":
        return None
    try:
        moves = solve(puzzle)
    except SolverLimit:
        return None
    if moves is None or len(moves) < spec.min_solution:
        return None
    return puzzle
