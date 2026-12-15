# Ruledriven Sokoban

A daily Sokoban puzzle where you do not move the robot: you write the rules it
obeys. This repository holds the POC. It proves that one ruleset can solve one
puzzle in a playable UI.

The rules are data, not code. A ruleset always gives the same run.

## What the POC does

- One fixed puzzle.
- An ordered ruleset: the robot applies the first matching rule on every tick.
- A deterministic engine. The same ruleset always gives the same run.
- A React UI to edit rules, play the run, or watch it tick by tick.

Rules look like this:

| Rule | Condition | Action |
|------|-----------|--------|
| 1 | a wall is ahead | turn right |
| 2 | always | move forward |

This "wall follower" ruleset walks the room clockwise and pushes the box onto
the target in 10 ticks. A move into a box pushes it, and also pushes a chain of
boxes when the cell after the last box is free. If that cell is blocked, nothing
moves. Change the order or remove a rule to see the robot fail.

Not in the POC: procedural generation, solver, database, accounts.

## Run with Docker

```sh
docker compose up --build
```

Open <http://127.0.0.1:8000>. The Dockerfile builds the UI, then serves it from the API.
Set `APP_PORT` to use another host port: `APP_PORT=8080 docker compose up --build`.

The image pins its base images by digest, installs the locked `requirements.lock`,
runs as the non-root user `app`, and declares a healthcheck on `/health`.

## Run in development

Backend:

```sh
python -m venv .venv
.venv/Scripts/pip install -e ".[dev]"   # Linux/macOS: .venv/bin/pip
.venv/Scripts/uvicorn ruledriven_sokoban.api.main:app --reload
```

Frontend (second terminal):

```sh
cd frontend
npm install
npm run dev
```

Open <http://127.0.0.1:5173>. Vite proxies `/api` to the backend.

## Tests

```sh
.venv/Scripts/pytest        # Linux/macOS: .venv/bin/pytest
cd frontend && npm run build
```

## API

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Service status |
| GET | `/api/puzzle` | The fixed POC puzzle |
| GET | `/api/ruleset/default` | The starter ruleset |
| GET | `/api/catalog` | Conditions and actions the UI can offer |
| POST | `/api/run` | Run a ruleset and return every frame |

`POST /api/run` body:

```json
{
  "ruleset": {
    "name": "Wall follower",
    "version": 1,
    "rules": [
      { "when": "wall_ahead", "then": "turn_right" },
      { "when": "always", "then": "move" }
    ]
  }
}
```

Conditions: `box_ahead`, `wall_ahead`, `target_ahead`, `always`.
Actions: `move`, `turn_right`, `turn_left`, `wait`.

`move` pushes a box or a chain of boxes ahead when the cell after the last box is free.

A run ends with `won`, `stuck` (no rule matches) or `limit` (tick budget).

## Layout

| Path | Content |
|------|---------|
| `src/ruledriven_sokoban/puzzle.py` | Fixed puzzle and ASCII map parser |
| `src/ruledriven_sokoban/ruleset.py` | Rule model, validation, starter rules |
| `src/ruledriven_sokoban/engine.py` | Deterministic engine |
| `src/ruledriven_sokoban/api/` | FastAPI app and built UI serving |
| `frontend/` | React + Vite + TypeScript |
| `requirements.lock` | Locked runtime dependencies for the image |
| `tests/` | Pytest tests |

## Next steps

1. Procedural generator and solver (VS).
2. Three calibrated difficulties and PostgreSQL (MVP).
3. Daily puzzle, CI/CD and deployment (V1).
