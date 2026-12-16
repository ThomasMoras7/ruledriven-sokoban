from ruledriven_sokoban.engine import run
from ruledriven_sokoban.puzzle import POC_LAYOUT, POC_PUZZLE, parse_layout
from ruledriven_sokoban.ruleset import DEFAULT_RULESET, Rule, Ruleset


def test_starter_ruleset_solves_the_puzzle() -> None:
    result = run(POC_PUZZLE, DEFAULT_RULESET)

    assert result.status == "won"
    assert result.ticks == 10
    assert result.frames[0].tick == 0
    assert len(result.frames) == result.ticks + 1
    assert set(result.frames[-1].boxes) == set(POC_PUZZLE.targets)


def test_empty_ruleset_stops_at_once() -> None:
    result = run(POC_PUZZLE, Ruleset(name="Empty"))

    assert result.status == "stuck"
    assert result.ticks == 0
    assert len(result.frames) == 1


def test_wait_rule_reaches_the_tick_limit() -> None:
    result = run(POC_PUZZLE, Ruleset(rules=(Rule(when="always", then="wait"),)), max_ticks=5)

    assert result.status == "limit"
    assert result.ticks == 5
    assert len(result.frames) == 6


def test_rule_order_changes_the_result() -> None:
    moving_first = Ruleset(
        rules=(
            Rule(when="always", then="move"),
            Rule(when="wall_ahead", then="turn_right"),
        )
    )

    result = run(POC_PUZZLE, moving_first)

    assert result.status == "limit"


def test_same_ruleset_gives_the_same_run() -> None:
    first = run(POC_PUZZLE, DEFAULT_RULESET)
    second = run(POC_PUZZLE, DEFAULT_RULESET)

    assert first == second


def test_wall_ahead_turns_the_robot() -> None:
    ruleset = Ruleset(rules=(Rule(when="always", then="turn_right"),))

    result = run(POC_PUZZLE, ruleset, max_ticks=4)

    assert [frame.facing for frame in result.frames] == ["E", "S", "W", "N", "E"]


def test_turn_left_action() -> None:
    result = run(POC_PUZZLE, Ruleset(rules=(Rule(when="always", then="turn_left"),)), max_ticks=1)

    assert result.frames[1].facing == "N"


def test_solved_puzzle_wins_before_the_first_tick() -> None:
    puzzle = parse_layout(("#####", "#R* #", "#####"), id="solved", name="Solved")

    result = run(puzzle, Ruleset())

    assert result.status == "won"
    assert result.ticks == 0
    assert len(result.frames) == 1


def test_target_ahead_condition() -> None:
    puzzle = parse_layout(("#####", "#RT #", "#b  #", "#####"), id="target", name="Target")
    ruleset = Ruleset(
        rules=(Rule(when="target_ahead", then="turn_left"), Rule(when="always", then="move"))
    )

    result = run(puzzle, ruleset, max_ticks=1)

    assert result.frames[1].robot == puzzle.robot
    assert result.frames[1].facing == "N"


def test_move_pushes_a_box_ahead() -> None:
    puzzle = parse_layout(("######", "#Rb T#", "######"), id="push", name="Push")

    result = run(puzzle, Ruleset(rules=(Rule(when="always", then="move"),)), max_ticks=1)

    assert result.frames[1].robot == (2, 1)
    assert result.frames[1].boxes == ((3, 1),)


def test_move_pushes_a_chain_of_boxes() -> None:
    puzzle = parse_layout(("#######", "#RbbTT#", "#######"), id="chain", name="Chain")

    result = run(puzzle, Ruleset(rules=(Rule(when="always", then="move"),)), max_ticks=1)

    assert result.frames[1].robot == (2, 1)
    assert result.frames[1].boxes == ((3, 1), (4, 1))


def test_blocked_chain_does_not_move() -> None:
    puzzle = parse_layout(("######", "#Rbb##", "#TT  #", "######"), id="blocked-chain", name="Blocked chain")

    result = run(puzzle, Ruleset(rules=(Rule(when="always", then="move"),)), max_ticks=1)

    assert result.frames[1].robot == (1, 1)
    assert result.frames[1].boxes == ((2, 1), (3, 1))
    assert result.status == "limit"


def test_blocked_move_does_not_push_the_box() -> None:
    puzzle = parse_layout(("#####", "#Rb##", "#T  #", "#####"), id="blocked", name="Blocked")

    result = run(puzzle, Ruleset(rules=(Rule(when="always", then="move"),)), max_ticks=1)

    assert result.frames[1].robot == (1, 1)
    assert result.frames[1].boxes == ((2, 1),)
    assert result.status == "limit"


def test_turn_around_action() -> None:
    result = run(POC_PUZZLE, Ruleset(rules=(Rule(when="always", then="turn_around"),)), max_ticks=1)

    assert result.frames[1].facing == "W"


def test_target_left_condition() -> None:
    puzzle = parse_layout(("#####", "#Tb #", "#R  #", "#####"), id="target-left", name="Target left")
    ruleset = Ruleset(rules=(Rule(when="target_left", then="turn_left"),))

    result = run(puzzle, ruleset, max_ticks=1)

    assert result.frames[1].facing == "N"


def test_box_right_condition() -> None:
    puzzle = parse_layout(("####", "#R #", "#bT#", "####"), id="box-right", name="Box right")
    ruleset = Ruleset(rules=(Rule(when="box_right", then="turn_right"),))

    result = run(puzzle, ruleset, max_ticks=1)

    assert result.frames[1].facing == "S"


def test_wall_left_condition() -> None:
    ruleset = Ruleset(rules=(Rule(when="wall_left", then="wait"),))

    result = run(POC_PUZZLE, ruleset, max_ticks=1)

    assert result.frames[1].action == "wait"


def test_wall_right_condition() -> None:
    puzzle = parse_layout(("#####", "#  T#", "#R b#", "#####"), id="wall-right", name="Wall right")
    ruleset = Ruleset(rules=(Rule(when="wall_right", then="turn_right"),))

    result = run(puzzle, ruleset, max_ticks=1)

    assert result.frames[1].facing == "S"


def test_wall_behind_condition() -> None:
    ruleset = Ruleset(
        rules=(
            Rule(when="wall_behind", then="turn_around"),
            Rule(when="always", then="move"),
        )
    )
    open_behind = parse_layout(("#####", "#bRT#", "#####"), id="wall-behind", name="Wall behind")

    against_wall = run(POC_PUZZLE, ruleset, max_ticks=1)
    free_behind = run(open_behind, ruleset, max_ticks=1)

    assert against_wall.frames[1].facing == "W"
    assert free_behind.frames[1].robot == (3, 1)
    assert free_behind.frames[1].action == "move"


def test_box_on_target_condition() -> None:
    puzzle = parse_layout(("#######", "#R *bT#", "#######"), id="box-on-target", name="Box on target")
    ruleset = Ruleset(rules=(Rule(when="box_on_target", then="wait"),))

    result = run(puzzle, ruleset, max_ticks=1)

    assert result.frames[1].action == "wait"


def test_box_ahead_on_target_condition() -> None:
    puzzle = parse_layout(("########", "#R* bT #", "########"), id="box-ahead-target", name="Box ahead on target")
    ruleset = Ruleset(rules=(Rule(when="box_ahead_on_target", then="turn_left"),))

    result = run(puzzle, ruleset, max_ticks=1)

    assert result.frames[1].facing == "N"


def test_box_left_condition() -> None:
    puzzle = parse_layout(("#####", "#bT #", "#R  #", "#####"), id="box-left", name="Box left")
    ruleset = Ruleset(rules=(Rule(when="box_left", then="turn_left"),))

    result = run(puzzle, ruleset, max_ticks=1)

    assert result.frames[1].facing == "N"


def test_target_right_condition() -> None:
    puzzle = parse_layout(("#####", "#R  #", "#Tb #", "#####"), id="target-right", name="Target right")
    ruleset = Ruleset(rules=(Rule(when="target_right", then="turn_right"),))

    result = run(puzzle, ruleset, max_ticks=1)

    assert result.frames[1].facing == "S"


def test_target_behind_condition() -> None:
    puzzle = parse_layout(("#####", "#TRb#", "#####"), id="target-behind", name="Target behind")
    ruleset = Ruleset(rules=(Rule(when="target_behind", then="wait"),))

    result = run(puzzle, ruleset, max_ticks=1)

    assert result.frames[1].action == "wait"


def test_box_behind_condition() -> None:
    puzzle = parse_layout(("#####", "#bRT#", "#####"), id="box-behind", name="Box behind")
    ruleset = Ruleset(rules=(Rule(when="box_behind", then="wait"),))

    result = run(puzzle, ruleset, max_ticks=1)

    assert result.frames[1].action == "wait"


def test_blocked_move_keeps_the_robot_in_place() -> None:
    puzzle = parse_layout(POC_LAYOUT, id="facing-wall", name="Facing a wall", facing="N")

    result = run(puzzle, Ruleset(rules=(Rule(when="always", then="move"),)), max_ticks=1)

    assert result.frames[1].robot == (1, 1)
    assert result.frames[1].facing == "N"


def test_not_condition_inverts_the_atom() -> None:
    ruleset = Ruleset(
        rules=(
            Rule(when={"not": "wall_left"}, then="turn_left"),
            Rule(when="always", then="wait"),
        )
    )

    result = run(POC_PUZZLE, ruleset, max_ticks=1)

    assert result.frames[1].action == "wait"


def test_all_and_any_conditions_combine_clauses() -> None:
    matching = Ruleset(
        rules=(
            Rule(when={"all": ["wall_left", {"not": "box_ahead"}]}, then="turn_right"),
            Rule(when="always", then="wait"),
        )
    )
    other = Ruleset(
        rules=(
            Rule(when={"any": ["box_ahead", "wall_left"]}, then="turn_left"),
            Rule(when="always", then="wait"),
        )
    )

    assert run(POC_PUZZLE, matching, max_ticks=1).frames[1].action == "turn_right"
    assert run(POC_PUZZLE, other, max_ticks=1).frames[1].action == "turn_left"


def test_boxes_on_target_at_least_counts_placed_boxes() -> None:
    puzzle = parse_layout(("######", "#R*bT#", "######"), id="placed", name="Placed")
    one_placed = Ruleset(rules=(Rule(when={"boxes_on_target_at_least": 1}, then="wait"),))
    two_placed = Ruleset(
        rules=(
            Rule(when={"boxes_on_target_at_least": 2}, then="wait"),
            Rule(when="always", then="move"),
        )
    )
    negated_one = Ruleset(
        rules=(
            Rule(when={"not": {"boxes_on_target_at_least": 1}}, then="wait"),
            Rule(when="always", then="turn_left"),
        )
    )

    assert run(puzzle, one_placed, max_ticks=1).frames[1].action == "wait"
    assert run(puzzle, two_placed, max_ticks=1).frames[1].action == "move"
    assert run(puzzle, negated_one, max_ticks=1).frames[1].action == "turn_left"
