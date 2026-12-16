"""Ruleset model: the only source of the robot's behaviour."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

CONDITION_LABELS = {
    "box_ahead": "a box is ahead",
    "target_ahead": "a target is ahead",
    "wall_ahead": "a wall is ahead",
    "box_left": "a box is on the left",
    "target_left": "a target is on the left",
    "wall_left": "a wall is on the left",
    "box_right": "a box is on the right",
    "target_right": "a target is on the right",
    "wall_right": "a wall is on the right",
    "wall_behind": "a wall is behind",
    "box_behind": "a box is behind",
    "target_behind": "a target is behind",
    "box_on_target": "a box is on a target",
    "box_ahead_on_target": "a box ahead is on a target",
    "always": "always",
}
ACTION_LABELS = {
    "move": "move forward (pushes boxes)",
    "turn_right": "turn right",
    "turn_left": "turn left",
    "turn_around": "turn around",
    "wait": "wait",
}
CONDITIONS = tuple(CONDITION_LABELS)
ACTIONS = tuple(ACTION_LABELS)
MAX_RULES = 20
MAX_CONDITION_CLAUSES = 4

# The UI builds a condition from a subject (box, target, wall, state) and a
# direction or count, then combines clauses with AND/OR and optional NOT.
CONDITION_DIRECTIONS = (
    {"value": "ahead", "label": "ahead"},
    {"value": "left", "label": "left"},
    {"value": "right", "label": "right"},
    {"value": "behind", "label": "behind"},
)
CONDITION_SUBJECTS = (
    {"value": "box", "label": "Box", "kind": "direction", "directions": ["ahead", "left", "right", "behind"]},
    {"value": "target", "label": "Target", "kind": "direction", "directions": ["ahead", "left", "right", "behind"]},
    {"value": "wall", "label": "Wall", "kind": "direction", "directions": ["ahead", "left", "right", "behind"]},
    {"value": "box_on_target", "label": "Box on target", "kind": "atomic"},
    {"value": "box_ahead_on_target", "label": "Box ahead on target", "kind": "atomic"},
    {"value": "boxes_on_target_at_least", "label": "Boxes on target", "kind": "count"},
    {"value": "always", "label": "Always", "kind": "atomic"},
)
CONDITION_COUNTS = (1, 2, 3)

# The single source the UI reads for its selects.
CATALOG = {
    "conditions": [{"value": value, "label": label} for value, label in CONDITION_LABELS.items()],
    "condition_subjects": [dict(subject) for subject in CONDITION_SUBJECTS],
    "condition_directions": [dict(direction) for direction in CONDITION_DIRECTIONS],
    "condition_counts": list(CONDITION_COUNTS),
    "max_condition_clauses": MAX_CONDITION_CLAUSES,
    "actions": [{"value": value, "label": label} for value, label in ACTION_LABELS.items()],
    "max_rules": MAX_RULES,
}

Condition = str | dict[str, Any]


class InvalidRuleset(ValueError):
    """Raised when a ruleset cannot be read."""


def _validate_atom(value: Any) -> None:
    if not isinstance(value, str) or value not in CONDITIONS:
        raise InvalidRuleset(
            f"Unknown condition '{value}'. Use one of: {', '.join(CONDITIONS)}."
        )


def _validate_leaf(value: Any) -> None:
    if isinstance(value, str):
        _validate_atom(value)
        return
    if isinstance(value, dict) and set(value) == {"boxes_on_target_at_least"}:
        count = value["boxes_on_target_at_least"]
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise InvalidRuleset("'boxes_on_target_at_least' must be a positive integer.")
        return
    raise InvalidRuleset("Expected an atomic condition or a box count condition.")


def _validate_clause(value: Any) -> None:
    if isinstance(value, dict) and set(value) == {"not"}:
        _validate_leaf(value["not"])
        return
    _validate_leaf(value)


def _validate_condition(value: Any) -> None:
    if isinstance(value, str):
        _validate_atom(value)
        return
    if not isinstance(value, dict):
        raise InvalidRuleset("A condition must be a name or an object.")
    keys = set(value)
    if keys == {"boxes_on_target_at_least"}:
        _validate_leaf(value)
        return
    if keys == {"not"}:
        _validate_leaf(value["not"])
        return
    if keys in ({"all"}, {"any"}):
        key = next(iter(keys))
        raw = value[key]
        if not isinstance(raw, list) or not raw:
            raise InvalidRuleset(f"'{key}' needs a non-empty list of conditions.")
        if len(raw) > MAX_CONDITION_CLAUSES:
            raise InvalidRuleset(f"'{key}' holds at most {MAX_CONDITION_CLAUSES} conditions.")
        for clause in raw:
            _validate_clause(clause)
        return
    raise InvalidRuleset(f"Unknown condition '{value}'.")


@dataclass(frozen=True)
class Rule:
    """One ordered rule: when the condition holds, run the action."""

    when: Condition
    then: str

    def __post_init__(self) -> None:
        _validate_condition(self.when)
        if self.then not in ACTIONS:
            raise InvalidRuleset(
                f"Unknown action '{self.then}'. Use one of: {', '.join(ACTIONS)}."
            )

    def to_dict(self) -> dict[str, Any]:
        return {"when": self.when, "then": self.then}

    @classmethod
    def from_dict(cls, data: Any) -> "Rule":
        if not isinstance(data, dict):
            raise InvalidRuleset("Each rule must be an object with 'when' and 'then'.")
        missing = {"when", "then"} - set(data)
        if missing:
            raise InvalidRuleset(f"Each rule needs 'when' and 'then'. Missing: {', '.join(sorted(missing))}.")
        return cls(when=data["when"], then=str(data["then"]))


@dataclass(frozen=True)
class Ruleset:
    """Ordered rules. The first rule that matches wins, on every tick."""

    name: str = "Custom"
    version: int = 1
    rules: tuple[Rule, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.name:
            raise InvalidRuleset("The ruleset needs a name.")
        if len(self.rules) > MAX_RULES:
            raise InvalidRuleset(f"A ruleset holds at most {MAX_RULES} rules.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "rules": [rule.to_dict() for rule in self.rules],
        }

    @classmethod
    def from_dict(cls, data: Any) -> "Ruleset":
        if not isinstance(data, dict):
            raise InvalidRuleset("The ruleset must be a JSON object.")
        raw_rules = data.get("rules", [])
        if not isinstance(raw_rules, list):
            raise InvalidRuleset("'rules' must be a list.")
        if len(raw_rules) > MAX_RULES:
            raise InvalidRuleset(f"A ruleset holds at most {MAX_RULES} rules.")
        return cls(
            name=str(data.get("name", "Custom")),
            version=int(data.get("version", 1)),
            rules=tuple(Rule.from_dict(item) for item in raw_rules),
        )


DEFAULT_RULESET = Ruleset(
    name="Wall follower",
    rules=(
        Rule(when="wall_ahead", then="turn_right"),
        Rule(when="always", then="move"),
    ),
)

LEFT_WALL_FOLLOWER = Ruleset(
    name="Left wall follower",
    rules=(
        Rule(when="wall_ahead", then="turn_left"),
        Rule(when="always", then="move"),
    ),
)

WALL_FOLLOWERS = (DEFAULT_RULESET, LEFT_WALL_FOLLOWER)
