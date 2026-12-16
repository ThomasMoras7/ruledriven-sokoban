# Ruledriven Sokoban

A daily Sokoban puzzle where you do not move the robot directly: you write the
ordered rules it obeys. Each day has one deterministic puzzle per difficulty
(`easy`, `medium`, `hard`). Every generated puzzle comes with a verified
solution ruleset, and the run is fully reproducible.

## Quick start

Requires Docker Compose v2, or Python 3.12+ and Node.js 22+ for local
development.

```sh
docker compose up --build
```

Open <http://127.0.0.1:8000>. The stack runs FastAPI and PostgreSQL. The first
request for a daily puzzle generates, validates and stores it.

For local development (use `.venv/bin/` on Linux or macOS):

```sh
python -m venv .venv
.venv/Scripts/pip install -e ".[dev]"
.venv/Scripts/uvicorn ruledriven_sokoban.api.main:app --reload
```

```sh
cd frontend
npm ci
npm run dev
```

The backend listens on <http://127.0.0.1:8000>. The frontend listens on
<http://127.0.0.1:5173> and proxies `/api/*` to the backend. Without
`DATABASE_URL`, the API uses an in-memory store and loses daily puzzles on
restart.

## How it works

- On each tick, the engine evaluates the ordered rules and applies the action
  of the first rule whose condition holds: `move`, `turn_right`, `turn_left`,
  `turn_around` or `wait`.
- `move` pushes a contiguous chain of boxes when the cell after the chain is
  free. A blocked move consumes a tick.
- The puzzle is won when every target holds a box. A run ends with `won`,
  `stuck` (no rule matched) or `limit` (tick budget reached).
- Conditions are atomic (`box_ahead`, `wall_right`, `always`, ...) or composite
  (`all`, `any`, `not`, `boxes_on_target_at_least`).
- Every daily puzzle carries a `solution_ruleset`. The **Solution** button loads
  it; **Defaults** loads the starter wall follower, which loses on daily
  puzzles.

## Project layout

| Path | Content |
|------|---------|
| `src/ruledriven_sokoban/` | Engine, ruleset, generator, solver, daily store and FastAPI API |
| `frontend/` | React + Vite + TypeScript UI |
| `tests/` | Pytest unit and API tests |
| `Dockerfile`, `compose.yaml` | Multi-stage image and app + PostgreSQL stack |
| `docs/` | Local working documents, not tracked in git |

## Checks

```sh
.venv/Scripts/python -m pytest -q
cd frontend && npm run build
```

`docs/software-dev-document.md` describes how the product works. `AGENTS.md`
holds the project conventions for contributors and agents. Both are local
working documents and are not tracked in git.
