from datetime import date

from ruledriven_sokoban.daily import MemoryDailyStore, get_or_create

DAY = date(2026, 12, 15)


def test_memory_store_returns_the_same_puzzle() -> None:
    store = MemoryDailyStore()

    first = get_or_create(DAY, "easy", store)
    second = get_or_create(DAY, "easy", store)

    assert first is second


def test_daily_puzzles_differ_by_day_and_difficulty() -> None:
    store = MemoryDailyStore()

    easy = get_or_create(DAY, "easy", store)
    medium = get_or_create(DAY, "medium", store)
    next_day = get_or_create(date(2026, 12, 16), "easy", store)

    assert easy.id != medium.id
    assert easy.id != next_day.id
