"""FastAPI application: puzzle, starter ruleset, run, and the built UI."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ruledriven_sokoban import __version__
from ruledriven_sokoban.engine import MAX_TICKS, run
from ruledriven_sokoban.puzzle import POC_PUZZLE
from ruledriven_sokoban.ruleset import CATALOG, DEFAULT_RULESET, InvalidRuleset, Ruleset

app = FastAPI(title="Ruledriven Sokoban", version=__version__)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class RuleIn(BaseModel):
    when: str
    then: str


class RulesetIn(BaseModel):
    name: str = "Custom"
    version: int = 1
    rules: list[RuleIn] = Field(default_factory=list)


class RunIn(BaseModel):
    ruleset: RulesetIn
    max_ticks: int | None = Field(default=None, ge=1, le=MAX_TICKS)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@app.get("/api/puzzle")
def get_puzzle() -> dict[str, Any]:
    return POC_PUZZLE.to_dict()


@app.get("/api/ruleset/default")
def get_default_ruleset() -> dict[str, Any]:
    return DEFAULT_RULESET.to_dict()


@app.get("/api/catalog")
def get_catalog() -> dict[str, Any]:
    return CATALOG


@app.post("/api/run")
def run_ruleset(body: RunIn) -> dict[str, Any]:
    try:
        ruleset = Ruleset.from_dict(body.ruleset.model_dump())
    except InvalidRuleset as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return run(POC_PUZZLE, ruleset, max_ticks=body.max_ticks).to_dict()


# Editable installs find the UI in the repo. Docker and wheels set FRONTEND_DIST.
_frontend_dist = Path(
    os.environ.get("FRONTEND_DIST", Path(__file__).resolve().parents[3] / "frontend" / "dist")
)
if _frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=_frontend_dist, html=True), name="frontend")
