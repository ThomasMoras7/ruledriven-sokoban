"""Seeded daily puzzle generator. It builds a solvable state by reversing moves."""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date

from ruledriven_sokoban.puzzle import FACINGS, Cell, Puzzle
from ruledriven_sokoban.solver import SolverLimit, solve

DELTAS: dict[str, Cell] = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}


@dataclass(frozen=True)
class Difficulty:
    name: str
    width: int
    height: int
    boxes: int
    scramble: int
    min_solution: int


DIFFICULTIES: dict[str, Difficulty] = {
    "easy": Difficulty("easy", 7, 7, 1, 12, 3),
    "medium": Difficulty("medium", 8, 8, 2, 24, 6),
    "hard": Difficulty("hard", 9, 9, 3, 36, 9),
}
MAX_ATTEMPTS = 40


def generate(day: date, difficulty: str) -> Puzzle:
    """Build a deterministic puzzle for one day and difficulty."""
    spec = DIFFICULTIES.get(difficulty)
    if spec is None:
        raise ValueError(f"Unknown difficulty: {difficulty}.")
    seed = f"{day.isoformat()}:{difficulty}"
    for attempt in range(MAX_ATTEMPTS):
        rng = random.Random(f"{seed}:{attempt}")
        puzzle = _attempt(day, spec, rng)
        if puzzle is None:
            continue
        try:
            moves = solve(puzzle)
        except SolverLimit:
            continue
        if moves is not None and len(moves) >= spec.min_solution:
            return puzzle
    raise RuntimeError(f"Could not generate a {difficulty} puzzle for {day}.")


def _attempt(day: date, spec: Difficulty, rng: random.Random) -> Puzzle | None:
    floor = {
        (x, y)
        for x in range(1, spec.width - 1)
        for y in range(1, spec.height - 1)
    }
    targets = set(rng.sample(sorted(floor), spec.boxes))
    boxes = set(targets)
    robot = rng.choice(sorted(floor - boxes))

    pulls = 0
    for _ in range(spec.scramble):
        options: list[tuple[str, Cell, Cell | None]] = []
        for move, (dx, dy) in DELTAS.items():
            dest = (robot[0] + dx, robot[1] + dy)
            if dest in floor and dest not in boxes:
                options.append(("move", dest, None))
            box = (robot[0] + dx, robot[1] + dy)
            back = (robot[0] - dx, robot[1] - dy)
            if box in boxes and back in floor and back not in boxes:
                options.append(("pull", back, box))
        if not options:
            break
        # A pull moves the box to the robot cell. Keep boxes off targets.
        pulls_available = [option for option in options if option[0] == "pull"]
        safe_pulls = [option for option in pulls_available if option[1] not in targets]
        moves_available = [option for option in options if option[0] == "move"]
        if safe_pulls:
            kind, dest, box = rng.choice(safe_pulls)
        elif moves_available:
            kind, dest, box = rng.choice(moves_available)
        else:
            kind, dest, box = rng.choice(pulls_available)
        if kind == "move":
            robot = dest
        else:
            assert box is not None
            boxes.remove(box)
            boxes.add(robot)
            robot = dest
            pulls += 1

    if pulls < spec.boxes or boxes & targets:
        return None

    walls = frozenset(
        (x, y)
        for x in range(spec.width)
        for y in range(spec.height)
        if x in (0, spec.width - 1) or y in (0, spec.height - 1)
    )
    return Puzzle(
        id=f"daily-{day.isoformat()}-{spec.name}",
        name=f"Daily {spec.name}",
        width=spec.width,
        height=spec.height,
        walls=walls,
        boxes=frozenset(boxes),
        targets=frozenset(targets),
        robot=robot,
        facing=rng.choice(FACINGS),
        max_ticks=200,
    )
