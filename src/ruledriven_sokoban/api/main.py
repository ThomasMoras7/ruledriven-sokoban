"""FastAPI application: daily puzzle, starter ruleset, run, and the built UI."""

from __future__ import annotations

import os
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Literal

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ruledriven_sokoban import __version__
from ruledriven_sokoban.daily import DailyStore, MemoryDailyStore, get_or_create
from ruledriven_sokoban.engine import MAX_TICKS, run
from ruledriven_sokoban.puzzle import POC_PUZZLE
from ruledriven_sokoban.ruleset import CATALOG, DEFAULT_RULESET, InvalidRuleset, Ruleset
from ruledriven_sokoban.store import PostgresDailyStore

app = FastAPI(title="Ruledriven Sokoban", version=__version__)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

Difficulty = Literal["easy", "medium", "hard"]
_store: DailyStore | None = None


def get_store() -> DailyStore:
    """Use PostgreSQL when DATABASE_URL is set, otherwise keep puzzles in memory."""
    global _store
    if _store is None:
        url = os.environ.get("DATABASE_URL")
        _store = PostgresDailyStore(url) if url else MemoryDailyStore()
    return _store


def _today() -> date:
    return datetime.now(timezone.utc).date()


class RuleIn(BaseModel):
    when: str | dict[str, Any]
    then: str


class RulesetIn(BaseModel):
    name: str = "Custom"
    version: int = 1
    rules: list[RuleIn] = Field(default_factory=list)


class RunIn(BaseModel):
    ruleset: RulesetIn
    max_ticks: int | None = Field(default=None, ge=1, le=MAX_TICKS)
    day: date | None = None
    difficulty: Difficulty | None = None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@app.get("/api/puzzle")
def get_puzzle() -> dict[str, Any]:
    """The fixed POC puzzle. The UI now uses the daily puzzle."""
    return POC_PUZZLE.to_dict()


@app.get("/api/daily/{difficulty}")
def get_daily(
    difficulty: Difficulty,
    day: date | None = None,
    store: DailyStore = Depends(get_store),
) -> dict[str, Any]:
    target = day or _today()
    try:
        puzzle = get_or_create(target, difficulty, store)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="The daily puzzle is unavailable.") from exc
    return {"day": target.isoformat(), "difficulty": difficulty, **puzzle.to_dict()}


@app.get("/api/ruleset/default")
def get_default_ruleset() -> dict[str, Any]:
    return DEFAULT_RULESET.to_dict()


@app.get("/api/catalog")
def get_catalog() -> dict[str, Any]:
    return CATALOG


@app.post("/api/run")
def run_ruleset(body: RunIn, store: DailyStore = Depends(get_store)) -> dict[str, Any]:
    try:
        ruleset = Ruleset.from_dict(body.ruleset.model_dump())
    except InvalidRuleset as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if body.day is not None and body.difficulty is None:
        raise HTTPException(status_code=422, detail="difficulty is required with day.")

    puzzle = POC_PUZZLE
    if body.difficulty is not None:
        target = body.day or _today()
        try:
            puzzle = get_or_create(target, body.difficulty, store)
        except Exception as exc:
            raise HTTPException(status_code=503, detail="The daily puzzle is unavailable.") from exc
    return run(puzzle, ruleset, max_ticks=body.max_ticks).to_dict()


# Editable installs find the UI in the repo. Docker and wheels set FRONTEND_DIST.
_frontend_dist = Path(
    os.environ.get("FRONTEND_DIST", Path(__file__).resolve().parents[3] / "frontend" / "dist")
)
if _frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=_frontend_dist, html=True), name="frontend")
