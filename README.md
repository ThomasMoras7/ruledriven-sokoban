# Ruledriven Sokoban

A daily Sokoban puzzle where you do not move the robot: you write the rules it
obeys. This repository holds the MVP. It proves the daily loop: one seeded
puzzle per difficulty, generated and checked, served by the API and stored in
PostgreSQL.

The rules are data, not code. A ruleset always gives the same run.

## What the MVP does

- A daily puzzle for `easy`, `medium` and `hard`, deterministic from the UTC date and the difficulty.
- A seeded generator. It builds an open room with one or two pillars from three layouts: a lane push, a perpendicular corner push, and a pillar turn that pushes a chain of boxes. Every puzzle comes with a solution ruleset.
- A breadth-first solver. It checks every generated puzzle and returns a shortest solution; it pushes chains like the engine.
- Three calibrated difficulties: 1 box on 7×7, 2 boxes on 8×8, 3 boxes on 9×9, with 1, 1 and 2 interior pillars.
- A solution ruleset for every daily puzzle. The API returns it, and the UI **Solution** button loads it.
- PostgreSQL stores each daily puzzle once. Without `DATABASE_URL`, the API keeps puzzles in memory for development.
- An ordered ruleset: the robot applies the first matching rule on every tick.
- A deterministic engine. The same ruleset always gives the same run.
- A React UI to choose the difficulty, edit rules, play the run, or watch it tick by tick.

Rules look like this:

| Rule | Condition | Action |
|------|-----------|--------|
| 1 | a wall is ahead | turn right |
| 2 | always | move forward |

This "wall follower" ruleset walks the room clockwise and pushes the box onto
the target in 10 ticks on the fixed POC puzzle. A move into a box pushes it, and
also pushes a chain of boxes when the cell after the last box is free. If that
cell is blocked, nothing moves. Change the order or remove a rule to see the
robot fail. The starter ruleset fails on every generated daily puzzle: it only
walks the edge of the open room, and a left-turn wall follower fails too. For a
daily puzzle, click **Solution** to load its ruleset. Easy turns toward a box
beside the lane (`box_right` or `box_left`) and pushes it; the pillar layout
turns at a pillar (`wall_ahead`) before pushing a chain. Medium and hard add
`box_ahead_on_target → turn_around` to move from one box column to the next,
and the corner layout pushes one box down then pushes the next box or chain
sideways. Daily solutions use 2 to 4 rules.

Not in the MVP: accounts, leaderboard, metrics, CI/CD, deployment.

## Run with Docker

```sh
docker compose up --build
```

Open <http://127.0.0.1:8000>. The stack starts the API and PostgreSQL. The API
waits for the database healthcheck. The first request for a daily puzzle
generates it and stores it.

Set `APP_PORT` to use another app port: `APP_PORT=8080 docker compose up --build`.
Set `DB_PORT` to use another database port. The database data stays in the
`db-data` volume; `docker compose down -v` removes it.

The image pins its base images by digest, installs the locked `requirements.lock`,
runs as the non-root user `app`, and declares a healthcheck on `/health`.

## Run in development

Backend:

```sh
python -m venv .venv
.venv/Scripts/pip install -e ".[dev]"   # Linux/macOS: .venv/bin/pip
.venv/Scripts/uvicorn ruledriven_sokoban.api.main:app --reload
```

Without `DATABASE_URL`, the API uses an in-memory store. To use PostgreSQL,
start the database and pass the URL:

```sh
docker compose up -d db
DATABASE_URL=postgresql://ruledriven:ruledriven@127.0.0.1:5432/ruledriven \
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

The suite generates a week of puzzles for all three difficulties, checks a
classic solution, runs each solution ruleset, and checks that both wall
followers fail and that the week uses several solution patterns. It uses the
in-memory store; the Docker stack covers PostgreSQL.

## API

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Service status |
| GET | `/api/daily/{difficulty}` | Daily puzzle and its solution; optional `day=YYYY-MM-DD` |
| GET | `/api/puzzle` | The fixed POC puzzle (legacy) |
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
  },
  "day": "2026-12-15",
  "difficulty": "easy"
}
```

`day` and `difficulty` are optional. Without them, the run uses the fixed POC
puzzle. With `difficulty`, the API loads or generates that daily puzzle; `day`
defaults to today in UTC. The daily response includes `solution_ruleset`.

Conditions: `box_ahead`, `target_ahead`, `wall_ahead`, `box_left`,
`target_left`, `wall_left`, `box_right`, `target_right`, `wall_right`,
`box_behind`, `target_behind`, `box_on_target`, `box_ahead_on_target`, `always`.
Actions: `move`, `turn_right`, `turn_left`, `turn_around`, `wait`.

`move` pushes a box or a chain of boxes ahead when the cell after the last box is free.

A run ends with `won`, `stuck` (no rule matches) or `limit` (tick budget).

## Layout

| Path | Content |
|------|---------|
| `src/ruledriven_sokoban/puzzle.py` | Puzzle data, ASCII map parser, fixed POC puzzle |
| `src/ruledriven_sokoban/generator.py` | Seeded open-room generator (three layouts), difficulty settings, solution rulesets |
| `src/ruledriven_sokoban/solver.py` | Breadth-first solver |
| `src/ruledriven_sokoban/daily.py` | Daily selection and the store contract |
| `src/ruledriven_sokoban/store.py` | PostgreSQL store |
| `src/ruledriven_sokoban/ruleset.py` | Rule model, validation, starter rules |
| `src/ruledriven_sokoban/engine.py` | Deterministic engine |
| `src/ruledriven_sokoban/api/` | FastAPI app and built UI serving |
| `frontend/` | React + Vite + TypeScript |
| `requirements.lock` | Locked runtime dependencies for the image |
| `tests/` | Pytest tests |

## Next steps

1. CI/CD: lint, tests and image build (V1).
2. Deployment (V1).
3. Accounts, leaderboard and metrics (V1).
