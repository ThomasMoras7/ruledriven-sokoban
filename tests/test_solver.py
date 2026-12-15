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
            chain = []
            cell = ahead
            while cell in boxes:
                chain.append(cell)
                cell = (cell[0] + dx, cell[1] + dy)
            assert puzzle.walkable(cell)
            boxes.difference_update(chain)
            boxes.update((box[0] + dx, box[1] + dy) for box in chain)
        robot = ahead
    return frozenset(boxes)


def test_solver_solves_the_poc_puzzle() -> None:
    moves = solve(POC_PUZZLE)

    assert moves is not None
    assert POC_PUZZLE.is_won(_apply(POC_PUZZLE, moves))


def test_solver_pushes_a_chain_of_boxes() -> None:
    puzzle = parse_layout(("#######", "#RbbTT#", "#######"), id="chain", name="Chain")

    moves = solve(puzzle)

    assert moves is not None
    assert puzzle.is_won(_apply(puzzle, moves))


def test_solver_returns_no_moves_for_a_solved_puzzle() -> None:
    puzzle = parse_layout(("#####", "#R* #", "#####"), id="solved", name="Solved")

    assert solve(puzzle) == []


def test_solver_reports_an_unsolvable_puzzle() -> None:
    puzzle = parse_layout(("###", "#b#", "#R#", "#T#"), id="dead", name="Dead")

    assert solve(puzzle) is None
