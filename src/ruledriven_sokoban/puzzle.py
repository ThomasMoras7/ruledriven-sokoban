"""Puzzle data, the ASCII map parser, and the fixed POC puzzle."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from ruledriven_sokoban.ruleset import InvalidRuleset, Ruleset

Cell = tuple[int, int]
FACINGS = ("N", "E", "S", "W")

POC_LAYOUT = (
    "#########",
    "#R      #",
    "#       #",
    "#       #",
    "#      b#",
    "#      T#",
    "#########",
)


@dataclass(frozen=True)
class Puzzle:
    """Static puzzle data. It holds no behaviour."""

    id: str
    name: str
    width: int
    height: int
    walls: frozenset[Cell]
    boxes: frozenset[Cell]
    targets: frozenset[Cell]
    robot: Cell
    facing: str
    max_ticks: int = 200
    solution_ruleset: Ruleset | None = None

    def walkable(self, cell: Cell) -> bool:
        """True for a floor cell inside the grid."""
        x, y = cell
        return 0 <= x < self.width and 0 <= y < self.height and cell not in self.walls

    def is_won(self, boxes: Iterable[Cell]) -> bool:
        placed = set(boxes)
        return all(target in placed for target in self.targets)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Puzzle":
        """Rebuild a puzzle from the JSON shape used by the API and the store."""
        try:
            walls = frozenset((int(cell[0]), int(cell[1])) for cell in data["walls"])
            boxes = frozenset((int(cell[0]), int(cell[1])) for cell in data["boxes"])
            targets = frozenset((int(cell[0]), int(cell[1])) for cell in data["targets"])
            robot = (int(data["robot"][0]), int(data["robot"][1]))
            facing = str(data["facing"])
            width = int(data["width"])
            height = int(data["height"])
            max_ticks = int(data.get("max_ticks", 200))
            puzzle_id = str(data["id"])
            name = str(data["name"])
            raw_solution = data.get("solution_ruleset")
            solution_ruleset = Ruleset.from_dict(raw_solution) if raw_solution else None
        except (KeyError, TypeError, ValueError, InvalidRuleset, IndexError) as exc:
            raise ValueError("Invalid puzzle data.") from exc
        if facing not in FACINGS:
            raise ValueError(f"Facing must be one of: {', '.join(FACINGS)}.")
        if width <= 0 or height <= 0:
            raise ValueError("The puzzle size must be positive.")
        if not boxes or len(boxes) != len(targets):
            raise ValueError("The puzzle needs as many boxes as targets.")
        return cls(
            id=puzzle_id,
            name=name,
            width=width,
            height=height,
            walls=walls,
            boxes=boxes,
            targets=targets,
            robot=robot,
            facing=facing,
            max_ticks=max_ticks,
            solution_ruleset=solution_ruleset,
        )

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "width": self.width,
            "height": self.height,
            "walls": [list(cell) for cell in sorted(self.walls)],
            "boxes": [list(cell) for cell in sorted(self.boxes)],
            "targets": [list(cell) for cell in sorted(self.targets)],
            "robot": list(self.robot),
            "facing": self.facing,
            "max_ticks": self.max_ticks,
        }
        if self.solution_ruleset is not None:
            data["solution_ruleset"] = self.solution_ruleset.to_dict()
        return data


def parse_layout(layout: Sequence[str], *, id: str, name: str, facing: str = "E") -> Puzzle:
    """Read an ASCII map. # wall, R robot, b box, T target, space floor."""
    if not layout:
        raise ValueError("The layout is empty.")
    width = len(layout[0])
    if width == 0 or any(len(row) != width for row in layout):
        raise ValueError("All layout rows must have the same length.")
    if facing not in FACINGS:
        raise ValueError(f"Facing must be one of: {', '.join(FACINGS)}.")

    walls: set[Cell] = set()
    boxes: set[Cell] = set()
    targets: set[Cell] = set()
    robots: list[Cell] = []
    for y, row in enumerate(layout):
        for x, symbol in enumerate(row):
            cell = (x, y)
            if symbol == "#":
                walls.add(cell)
            elif symbol == "b":
                boxes.add(cell)
            elif symbol == "T":
                targets.add(cell)
            elif symbol == "*":
                boxes.add(cell)
                targets.add(cell)
            elif symbol == "R":
                robots.append(cell)
            elif symbol != " ":
                raise ValueError(f"Unknown symbol {symbol!r} at {cell}.")

    if len(robots) != 1:
        raise ValueError("The layout must contain exactly one robot (R).")
    if not boxes or not targets:
        raise ValueError("The layout needs at least one box (b) and one target (T).")
    if len(boxes) != len(targets):
        raise ValueError("The layout needs as many boxes as targets.")

    return Puzzle(
        id=id,
        name=name,
        width=width,
        height=len(layout),
        walls=frozenset(walls),
        boxes=frozenset(boxes),
        targets=frozenset(targets),
        robot=robots[0],
        facing=facing,
    )


POC_PUZZLE = parse_layout(POC_LAYOUT, id="poc-01", name="First contact")
