"""Breadth-first Sokoban solver. It proves that a generated puzzle is solvable."""

from __future__ import annotations

from collections import deque

from ruledriven_sokoban.puzzle import Cell, Puzzle

MOVES: dict[str, Cell] = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
MAX_STATES = 250_000

State = tuple[Cell, frozenset[Cell]]


class SolverLimit(RuntimeError):
    """The solver stopped before it found a solution or proved there is none."""


def _deadlocked(puzzle: Puzzle, cell: Cell, boxes: frozenset[Cell]) -> bool:
    """A box in a corner, off its target, can never move again."""
    if cell in puzzle.targets:
        return False
    x, y = cell
    up = not puzzle.walkable((x, y - 1))
    down = not puzzle.walkable((x, y + 1))
    left = not puzzle.walkable((x - 1, y))
    right = not puzzle.walkable((x + 1, y))
    return (up or down) and (left or right)


def solve(puzzle: Puzzle, *, max_states: int = MAX_STATES) -> list[str] | None:
    """Return a shortest move sequence, or None when no solution exists.

    Raises SolverLimit when the state budget is reached before a conclusion.
    """
    start: State = (puzzle.robot, frozenset(puzzle.boxes))
    if puzzle.is_won(start[1]):
        return []

    parents: dict[State, tuple[State, str] | None] = {start: None}
    queue: deque[State] = deque([start])
    while queue:
        state = queue.popleft()
        robot, boxes = state
        for move, (dx, dy) in MOVES.items():
            ahead = (robot[0] + dx, robot[1] + dy)
            if not puzzle.walkable(ahead):
                continue
            if ahead in boxes:
                chain: list[Cell] = []
                cell = ahead
                while cell in boxes:
                    chain.append(cell)
                    cell = (cell[0] + dx, cell[1] + dy)
                if not puzzle.walkable(cell):
                    continue
                next_boxes = set(boxes)
                next_boxes.difference_update(chain)
                shifted = [(box[0] + dx, box[1] + dy) for box in chain]
                next_boxes.update(shifted)
                frozen = frozenset(next_boxes)
                if any(_deadlocked(puzzle, box, frozen) for box in shifted):
                    continue
                next_state: State = (ahead, frozen)
            else:
                next_state = (ahead, boxes)
            if next_state in parents:
                continue
            parents[next_state] = (state, move)
            if puzzle.is_won(next_state[1]):
                return _path(parents, next_state)
            if len(parents) >= max_states:
                raise SolverLimit(f"The solver reached {max_states} states.")
            queue.append(next_state)
    return None


def _path(parents: dict[State, tuple[State, str] | None], state: State) -> list[str]:
    moves: list[str] = []
    while True:
        entry = parents[state]
        if entry is None:
            break
        previous, move = entry
        moves.append(move)
        state = previous
    moves.reverse()
    return moves
