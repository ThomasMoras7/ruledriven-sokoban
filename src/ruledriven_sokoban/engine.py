"""Deterministic engine: a seed and a ruleset always give the same run."""

from dataclasses import dataclass

from ruledriven_sokoban.ruleset import Ruleset

Cell = tuple[int, int]


@dataclass(frozen=True)
class Puzzle:
    """Static puzzle data. Generation and solving are not implemented yet."""

    seed: int
    size: int
    walls: frozenset[Cell]
    boxes: frozenset[Cell]
    targets: frozenset[Cell]
    robot: Cell


@dataclass(frozen=True)
class Step:
    """One engine tick: where the robot went and why."""

    tick: int
    robot: Cell
    rule_index: int | None


def load_puzzle(seed: int, ruleset: Ruleset) -> Puzzle:
    """Return the puzzle for this seed. TODO: generator with that seed."""
    raise NotImplementedError("Puzzle generation is not implemented yet.")


def run(puzzle: Puzzle, ruleset: Ruleset, max_ticks: int = 1000) -> list[Step]:
    """Run the ruleset on the puzzle and return the steps. TODO: interpreter."""
    raise NotImplementedError("Ruleset interpretation is not implemented yet.")
