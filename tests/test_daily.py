from datetime import date

from ruledriven_sokoban.daily import MemoryDailyStore, get_or_create
from ruledriven_sokoban.puzzle import POC_PUZZLE, Puzzle

DAY = date(2026, 12, 15)


def test_memory_store_returns_the_same_puzzle() -> None:
    store = MemoryDailyStore()

    first = get_or_create(DAY, "easy", store)
    second = get_or_create(DAY, "easy", store)

    assert first is second


def test_stale_puzzle_without_solution_is_replaced() -> None:
    store = MemoryDailyStore()
    store.save(DAY, "easy", POC_PUZZLE)

    puzzle = get_or_create(DAY, "easy", store)

    assert puzzle != POC_PUZZLE
    assert puzzle.solution_ruleset is not None


def test_old_generator_version_is_replaced() -> None:
    store = MemoryDailyStore()
    current = get_or_create(DAY, "easy", MemoryDailyStore())
    stale = Puzzle.from_dict({**current.to_dict(), "id": "daily-2026-12-15-easy"})
    store.save(DAY, "easy", stale)

    puzzle = get_or_create(DAY, "easy", store)

    assert puzzle.id != stale.id
    assert puzzle.solution_ruleset is not None


def test_daily_puzzles_differ_by_day_and_difficulty() -> None:
    store = MemoryDailyStore()

    easy = get_or_create(DAY, "easy", store)
    medium = get_or_create(DAY, "medium", store)
    next_day = get_or_create(date(2026, 12, 16), "easy", store)

    assert easy.id != medium.id
    assert easy.id != next_day.id
