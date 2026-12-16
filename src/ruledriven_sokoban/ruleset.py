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

# The single source the UI reads for its selects.
CATALOG = {
    "conditions": [{"value": value, "label": label} for value, label in CONDITION_LABELS.items()],
    "actions": [{"value": value, "label": label} for value, label in ACTION_LABELS.items()],
    "max_rules": MAX_RULES,
}


class InvalidRuleset(ValueError):
    """Raised when a ruleset cannot be read."""


@dataclass(frozen=True)
class Rule:
    """One ordered rule: when the condition holds, run the action."""

    when: str
    then: str

    def __post_init__(self) -> None:
        if self.when not in CONDITIONS:
            raise InvalidRuleset(
                f"Unknown condition '{self.when}'. Use one of: {', '.join(CONDITIONS)}."
            )
        if self.then not in ACTIONS:
            raise InvalidRuleset(
                f"Unknown action '{self.then}'. Use one of: {', '.join(ACTIONS)}."
            )

    def to_dict(self) -> dict[str, str]:
        return {"when": self.when, "then": self.then}

    @classmethod
    def from_dict(cls, data: Any) -> "Rule":
        if not isinstance(data, dict):
            raise InvalidRuleset("Each rule must be an object with 'when' and 'then'.")
        missing = {"when", "then"} - set(data)
        if missing:
            raise InvalidRuleset(f"Each rule needs 'when' and 'then'. Missing: {', '.join(sorted(missing))}.")
        return cls(when=str(data["when"]), then=str(data["then"]))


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
