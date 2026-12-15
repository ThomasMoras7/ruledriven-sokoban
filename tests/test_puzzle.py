import pytest

from ruledriven_sokoban.puzzle import POC_PUZZLE, Puzzle, parse_layout


def test_poc_puzzle_round_trips_through_dict() -> None:
    assert Puzzle.from_dict(POC_PUZZLE.to_dict()) == POC_PUZZLE


def test_poc_puzzle_contents() -> None:
    assert POC_PUZZLE.robot == (1, 1)
    assert POC_PUZZLE.boxes == frozenset({(7, 4)})
    assert POC_PUZZLE.targets == frozenset({(7, 5)})


def test_rows_must_have_the_same_length() -> None:
    with pytest.raises(ValueError, match="same length"):
        parse_layout(("#####", "#R#", "##"), id="bad", name="Bad")


def test_unknown_symbol_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown symbol"):
        parse_layout(("#####", "#R? #", "#bT #", "#####"), id="bad", name="Bad")


def test_layout_needs_one_robot() -> None:
    with pytest.raises(ValueError, match="exactly one robot"):
        parse_layout(("#####", "# b #", "# T #", "#####"), id="bad", name="Bad")
