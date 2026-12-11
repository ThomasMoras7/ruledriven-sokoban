# Ruledriven Sokoban

A daily Sokoban puzzle. You do not move the robot: you write the rules it obeys.

The rules are data, not code. A seed and a ruleset always give the same puzzle
and the same run.

## Layout

| Path | Content |
|------|---------|
| `src/ruledriven_sokoban/engine.py` | Deterministic engine (skeleton) |
| `src/ruledriven_sokoban/ruleset.py` | Ruleset model |
| `src/ruledriven_sokoban/api/` | FastAPI app |
| `frontend/` | React + Vite + TypeScript |
| `tests/` | Pytest tests |

## Run

Backend:

```sh
python -m venv .venv
.venv/Scripts/pip install -e ".[dev]"   # Linux/macOS: .venv/bin/pip
.venv/Scripts/uvicorn ruledriven_sokoban.api.main:app --reload
```

Frontend:

```sh
cd frontend
npm install
npm run dev
```

Tests:

```sh
.venv/Scripts/pytest
```

Full stack with PostgreSQL:

```sh
cp .env.example .env
docker compose up --build
```
