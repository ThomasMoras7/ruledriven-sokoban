"""Seeded generator: procedural hook-chain blueprints built from local units.

An archetype is written in robot-local coordinates: ``a`` counts cells forward
from the robot origin and ``b`` counts cells to its right. Each box unit is
sampled on the fly. A hooked box (``d1 > 0``) is pushed sideways on ``1 + d1``
cells, then forward on ``d2`` cells onto a target off both axes; a straight box
(``d1 = 0``) is pushed forward on ``d2`` cells and is only compatible as the
first unit. Each unit adds three functional walls and the next unit starts in a
frame rotated by 90°. Boxes and targets sit on distinct rows and columns for
each group. The minimum number of hooked boxes is 0/1/2 for easy/medium/hard,
with at least one hooked box per puzzle.

Each attempt picks a facing, a hook family (right or left), a hook count and
samples the unit parameters from declared ranges. The chain is built and
validated locally unit by unit, rejecting the attempt at the first invalid cell.
The robot start is then drawn from the interior cells compatible with the chain;
the placed blueprint is checked against the solution ruleset, completed with
walls that block the wall followers and fill the room, and finally checked with
the BFS lower bound.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date

from ruledriven_sokoban.engine import RunResult, run
from ruledriven_sokoban.puzzle import FACINGS, Cell, Puzzle
from ruledriven_sokoban.ruleset import WALL_FOLLOWERS, Condition, Rule, Ruleset
from ruledriven_sokoban.solver import SolverLimit, solve


@dataclass(frozen=True)
class Difficulty:
    name: str
    width: int
    height: int
    boxes: int
    walls: int
    min_solution: int
    min_hooks: int


DIFFICULTIES: dict[str, Difficulty] = {
    "easy": Difficulty("easy", 7, 7, 1, 6, 4, 0),
    "medium": Difficulty("medium", 8, 8, 2, 10, 8, 1),
    "hard": Difficulty("hard", 9, 9, 3, 16, 12, 2),
}
MIN_HOOKS_PER_PUZZLE = 1
ARCHETYPES: dict[str, tuple[str, ...]] = {
    "easy": ("hook-right", "hook-left"),
    "medium": ("chain-right", "chain-left"),
    "hard": ("chain3-right", "chain3-left"),
}
ARCHETYPE_SIGNS: dict[str, int] = {
    "hook-right": 1,
    "hook-left": -1,
    "chain-right": 1,
    "chain-left": -1,
    "chain3-right": 1,
    "chain3-left": -1,
}
MAX_ATTEMPTS = 2000
MAX_BLOCK_WALLS = 6
GENERATOR_VERSION = 8
HARD_FEATURES = frozenset({"all", "any", "not", "count"})

# Parameter ranges compatible with the five-rule hook solution.
# Easy fits longer first hooks; medium/hard chains need compact first units.
_FIRST_HOOK_RANGES: dict[str, tuple[tuple[int, ...], tuple[int, ...]]] = {
    "easy": ((0, 1, 2, 3), (1, 2, 3)),
    "medium": ((0, 1), (1, 2)),
    "hard": ((0, 1), (1, 2)),
}
_FIRST_STRAIGHT_A0 = (0, 1)
_D2 = (1, 2)
_SECOND_A0 = (1, 2, 3)
_SECOND_D1 = (1, 2)
_SECOND_MIN_A0_D1 = 3
_THIRD_A0 = 1
_THIRD_D1 = (2, 3)
_THIRD_D2 = 1

_FORWARD: dict[str, Cell] = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
_RIGHT: dict[str, Cell] = {"N": (1, 0), "E": (0, 1), "S": (-1, 0), "W": (0, -1)}
_NEIGHBOURS: tuple[Cell, ...] = ((1, 0), (-1, 0), (0, 1), (0, -1))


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


def _inside_grid(cell: Cell, width: int, height: int) -> bool:
    x, y = cell
    return 0 <= x < width and 0 <= y < height


def _interior(cell: Cell, spec: Difficulty) -> bool:
    x, y = cell
    return 1 <= x <= spec.width - 2 and 1 <= y <= spec.height - 2


def _hook_rules(sign: int, boxes: int) -> tuple[Rule, ...]:
    if boxes == 3:
        first = Rule(
            when={
                "all": [
                    "box_ahead_on_target",
                    {"not": {"boxes_on_target_at_least": boxes}},
                ]
            },
            then="turn_around",
        )
    else:
        first = Rule(when="box_ahead_on_target", then="turn_around")
    if sign == 1:
        return (
            first,
            Rule(when={"all": ["box_left", "wall_right"]}, then="turn_left"),
            Rule(when={"any": ["box_right", "wall_left"]}, then="turn_right"),
            Rule(when="wall_ahead", then="turn_left"),
            Rule(when="always", then="move"),
        )
    return (
        first,
        Rule(when={"all": ["box_right", "wall_left"]}, then="turn_right"),
        Rule(when={"any": ["box_left", "wall_right"]}, then="turn_left"),
        Rule(when="wall_ahead", then="turn_right"),
        Rule(when="always", then="move"),
    )


def _relative_geometry(
    facing: str, sign: int, params: tuple[tuple[int, int, int], ...]
) -> tuple[set[Cell], set[Cell], set[Cell]] | None:
    """Build and validate a chain relative to the robot origin (0, 0)."""
    origin = (0, 0)
    u = _FORWARD[facing]
    v = _RIGHT[facing]
    boxes: set[Cell] = set()
    targets: set[Cell] = set()
    walls: set[Cell] = set()
    box_rows: set[int] = set()
    box_cols: set[int] = set()
    target_rows: set[int] = set()
    target_cols: set[int] = set()
    for a0, d1, d2 in params:
        def add(a: int, b: int) -> Cell:
            return (
                origin[0] + a * u[0] + b * v[0],
                origin[1] + a * u[1] + b * v[1],
            )

        box = add(a0, sign)
        target = add(a0 + d2, sign * (1 + d1))
        unit_walls = [
            add(a0 + 1, sign * d1),
            add(a0 - 2, sign * d1),
            add(a0 - 2, sign * (d1 + 1)),
        ]
        if box == origin or target == origin or box == target:
            return None
        if box in boxes or box in targets or box in walls:
            return None
        if target in boxes or target in targets or target in walls:
            return None
        if box[0] in box_cols or box[1] in box_rows:
            return None
        if target[0] in target_cols or target[1] in target_rows:
            return None
        for wall in unit_walls:
            if wall == origin or wall == box or wall == target:
                return None
            if wall in boxes or wall in targets:
                return None
        boxes.add(box)
        targets.add(target)
        walls.update(unit_walls)
        box_rows.add(box[1])
        box_cols.add(box[0])
        target_rows.add(target[1])
        target_cols.add(target[0])
        origin = add(a0 - 1, sign * (1 + d1))
        u, v = (sign * v[0], sign * v[1]), (-sign * u[0], -sign * u[1])
    return boxes, targets, walls


def _blueprint(
    robot: Cell,
    facing: str,
    spec: Difficulty,
    sign: int,
    boxes: set[Cell],
    targets: set[Cell],
    walls: set[Cell],
) -> Blueprint:
    def shift(cell: Cell) -> Cell:
        return robot[0] + cell[0], robot[1] + cell[1]

    return Blueprint(
        robot=robot,
        facing=facing,
        boxes=frozenset(shift(cell) for cell in boxes),
        targets=frozenset(shift(cell) for cell in targets),
        solution=Ruleset(name="Solution", rules=_hook_rules(sign, spec.boxes)),
        walls=frozenset(shift(cell) for cell in walls),
    )


def _chain_from_params(
    robot: Cell,
    facing: str,
    spec: Difficulty,
    sign: int,
    params: tuple[tuple[int, int, int], ...],
) -> Blueprint | None:
    """Build a chain from sampled params and reject at the first invalid cell."""
    geometry = _relative_geometry(facing, sign, params)
    if geometry is None:
        return None
    boxes, targets, walls = geometry
    for dx, dy in boxes | targets:
        if not _interior((robot[0] + dx, robot[1] + dy), spec):
            return None
    for dx, dy in walls:
        if not _inside_grid((robot[0] + dx, robot[1] + dy), spec.width, spec.height):
            return None
    return _blueprint(robot, facing, spec, sign, boxes, targets, walls)


def _sample_params(
    spec: Difficulty, rng: random.Random
) -> tuple[tuple[int, int, int], ...] | None:
    min_hooks = max(MIN_HOOKS_PER_PUZZLE, spec.min_hooks)
    hook_count = rng.randint(min_hooks, spec.boxes)
    hook_units = set(range(spec.boxes))
    if hook_count < spec.boxes:
        # A straight box is only compatible as the first unit of a chain.
        hook_units.discard(0)
    params: list[tuple[int, int, int]] = []
    for index in range(spec.boxes):
        if index == 0:
            if index in hook_units:
                a0_choices, d1_choices = _FIRST_HOOK_RANGES[spec.name]
                a0 = rng.choice(a0_choices)
                d1 = rng.choice(d1_choices)
            else:
                a0 = rng.choice(_FIRST_STRAIGHT_A0)
                d1 = 0
            d2 = rng.choice(_D2)
        elif index == 1:
            if index not in hook_units:
                return None
            a0 = rng.choice(_SECOND_A0)
            d1 = rng.choice(_SECOND_D1)
            if a0 + d1 < _SECOND_MIN_A0_D1:
                return None
            d2 = rng.choice(_D2)
        else:
            if index not in hook_units:
                return None
            a0 = _THIRD_A0
            d1 = rng.choice(_THIRD_D1)
            d2 = _THIRD_D2
        params.append((a0, d1, d2))
    return tuple(params)


def _place_local_chain(
    facing: str,
    spec: Difficulty,
    sign: int,
    params: tuple[tuple[int, int, int], ...],
    rng: random.Random,
) -> Blueprint | None:
    """Build the chain locally, then place its start in the grid interior."""
    geometry = _relative_geometry(facing, sign, params)
    if geometry is None:
        return None
    boxes, targets, walls = geometry
    min_x, max_x = 1, spec.width - 2
    min_y, max_y = 1, spec.height - 2
    for dx, dy in boxes | targets:
        min_x = max(min_x, 1 - dx)
        max_x = min(max_x, spec.width - 2 - dx)
        min_y = max(min_y, 1 - dy)
        max_y = min(max_y, spec.height - 2 - dy)
    for dx, dy in walls:
        min_x = max(min_x, -dx)
        max_x = min(max_x, spec.width - 1 - dx)
        min_y = max(min_y, -dy)
        max_y = min(max_y, spec.height - 1 - dy)
    if min_x > max_x or min_y > max_y:
        return None
    robot = (rng.randint(min_x, max_x), rng.randint(min_y, max_y))
    return _blueprint(robot, facing, spec, sign, boxes, targets, walls)


def _hook_chain(
    facing: str,
    spec: Difficulty,
    rng: random.Random,
    sign: int,
) -> Blueprint | None:
    """Sample box units on the fly, validate locally, then place the chain."""
    params = _sample_params(spec, rng)
    if params is None:
        return None
    return _place_local_chain(facing, spec, sign, params, rng)


def _build_blueprint(
    spec: Difficulty, kind: str, facing: str, rng: random.Random
) -> Blueprint | None:
    sign = ARCHETYPE_SIGNS.get(kind)
    if sign is None:
        raise ValueError(f"Unknown archetype: {kind}.")
    return _hook_chain(facing, spec, rng, sign)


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


def _border(spec: Difficulty) -> frozenset[Cell]:
    return frozenset(
        (x, y)
        for x in range(spec.width)
        for y in range(spec.height)
        if x in (0, spec.width - 1) or y in (0, spec.height - 1)
    )


def _used_cells(blueprint: Blueprint, result: RunResult) -> set[Cell]:
    used = {blueprint.robot} | set(blueprint.boxes) | set(blueprint.targets)
    for frame in result.frames:
        used.add(frame.robot)
        used.update(frame.boxes)
    return used


def _interior_count(walls: set[Cell], spec: Difficulty) -> int:
    return sum(1 for cell in walls if _interior(cell, spec))


def _block_followers(
    day: date,
    spec: Difficulty,
    blueprint: Blueprint,
    walls: set[Cell],
    result: RunResult,
    rng: random.Random,
) -> tuple[set[Cell], RunResult] | None:
    """Add walls on a winning wall follower path until both followers lose."""
    for _ in range(MAX_BLOCK_WALLS):
        puzzle = _puzzle(day, spec, blueprint, frozenset(walls))
        winner = next(
            (follower for follower in WALL_FOLLOWERS if run(puzzle, follower).status == "won"),
            None,
        )
        if winner is None:
            return walls, result
        if _interior_count(walls, spec) >= spec.walls:
            return None
        follower_run = run(puzzle, winner)
        used = _used_cells(blueprint, result)
        path: list[Cell] = []
        for frame in follower_run.frames:
            cell = frame.robot
            if (
                cell not in path
                and _interior(cell, spec)
                and cell not in walls
                and cell not in used
            ):
                path.append(cell)
        placed = False
        while path:
            cell = rng.choice(path)
            path.remove(cell)
            trial = walls | {cell}
            trial_result = run(
                _puzzle(day, spec, blueprint, frozenset(trial)), blueprint.solution
            )
            if trial_result.status == "won":
                walls = trial
                result = trial_result
                placed = True
                break
        if not placed:
            return None
    return None


def _add_parasite_walls(
    day: date,
    spec: Difficulty,
    blueprint: Blueprint,
    walls: set[Cell],
    result: RunResult,
    rng: random.Random,
) -> tuple[set[Cell], RunResult] | None:
    """Grow the wall density up to the difficulty target without breaking the solution."""
    target = spec.walls
    if _interior_count(walls, spec) >= target:
        return walls, result
    used = _used_cells(blueprint, result)
    pool = [
        (x, y)
        for x in range(1, spec.width - 1)
        for y in range(1, spec.height - 1)
        if (x, y) not in walls and (x, y) not in used
    ]
    rng.shuffle(pool)
    while _interior_count(walls, spec) < target and pool:
        adjacent = [
            cell
            for cell in pool
            if any(
                (cell[0] + dx, cell[1] + dy) in walls for dx, dy in _NEIGHBOURS
            )
        ]
        candidates = adjacent if adjacent and rng.random() < 0.6 else pool
        cell = rng.choice(candidates)
        pool.remove(cell)
        trial = walls | {cell}
        trial_puzzle = _puzzle(day, spec, blueprint, frozenset(trial))
        trial_result = run(trial_puzzle, blueprint.solution)
        if trial_result.status != "won":
            continue
        if any(run(trial_puzzle, follower).status == "won" for follower in WALL_FOLLOWERS):
            continue
        walls = trial
        result = trial_result
        used = _used_cells(blueprint, result)
        pool = [candidate for candidate in pool if candidate not in used]
    if _interior_count(walls, spec) < target:
        return None
    return walls, result


def _attempt(day: date, spec: Difficulty, rng: random.Random) -> Puzzle | None:
    # 1. Facing and archetype, then a locally built chain placed on the grid.
    facing = rng.choice(FACINGS)
    kind = rng.choice(ARCHETYPES[spec.name])
    blueprint = _build_blueprint(spec, kind, facing, rng)
    if blueprint is None:
        return None
    features = _solution_features(blueprint.solution)
    if spec.name == "medium" and not features:
        return None
    if spec.name == "hard" and not HARD_FEATURES <= features:
        return None

    walls = set(_border(spec)) | set(blueprint.walls)
    base = _puzzle(day, spec, blueprint, frozenset(walls))
    result = run(base, blueprint.solution)
    if result.status != "won" or base.is_won(base.boxes):
        return None

    # 4-5. Check the wall followers and add walls that block them.
    blocked = _block_followers(day, spec, blueprint, walls, result, rng)
    if blocked is None:
        return None
    walls, result = blocked
    # More parasite walls: density and rooms, tested against the solution.
    filled = _add_parasite_walls(day, spec, blueprint, walls, result, rng)
    if filled is None:
        return None
    walls, _ = filled

    # 6. Final BFS lower bound. The solution and both followers were already
    # checked on the final wall set by the wall steps above.
    puzzle = _puzzle(day, spec, blueprint, frozenset(walls))
    try:
        moves = solve(puzzle)
    except SolverLimit:
        return None
    if moves is None or len(moves) < spec.min_solution:
        return None
    return puzzle
