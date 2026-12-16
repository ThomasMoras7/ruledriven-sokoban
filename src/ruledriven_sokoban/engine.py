"""Deterministic engine: the same puzzle and ruleset always give the same run."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ruledriven_sokoban.puzzle import Puzzle
from ruledriven_sokoban.ruleset import Condition, Rule, Ruleset

Cell = tuple[int, int]

DELTAS: dict[str, Cell] = {
    "N": (0, -1),
    "E": (1, 0),
    "S": (0, 1),
    "W": (-1, 0),
}
TURN_RIGHT = {"N": "E", "E": "S", "S": "W", "W": "N"}
TURN_LEFT = {target: source for source, target in TURN_RIGHT.items()}
TURN_AROUND = {facing: TURN_LEFT[TURN_LEFT[facing]] for facing in DELTAS}
MAX_TICKS = 2000


@dataclass(frozen=True)
class Frame:
    """State of the board at one tick, plus the rule that led there."""

    tick: int
    robot: Cell
    facing: str
    boxes: tuple[Cell, ...]
    rule_index: int | None
    action: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "tick": self.tick,
            "robot": list(self.robot),
            "facing": self.facing,
            "boxes": [list(cell) for cell in self.boxes],
            "rule_index": self.rule_index,
            "action": self.action,
        }


@dataclass(frozen=True)
class RunResult:
    status: str
    ticks: int
    message: str
    frames: tuple[Frame, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "ticks": self.ticks,
            "message": self.message,
            "frames": [frame.to_dict() for frame in self.frames],
        }


def run(puzzle: Puzzle, ruleset: Ruleset, max_ticks: int | None = None) -> RunResult:
    """Apply the rules until the puzzle is solved, nothing matches, or time is up."""
    limit = min(max_ticks if max_ticks is not None else puzzle.max_ticks, MAX_TICKS)
    if limit < 1:
        raise ValueError("max_ticks must be at least 1.")

    robot, facing = puzzle.robot, puzzle.facing
    boxes = set(puzzle.boxes)
    frames = [_frame(0, robot, facing, boxes, None, None)]
    if puzzle.is_won(boxes):
        return RunResult(
            status="won",
            ticks=0,
            message="Solved before the first tick.",
            frames=tuple(frames),
        )

    status = "limit"
    message = f"Stopped after {limit} ticks without a win."

    for tick in range(1, limit + 1):
        match = _first_match(puzzle, ruleset, robot, facing, boxes)
        if match is None:
            status = "stuck"
            message = "No rule matches. The robot stops."
            break

        rule_index, rule = match
        robot, facing, boxes = _apply(puzzle, rule.then, robot, facing, boxes)
        frames.append(_frame(tick, robot, facing, boxes, rule_index, rule.then))

        if puzzle.is_won(boxes):
            status = "won"
            message = f"Solved in {tick} tick{'' if tick == 1 else 's'}."
            break

    return RunResult(status=status, ticks=frames[-1].tick, message=message, frames=tuple(frames))


def _frame(
    tick: int,
    robot: Cell,
    facing: str,
    boxes: set[Cell],
    rule_index: int | None,
    action: str | None,
) -> Frame:
    return Frame(
        tick=tick,
        robot=robot,
        facing=facing,
        boxes=tuple(sorted(boxes)),
        rule_index=rule_index,
        action=action,
    )


def _first_match(
    puzzle: Puzzle,
    ruleset: Ruleset,
    robot: Cell,
    facing: str,
    boxes: set[Cell],
) -> tuple[int, Rule] | None:
    for index, rule in enumerate(ruleset.rules):
        if _condition_holds(puzzle, rule.when, robot, facing, boxes):
            return index, rule
    return None


def _condition_holds(
    puzzle: Puzzle,
    condition: Condition,
    robot: Cell,
    facing: str,
    boxes: set[Cell],
) -> bool:
    if not isinstance(condition, str):
        if "all" in condition:
            return all(
                _condition_holds(puzzle, clause, robot, facing, boxes)
                for clause in condition["all"]
            )
        if "any" in condition:
            return any(
                _condition_holds(puzzle, clause, robot, facing, boxes)
                for clause in condition["any"]
            )
        if "not" in condition:
            return not _condition_holds(puzzle, condition["not"], robot, facing, boxes)
        if "boxes_on_target_at_least" in condition:
            placed = sum(1 for box in boxes if box in puzzle.targets)
            return placed >= condition["boxes_on_target_at_least"]
        return False

    ahead = _ahead(robot, facing)
    left = _ahead(robot, TURN_LEFT[facing])
    right = _ahead(robot, TURN_RIGHT[facing])
    behind = _ahead(robot, TURN_AROUND[facing])
    if condition == "box_ahead":
        return ahead in boxes
    if condition == "wall_ahead":
        return not puzzle.walkable(ahead)
    if condition == "target_ahead":
        return ahead in puzzle.targets
    if condition == "box_left":
        return left in boxes
    if condition == "target_left":
        return left in puzzle.targets
    if condition == "wall_left":
        return not puzzle.walkable(left)
    if condition == "box_right":
        return right in boxes
    if condition == "target_right":
        return right in puzzle.targets
    if condition == "wall_right":
        return not puzzle.walkable(right)
    if condition == "wall_behind":
        return not puzzle.walkable(behind)
    if condition == "box_behind":
        return behind in boxes
    if condition == "target_behind":
        return behind in puzzle.targets
    if condition == "box_on_target":
        return any(box in puzzle.targets for box in boxes)
    if condition == "box_ahead_on_target":
        return ahead in boxes and ahead in puzzle.targets
    if condition == "always":
        return True
    return False


def _apply(
    puzzle: Puzzle,
    action: str,
    robot: Cell,
    facing: str,
    boxes: set[Cell],
) -> tuple[Cell, str, set[Cell]]:
    """Run one action. Move pushes boxes ahead; a blocked move does nothing."""
    if action == "turn_left":
        return robot, TURN_LEFT[facing], boxes
    if action == "turn_right":
        return robot, TURN_RIGHT[facing], boxes
    if action == "turn_around":
        return robot, TURN_AROUND[facing], boxes
    if action == "wait":
        return robot, facing, boxes
    if action != "move":
        return robot, facing, boxes

    ahead = _ahead(robot, facing)
    if ahead in boxes:
        moved = push_chain(puzzle, boxes, ahead, DELTAS[facing])
        if moved is None:
            return robot, facing, boxes
        return ahead, facing, moved

    if puzzle.walkable(ahead):
        return ahead, facing, boxes
    return robot, facing, boxes


def push_chain(
    puzzle: Puzzle,
    boxes: set[Cell] | frozenset[Cell],
    ahead: Cell,
    delta: Cell,
) -> set[Cell] | None:
    """Push the contiguous chain starting at ahead. Return None when blocked."""
    dx, dy = delta
    chain: list[Cell] = []
    cell = ahead
    while cell in boxes:
        chain.append(cell)
        cell = (cell[0] + dx, cell[1] + dy)
    if not puzzle.walkable(cell):
        return None
    moved = set(boxes)
    moved.difference_update(chain)
    moved.update((box[0] + dx, box[1] + dy) for box in chain)
    return moved


def _ahead(robot: Cell, facing: str) -> Cell:
    dx, dy = DELTAS[facing]
    return robot[0] + dx, robot[1] + dy
