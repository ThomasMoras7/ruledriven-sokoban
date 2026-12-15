from ruledriven_sokoban.puzzle import POC_PUZZLE, Puzzle, parse_layout
from ruledriven_sokoban.solver import MOVES, solve


def _apply(puzzle: Puzzle, moves: list[str]) -> frozenset[tuple[int, int]]:
    robot = puzzle.robot
    boxes = set(puzzle.boxes)
    for move in moves:
        dx, dy = MOVES[move]
        ahead = (robot[0] + dx, robot[1] + dy)
        assert puzzle.walkable(ahead)
        if ahead in boxes:
            beyond = (ahead[0] + dx, ahead[1] + dy)
            assert puzzle.walkable(beyond)
            assert beyond not in boxes
            boxes.remove(ahead)
            boxes.add(beyond)
        robot = ahead
    return frozenset(boxes)


def test_solver_solves_the_poc_puzzle() -> None:
    moves = solve(POC_PUZZLE)

    assert moves is not None
    assert POC_PUZZLE.is_won(_apply(POC_PUZZLE, moves))


def test_solver_returns_no_moves_for_a_solved_puzzle() -> None:
    puzzle = parse_layout(("#####", "#R* #", "#####"), id="solved", name="Solved")

    assert solve(puzzle) == []


def test_solver_reports_an_unsolvable_puzzle() -> None:
    puzzle = parse_layout(("###", "#b#", "#R#", "#T#"), id="dead", name="Dead")

    assert solve(puzzle) is None
