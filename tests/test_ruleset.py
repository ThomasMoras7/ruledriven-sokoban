import pytest

from ruledriven_sokoban.ruleset import CATALOG, DEFAULT_RULESET, InvalidRuleset, Rule, Ruleset


def test_ruleset_round_trip() -> None:
    data = {
        "name": "default",
        "version": 1,
        "rules": [{"when": "box_ahead", "then": "turn_right"}],
    }

    assert Ruleset.from_dict(data).to_dict() == data


def test_unknown_condition_is_rejected() -> None:
    with pytest.raises(InvalidRuleset, match="Unknown condition"):
        Rule(when="moon_phase", then="move")


def test_unknown_action_is_rejected() -> None:
    with pytest.raises(InvalidRuleset, match="Unknown action"):
        Rule(when="always", then="jump")


def test_missing_keys_are_reported() -> None:
    with pytest.raises(InvalidRuleset, match="Missing"):
        Ruleset.from_dict({"rules": [{"when": "always"}]})


def test_rule_limit_is_enforced() -> None:
    with pytest.raises(InvalidRuleset, match="at most"):
        Ruleset(rules=tuple(Rule(when="always", then="move") for _ in range(21)))


def test_atomic_rule_options_are_accepted() -> None:
    rule = Rule(when="box_ahead_on_target", then="turn_around")

    assert rule.to_dict() == {"when": "box_ahead_on_target", "then": "turn_around"}


def test_removed_box_on_target_is_rejected() -> None:
    with pytest.raises(InvalidRuleset, match="Unknown condition 'box_on_target'"):
        Rule(when="box_on_target", then="turn_around")


def test_starter_ruleset_has_priority_order() -> None:
    conditions = [rule.when for rule in DEFAULT_RULESET.rules]

    assert conditions == ["wall_ahead", "always"]


def test_composite_conditions_round_trip() -> None:
    data = {
        "name": "Composite",
        "version": 1,
        "rules": [
            {
                "when": {"all": ["box_right", {"not": {"boxes_on_target_at_least": 1}}]},
                "then": "turn_right",
            },
            {"when": {"any": ["wall_ahead", {"not": "box_left"}]}, "then": "turn_left"},
            {"when": {"not": "wall_ahead"}, "then": "move"},
            {"when": {"boxes_on_target_at_least": 2}, "then": "wait"},
        ],
    }

    assert Ruleset.from_dict(data).to_dict() == data


def test_invalid_composite_conditions_are_rejected() -> None:
    with pytest.raises(InvalidRuleset, match="positive integer"):
        Rule(when={"boxes_on_target_at_least": 0}, then="move")
    with pytest.raises(InvalidRuleset, match="non-empty"):
        Rule(when={"all": []}, then="move")
    with pytest.raises(InvalidRuleset, match="at most"):
        Rule(when={"any": ["always", "always", "always", "always", "always"]}, then="move")
    with pytest.raises(InvalidRuleset, match="Unknown condition"):
        Rule(when={"not": "moon_phase"}, then="move")
    with pytest.raises(InvalidRuleset, match="Expected"):
        Rule(when={"all": [{"any": ["always", "wall_ahead"]}]}, then="move")


def test_every_catalog_subject_direction_pair_is_valid() -> None:
    for subject in CATALOG["condition_subjects"]:
        if subject["kind"] != "direction":
            continue
        for direction in subject["directions"]:
            Rule(when=f"{subject['value']}_{direction}", then="wait")
    wall = next(subject for subject in CATALOG["condition_subjects"] if subject["value"] == "wall")
    assert wall["directions"] == ["ahead", "left", "right", "behind"]
    assert Rule(when="wall_behind", then="wait").when == "wall_behind"
