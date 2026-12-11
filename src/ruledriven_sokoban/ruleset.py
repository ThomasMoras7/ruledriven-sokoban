"""Ruleset model: the only source of the robot's behaviour."""

from dataclasses import dataclass, field
from typing import Any

# TODO: replace the loose dicts by a strict JSON schema.
Rule = dict[str, Any]


@dataclass(frozen=True)
class Ruleset:
    """Ordered rules the robot follows. Same ruleset, same result."""

    name: str
    version: int = 1
    rules: tuple[Rule, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "rules": list(self.rules),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Ruleset":
        """Build a ruleset from raw data. Validation is not implemented yet."""
        return cls(
            name=data["name"],
            version=data.get("version", 1),
            rules=tuple(data.get("rules", ())),
        )
