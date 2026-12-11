from ruledriven_sokoban.ruleset import Ruleset


def test_ruleset_round_trip() -> None:
    data = {"name": "default", "version": 1, "rules": [{"when": "box_ahead", "then": "push"}]}

    ruleset = Ruleset.from_dict(data)

    assert ruleset.to_dict() == data
