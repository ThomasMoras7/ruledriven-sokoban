# Ruledriven Sokoban

A daily Sokoban puzzle where you do not move the robot directly: you write the
ordered rules it obeys. Each day has one seeded puzzle for each difficulty.
Every generated puzzle comes with a verified solution ruleset and is stored in
PostgreSQL.

The rules are data, not code. The engine is deterministic: one puzzle and one
ruleset always give the same run. The product behavior is described in
`docs/software-dev-document.md`, a local working document that is not tracked in
git; this README is the developer handover guide.

## Contents

1. [Quick start](#quick-start)
2. [How the product behaves](#how-the-product-behaves)
3. [Architecture](#architecture)
4. [Repository map](#repository-map)
5. [Domain model and data formats](#domain-model-and-data-formats)
6. [Engine](#engine)
7. [Generator (version 5)](#generator-version-5)
8. [Solver](#solver)
9. [Daily puzzle lifecycle and storage](#daily-puzzle-lifecycle-and-storage)
10. [API reference](#api-reference)
11. [Frontend](#frontend)
12. [Tests and checks](#tests-and-checks)
13. [Extending the project](#extending-the-project)
14. [Troubleshooting](#troubleshooting)
15. [Development workflow](#development-workflow)
16. [Known limitations and next steps](#known-limitations-and-next-steps)

## Quick start

### Prerequisites

- Docker path: Docker Engine or Docker Desktop with Compose v2.
- Local path: Python 3.12+, Node.js 22+ and npm.
- Optional database path: the PostgreSQL service from `compose.yaml`.

### Run the full stack with Docker

```sh
docker compose up --build
```

Open <http://127.0.0.1:8000>. The stack contains:

- `app`: FastAPI, the built React UI, the generator, the solver and the engine.
- `db`: PostgreSQL 16, with a healthcheck and the `db-data` volume.

The API waits for PostgreSQL to become healthy. The first request for a daily
puzzle generates, validates and stores it. Later requests read the same row.

Useful variants:

```sh
docker compose up -d --build          # detached
docker compose logs -f app            # follow API logs
docker compose ps                     # container and health status
APP_PORT=8080 docker compose up --build
DB_PORT=5433 docker compose up -d db
docker compose down                   # keep the database volume
docker compose down -v                # delete the database volume
```

`APP_PORT` changes the host port of the UI/API. `DB_PORT` changes the host port
of PostgreSQL. Both bind to `127.0.0.1` only. The compose credentials
(`ruledriven`/`ruledriven`) are for local development, not production.

The image is built in two stages: Node builds `frontend/dist`, then Python
installs `requirements.lock` and serves the source and the built UI. Base images
are pinned by multi-architecture digest in `Dockerfile` and `compose.yaml`. The
runtime container runs as the non-root user `app` (uid 10001) and has a
healthcheck on `/health`, which checks `/health` from inside the container every
30 seconds.

### Run the backend locally

```sh
python -m venv .venv
.venv/Scripts/pip install -e ".[dev]"      # Linux/macOS: .venv/bin/pip
.venv/Scripts/uvicorn ruledriven_sokoban.api.main:app --reload
```

Without `DATABASE_URL`, the API uses an in-memory store. It is enough to try
the API and run the tests, but the daily puzzles are lost on restart.

To use PostgreSQL from the compose stack:

```sh
docker compose up -d db
DATABASE_URL=postgresql://ruledriven:ruledriven@127.0.0.1:5432/ruledriven \
  .venv/Scripts/uvicorn ruledriven_sokoban.api.main:app --reload
```

The backend listens on <http://127.0.0.1:8000>. In editable development, the
API serves `frontend/dist` if that folder exists. Build the frontend at least
once, or use the Vite development server below.

### Run the frontend locally

```sh
cd frontend
npm ci                                   # or npm install when changing deps
npm run dev
```

Open <http://127.0.0.1:5173>. Vite proxies `/api/*` to
`http://127.0.0.1:8000` (see `frontend/vite.config.ts`). Start the backend
first. The Vite proxy does not forward `/health`.

To serve the production build from FastAPI, run `npm run build` in `frontend/`
and restart the backend so it finds `frontend/dist`.

### Environment variables

| Variable | Used by | Default | Meaning |
|----------|---------|---------|---------|
| `DATABASE_URL` | API process | unset | PostgreSQL URL. When unset, the API uses `MemoryDailyStore`. |
| `FRONTEND_DIST` | API process | `<repo>/frontend/dist` | Folder served at `/` when it exists. The Docker image sets `/app/frontend/dist`. |
| `APP_PORT` | `compose.yaml` | `8000` | Host port mapped to container port 8000. |
| `DB_PORT` | `compose.yaml` | `5432` | Host port mapped to container port 5432. |

The database URL in compose is
`postgresql://ruledriven:ruledriven@db:5432/ruledriven`.

## How the product behaves

- There are three difficulties: `easy`, `medium` and `hard`.
- One puzzle per day and difficulty comes from the UTC date and the difficulty.
  It is deterministic: every user gets the same puzzle on the same day.
- The player edits an ordered list of rules. On each tick, the first rule whose
  condition holds applies its action.
- Actions are `move`, `turn_right`, `turn_left`, `turn_around` and `wait`.
- `move` pushes a box, or a contiguous chain of boxes, when the cell after the
  last box is walkable and free. A blocked move does nothing but consumes a
  tick.
- The puzzle is won when every target holds a box. A run ends with `won`,
  `stuck` (no rule matched) or `limit` (tick budget).
- Every daily puzzle carries a `solution_ruleset`; the UI **Solution** button
  loads it. `Defaults` loads the starter wall follower, which loses on daily
  puzzles.

Example starter ruleset:

| Rule | When | Then |
|------|------|------|
| 1 | a wall is ahead | turn right |
| 2 | always | move forward (pushes boxes) |

It solves the fixed POC puzzle in 10 ticks. On generated daily rooms it walks
the border until the tick limit, so the player must adapt the rules.

## Architecture

```text
frontend/ (React + Vite + TypeScript)
   |
   | fetch JSON (/api/*)
   v
FastAPI (src/ruledriven_sokoban/api/main.py)
   |-- GET  /api/daily/{difficulty} --> daily.py --> store.py --> PostgreSQL
   |                                      |             or MemoryDailyStore
   |                                      +--> generator.py
   |                                             |--> engine.py + ruleset.py
   |                                             |--> solver.py
   |                                             +--> puzzle.py
   |-- POST /api/run ----------------> engine.py + ruleset.py + puzzle.py
   |-- GET  /api/catalog ------------> ruleset.py
   +-- / (StaticFiles) ---------------> frontend/dist
```

Design rules:

- `puzzle.py` holds immutable puzzle data and parsing only.
- `ruleset.py` holds the rule vocabulary, validation, catalog and starter rules.
- `engine.py` has no puzzle-specific behavior: it evaluates conditions and
  applies actions from the ruleset.
- `generator.py` builds deterministic blueprints, adds walls, and accepts a
  puzzle only after the engine and the solver verify it.
- `daily.py` owns the daily selection rule and the storage protocol.
- `store.py` is the PostgreSQL implementation of that protocol.
- The frontend only talks to the API. It does not run rules locally.

## Repository map

| Path | Responsibility |
|------|----------------|
| `src/ruledriven_sokoban/puzzle.py` | `Puzzle`, `from_dict`/`to_dict`, ASCII parser, `POC_PUZZLE` |
| `src/ruledriven_sokoban/ruleset.py` | `Condition`, `Rule`, `Ruleset`, validation, `CATALOG`, `DEFAULT_RULESET`, `LEFT_WALL_FOLLOWER` |
| `src/ruledriven_sokoban/engine.py` | `run`, condition evaluation, actions, `push_chain`, `Frame`, `RunResult` |
| `src/ruledriven_sokoban/solver.py` | Breadth-first Sokoban solver, deadlock pruning, `SolverLimit` |
| `src/ruledriven_sokoban/generator.py` | Difficulty settings, five archetypes, seeded generator, reflection, validation |
| `src/ruledriven_sokoban/daily.py` | `DailyStore` protocol, `MemoryDailyStore`, `get_or_create` |
| `src/ruledriven_sokoban/store.py` | `PostgresDailyStore`, lazy schema creation, upsert |
| `src/ruledriven_sokoban/api/main.py` | FastAPI routes, Pydantic shapes, error mapping, static UI serving |
| `frontend/src/App.tsx` | Page state, daily loading, difficulty switch, playback loop |
| `frontend/src/api.ts` | Fetch wrappers and error detail extraction |
| `frontend/src/types.ts` | TypeScript mirror of API payloads and composite conditions |
| `frontend/src/components/Board.tsx` | Grid rendering from puzzle + frame |
| `frontend/src/components/RulesEditor.tsx` | Rule list and composite condition editor |
| `frontend/src/App.css` | Dark theme, responsive layout, rule editor styles |
| `tests/` | Pytest unit and API tests (70 tests currently) |
| `Dockerfile` | Multi-stage Node build and non-root Python runtime |
| `compose.yaml` | App + PostgreSQL services, healthcheck, volume, port mappings |
| `.dockerignore`, `.gitignore` | Build context exclusions and ignored local/generated files |
| `requirements.lock` | Locked runtime dependencies for Linux / Python 3.12 |
| `pyproject.toml` | Package metadata, direct dependencies, pytest settings |

Local-only working documents live in `docs/` and are gitignored:
`software-dev-document.md` (product behavior), `DECISIONS.md`,
`LEARNINGS.md`, feedback files and review screenshots. `AGENTS.md` is also
local-only.

## Domain model and data formats

### Coordinates and directions

Cells are integer tuples `[x, y]` with the origin at the top-left corner. `x`
grows to the right and `y` grows down. Facings are `N`, `E`, `S`, `W` with
deltas `(0,-1)`, `(1,0)`, `(0,1)`, `(-1,0)`. "Ahead, left, right, behind" are
relative to the current facing. A wall means a cell outside the grid or in
`puzzle.walls`.

### ASCII maps

`parse_layout` reads rows with `#` wall, `R` robot, `b` box, `T` target, `*`
box on target and space floor. It requires one robot, at least one box and one
target, equal box/target counts and equal row lengths. `POC_PUZZLE` is the
legacy fixed puzzle used by `/api/puzzle` and the starter example.

### Puzzle JSON

```json
{
  "id": "daily-v5-2026-12-16-easy",
  "name": "Daily easy",
  "width": 7,
  "height": 7,
  "walls": [[0, 0], [1, 0]],
  "boxes": [[3, 2]],
  "targets": [[3, 4]],
  "robot": [1, 1],
  "facing": "E",
  "max_ticks": 200,
  "solution_ruleset": { "name": "Solution", "version": 1, "rules": [] }
}
```

`walls`, `boxes` and `targets` are lists of `[x, y]` cells. `solution_ruleset`
is optional in the model but always present on daily puzzles. `Puzzle.from_dict`
accepts the same shape and raises `ValueError` for invalid data.

### Ruleset JSON

```json
{
  "name": "Custom",
  "version": 1,
  "rules": [
    { "when": "wall_ahead", "then": "turn_right" },
    { "when": "always", "then": "move" }
  ]
}
```

`Ruleset` holds at most 20 rules; a rule needs `when` and `then`. The first
matching rule in order wins on each tick. An empty ruleset is valid and stops
immediately with `stuck` unless the puzzle is already solved.

### Condition grammar

Atomic conditions (strings):

| Family | Values |
|--------|--------|
| Box relative to facing | `box_ahead`, `box_left`, `box_right`, `box_behind` |
| Target relative to facing | `target_ahead`, `target_left`, `target_right`, `target_behind` |
| Wall relative to facing | `wall_ahead`, `wall_left`, `wall_right` (there is no `wall_behind`) |
| Board state | `box_on_target` (anywhere), `box_ahead_on_target`, `always` |

`box_on_target` is true when any box sits on any target; `box_ahead_on_target`
is true when the cell ahead holds a box and is a target. `always` is true.

Composite conditions are flat objects:

```json
{ "boxes_on_target_at_least": 2 }
{ "not": "wall_ahead" }
{ "not": { "boxes_on_target_at_least": 1 } }
{ "all": ["box_right", { "not": "box_on_target" }] }
{ "any": ["wall_ahead", { "not": "boxes_on_target_at_least": 1 }] }
```

Rules:

- `{"boxes_on_target_at_least": n}` needs a positive integer `n`; booleans are
  rejected. `n` is the number of boxes currently on targets.
- `{"not": leaf}` inverts an atom or a count condition. It does not wrap a
  group.
- `{"all": [clauses]}` / `{"any": [clauses]}` take a non-empty list of 1 to 4
  clauses. A clause is an atom, a count condition, or `{"not": leaf}`.
- Groups do not nest. Unknown keys, unknown atoms and invalid counts raise
  `InvalidRuleset`.
- Legacy atomic strings stay valid, so existing rulesets need no migration.

Actions: `move`, `turn_right`, `turn_left`, `turn_around`, `wait`.

### Catalog

`GET /api/catalog` is the single source for the UI controls:

- `conditions`: the 14 atomic conditions with display labels (legacy list).
- `condition_subjects`: `{value, label, kind, directions?}` entries. `kind` is
  `direction`, `atomic` or `count`. Directional subjects list only allowed
  directions (`box`/`target`: all four; `wall`: ahead/left/right).
- `condition_directions`: display labels for the four directions.
- `condition_counts`: counts offered by the UI (`1`, `2`, `3`). The backend
  accepts any positive integer if a stored ruleset uses another count.
- `max_condition_clauses`: `4`, used by the editor and validation.
- `actions`: action values and labels.
- `max_rules`: `20`.

### Run result

`POST /api/run` returns:

```json
{
  "status": "won",
  "ticks": 10,
  "message": "Solved in 10 ticks.",
  "frames": [
    { "tick": 0, "robot": [1, 1], "facing": "E", "boxes": [[7, 4]], "rule_index": null, "action": null }
  ]
}
```

`status` is `won`, `stuck` or `limit`. `frames[0]` is the initial state with
`rule_index`/`action` null. Each later frame records the robot, facing, sorted
boxes, the zero-based index of the rule that matched and the action played.
`ticks` equals the last frame tick.

## Engine

`engine.run(puzzle, ruleset, max_ticks=None)`:

1. The budget is `min(max_ticks or puzzle.max_ticks, MAX_TICKS)`. `MAX_TICKS` is
   2000; generated and POC puzzles set `puzzle.max_ticks = 200`. In practice a
   request cannot extend a 200-tick puzzle above 200. A budget below 1 raises
   `ValueError`.
2. The initial state is checked for a win before any tick. A solved puzzle
   returns `won` at tick 0 with one frame.
3. For each tick, `_first_match` scans rules in order. No match returns `stuck`.
   `rule_index` is the matched rule index.
4. `_apply` runs the action:
   - turns update facing only;
   - `wait` changes nothing;
   - `move` walks to the cell ahead when free and walkable;
   - `move` into a box pushes the contiguous chain starting ahead by one cell
     when the cell after the last box is walkable and free;
   - a blocked move consumes the tick and changes neither robot nor boxes;
   - robot position and facing after a successful push are the old box cell and
     the old facing.
5. After each action the win check runs. The run stops with `won`, `stuck` or
   `limit`.

Exact messages: `Solved before the first tick.`, `Solved in N tick(s).`,
`No rule matches. The robot stops.`, `Stopped after N ticks without a win.`.
`push_chain` is shared by the engine and the solver so both push chains the
same way. `Frame.boxes` is sorted before being exposed to keep JSON stable.

## Generator (version 5)

`generate(day, difficulty)` is deterministic. The seed is
`v5:{YYYY-MM-DD}:{difficulty}:{attempt}` for attempts 0..39, with
`GENERATOR_VERSION = 5`. The puzzle id is
`daily-v5-{YYYY-MM-DD}-{difficulty}`. Up to 40 attempts are tried; a failure
raises `RuntimeError`.

### Difficulty settings

| Difficulty | Size | Boxes | Interior pillars | Push distance | Min optimal moves | Archetypes |
|------------|------|-------|------------------|---------------|-------------------|------------|
| `easy` | 7×7 | 1 | 1 | 2 | 4 | `lane`, `pillar` |
| `medium` | 8×8 | 2 | 2 | 3 | 8 | `lane`, `corner`, `shuttle` |
| `hard` | 9×9 | 3 | 4 | 3 | 12 | `shuttle`, `zigzag` |

Box counts did not increase compared with earlier versions. Difficulty comes
from board size, pillars, push distance, archetype rules and the minimum
optimal length enforced by the solver.

### Archetypes

All blueprints are built in a canonical orientation, then reflected vertically
with probability 1/2. The solution ruleset is part of the blueprint.

- `lane`: robot `(1,1)` facing east; boxes on row 2 at non-adjacent columns
  (spacing ≥ 2); targets `push_distance` cells below. With one box:
  `box_right → turn_right`, `always → move`. With several boxes:
  `box_ahead_on_target → turn_around`,
  `{"any": ["box_right", "wall_ahead"]} → turn_right`, `always → move`.
- `pillar`: robot `(1,1)` facing east; one functional pillar at `(column+1, 1)`;
  boxes on row 2 immediately right of the pillar; targets shifted down by
  `push_distance`. Rules: `box_left → turn_left`, `wall_ahead → turn_right`,
  `always → move`. The functional pillar counts toward the difficulty total.
- `corner` (medium): robot `(1,1)` facing east; first box pushed down onto its
  target, then the other box or chain pushed east on the way back. Rules use
  `box_ahead_on_target → turn_around` and two `all` rules on `box_right` split
  by `{"not": {"boxes_on_target_at_least": 1}}` vs
  `{"boxes_on_target_at_least": 1}`, then `always → move`.
- `shuttle`: robot `(x0, 1)` facing north; boxes on row 2 split across columns
  left and right of the start, spaced at least two cells apart; targets shifted
  down. Rules: `box_ahead_on_target → turn_around`,
  `{"all": ["wall_ahead", {"not": {"boxes_on_target_at_least": 1}}]} → turn_right`,
  `{"any": ["box_left", "wall_ahead"]} → turn_left`, `box_right → turn_right`,
  `always → move`.
- `zigzag` (hard): robot `(x0, 1)` facing north; boxes on row 2 in three
  columns (one left, two right, spaced at least two cells); targets shifted
  down. Rules: `box_ahead_on_target → turn_around`,
  `{"all": ["wall_ahead", {"boxes_on_target_at_least": 2}]} → turn_right`,
  `{"all": ["wall_ahead", {"not": {"boxes_on_target_at_least": 1}}]} → turn_right`,
  `{"any": ["box_left", "wall_ahead"]} → turn_left`, `box_right → turn_right`,
  `always → move`.

### Attempt pipeline

For each attempt:

1. Pick an archetype at random and build its blueprint.
2. Check required condition features. `medium` must use at least one composite
   feature (`all`, `any`, `not` or count). `hard` must use all four:
   `all`, `any`, `not` and `boxes_on_target_at_least`.
3. Add the border and run the blueprint solution with the engine; reject unless
   the solution wins.
4. Add the remaining interior pillars (target total minus blueprint pillars).
   Pillars are sampled only from cells outside the robot/boxes/targets and
   outside every frame visited by the solution, so they cannot break it.
5. Re-run the final solution and both wall followers (`DEFAULT_RULESET` and
   `LEFT_WALL_FOLLOWER`). Reject if the solution does not win or any wall
   follower wins.
6. Run the BFS solver. Reject on `SolverLimit`, no solution, or a shortest
   solution shorter than `min_solution`.

### Reflection

`_reflect_y` maps `(x, y)` to `(x, height - 1 - y)`, swaps `N`/`S` (east/west
stay), swaps `turn_left`/`turn_right`, and mirrors left/right conditions
recursively through `all`, `any` and `not` (`box_*`, `target_*`, `wall_*`).
Counts and other atoms stay unchanged. When adding a directional atom, also
add its mirror in `_MIRROR_CONDITION`; otherwise one of the two orientations
will fail validation.

### Measured baseline

A sweep of 730 days × 3 difficulties (2,190 puzzles) runs with zero failures:
every solution wins, both wall followers lose, and the solver always finds a
solution. Measured on the development machine:

| Difficulty | Optimal moves range (avg) | Solution ticks range | Distinct rule patterns |
|------------|---------------------------|----------------------|------------------------|
| `easy` | 4–5 (4.2) | 5–6 | 4 |
| `medium` | 8–16 (11.8) | 11–23 | 6 |
| `hard` | 20–24 (21.7) | 28–36 | 4 |

The full sweep takes about 190 seconds on the development machine; normal
tests only cover one week. Changing archetypes, rules or difficulty settings
changes generated puzzles. Bump `GENERATOR_VERSION` whenever generated outputs
change (and update `puzzle_id` tests) so stored daily rows are regenerated.

## Solver

`solver.solve(puzzle, max_states=250_000)` is a breadth-first search over states
`(robot, frozenset(boxes))`. From each state it tries the four robot moves:
walking to a walkable empty cell, or pushing a chain with `push_chain` when the
cell after the chain is walkable. States in which a box sits in a non-target
corner are pruned by `_deadlocked`. The first winning state gives a shortest
move sequence; an exhausted queue returns `None`; reaching `max_states` raises
`SolverLimit`. It is used by the generator and tests, never by `/api/run`.

The deadlock test is only the corner case; it is not a complete Sokoban
deadlock detector. On larger or denser puzzles, raise `max_states` or improve
the pruning deliberately and measure generation time.

## Daily puzzle lifecycle and storage

`daily.get_or_create(day, difficulty, store)`:

1. Reject unknown difficulties.
2. Read `(day, difficulty)` from the store.
3. Regenerate and save when the row is missing, has no `solution_ruleset`, or
   its `id` differs from the current `puzzle_id(day, difficulty)`.
4. Otherwise return the stored puzzle.

`MemoryDailyStore` keeps a dict and is used in tests and when `DATABASE_URL` is
unset. `PostgresDailyStore` uses the `DailyStore` protocol (`get`/`save`):

```sql
CREATE TABLE IF NOT EXISTS daily_puzzles (
    day DATE NOT NULL,
    difficulty TEXT NOT NULL,
    puzzle JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (day, difficulty)
);
```

`save` upserts with `ON CONFLICT (day, difficulty) DO UPDATE SET puzzle =
EXCLUDED.puzzle`. The schema is created lazily on first use; there is no
migration tool yet. One connection is opened per operation.

Version rule: the id includes `GENERATOR_VERSION`. Bumping the generator
version makes old rows stale, so the next request regenerates and upserts them.
To inspect rows:

```sh
docker compose exec -T db psql -U ruledriven -d ruledriven \
  -c "SELECT day, difficulty, puzzle->>'id' AS id FROM daily_puzzles ORDER BY day DESC, difficulty;"
```

If a stored puzzle becomes unreadable after a model change, either migrate it
in SQL or delete the affected rows / volume. In production, add a real
migration instead of relying on `CREATE TABLE IF NOT EXISTS`.

## API reference

Base URL in Docker and local backend: `http://127.0.0.1:8000`.

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/health` | `{"status":"ok","version":"0.1.0"}` |
| `GET` | `/api/daily/{difficulty}` | Daily puzzle + `day`, `difficulty`; optional `?day=YYYY-MM-DD` |
| `GET` | `/api/puzzle` | Fixed legacy `POC_PUZZLE` |
| `GET` | `/api/ruleset/default` | Starter wall-follower ruleset |
| `GET` | `/api/catalog` | UI catalog (subjects, directions, counts, clause limit, actions) |
| `POST` | `/api/run` | Run a ruleset on the POC puzzle or a daily puzzle |
| `GET` | `/` | Built UI when `frontend/dist` or `FRONTEND_DIST` exists |

### `GET /api/daily/{difficulty}`

`difficulty` is `easy`, `medium` or `hard`. Without `day`, the API uses today's
UTC date. The response merges `day` and `difficulty` with the `Puzzle` JSON,
including `solution_ruleset`. Unknown difficulty is a 422; generator or store
failure returns 503 `{"detail":"The daily puzzle is unavailable."}`.

### `POST /api/run`

```json
{
  "ruleset": {
    "name": "Composite",
    "version": 1,
    "rules": [
      {
        "when": { "all": ["box_right", { "not": { "boxes_on_target_at_least": 1 } }] },
        "then": "turn_right"
      },
      { "when": "always", "then": "move" }
    ]
  },
  "max_ticks": 200,
  "day": "2026-12-16",
  "difficulty": "medium"
}
```

- `ruleset` is required.
- `max_ticks` is optional, between 1 and 2000 (the effective limit is still
  capped by `puzzle.max_ticks`, normally 200).
- Without `difficulty` (and without `day`), the run uses `POC_PUZZLE`.
- `difficulty` alone uses today's UTC daily puzzle.
- `day` requires `difficulty`; otherwise 422 `difficulty is required with day.`
- Unknown difficulty is a 422 Pydantic error.

Validation has two layers. Pydantic checks the request shape and returns 422
with a list `detail`. `Ruleset.from_dict` checks the vocabulary and returns 422
with a string `detail` such as `Unknown condition 'x'. Use one of: ...`,
`Unknown action 'x'. ...`, or `'all' holds at most 4 conditions.` The frontend
`readJson` reads either a string detail or the first `msg` of a Pydantic list.

CORS allows `http://localhost:5173` and `http://127.0.0.1:5173`. Static UI
mounting happens after the API routes, so `/api/*` and `/health` win over `/`.

## Frontend

Stack: React 19, TypeScript (strict), Vite 6. `npm run build` runs
`tsc --noEmit && vite build`.

- `App.tsx` loads `easy` daily puzzle, starter ruleset and catalog in parallel
  on mount. It stores `puzzle`, `catalog`, `starterRules`, `rules`, `result`,
  `frameIndex`, `playing`, `difficulty`, `loading`, `error`.
- `changeDifficulty` fetches the new daily puzzle and resets `rules` to the
  starter ruleset, clearing the previous run. This avoids keeping an old
  solution ruleset for a new puzzle.
- `playFromStart` posts the current ruleset with `day` and `difficulty`, then
  plays frames at `TICK_DELAY_MS = 320`. `Step` either fetches the run and
  jumps to frame 1 or advances one frame. `Reset` clears the run.
- Any rule edit clears the run, frame index, playing state and error.
- `RulesEditor.tsx` renders the ordered rule list with move up/down, remove and
  `+ Add a rule` controls. Rule condition editing works as follows:
  - The `When` mode is `Single`, `All (AND)` or `Any (OR)`. `Single` is disabled
    while a group has more than one clause, so switching mode cannot silently
    drop clauses.
  - Each clause has a subject select, then a direction select or count select
    filtered by the catalog, plus a `NOT` checkbox. Groups also show a remove
    button per clause and `+ Add condition` up to `catalog.max_condition_clauses`.
  - Changing the subject to a directional subject filters allowed directions and
    coerces an invalid direction to the first allowed one. Adding a condition
    clones the first clause without `NOT`.
- `Board.tsx` draws every cell from `puzzle`, applies the current `frame` when
  present, draws targets, boxes (highlighted on target) and the robot arrow
  from `facing`.
- UI copy is intentionally limited to control labels and result messages.
  Do not add taglines or explanatory sentences to the interface.
- CSS uses a dark palette, CSS custom properties and a single media query at
  860px that stacks the board and rules panels.

## Tests and checks

```sh
.venv/Scripts/pytest -q                 # Linux/macOS: .venv/bin/pytest -q
cd frontend && npm run build            # TypeScript check + production build
```

The Python suite has 70 tests and uses the in-memory daily store; no network is
required. Current coverage:

| File | What it checks |
|------|----------------|
| `tests/test_puzzle.py` | POC round-trip/content, ASCII layout errors |
| `tests/test_ruleset.py` | JSON round-trip, atom/action validation, rule limit, composite validation, catalog subject × direction validity |
| `tests/test_engine.py` | Starter win in 10 ticks, rule priority, determinism, atomic box/target/wall/state condition families, turns/wait/move, chain push and blocked cases, composite conditions and counts, pre-solved puzzle |
| `tests/test_solver.py` | POC and chain solving, solved puzzle `[]`, unsolvable puzzle `None` |
| `tests/test_daily.py` | Memory store, stale/old generator replacement, daily differences |
| `tests/test_generator.py` | Determinism, shapes and pillars, one-week solvability, minimum optimal lengths, wall followers losing, composite feature requirements, difficulty averages, round-trip |
| `tests/test_api.py` | Health, POC, catalog shape, every catalog direction pair through `/api/run`, starter win, 422 errors, daily determinism, daily solution win, validation rules |

Useful manual probes:

```sh
curl -s http://127.0.0.1:8000/health
curl -s http://127.0.0.1:8000/api/catalog
curl -s "http://127.0.0.1:8000/api/daily/hard?day=2026-12-16"
```

To check a single generated puzzle from Python:

```sh
.venv/Scripts/python -c "from datetime import date; from ruledriven_sokoban.generator import generate; from ruledriven_sokoban.engine import run; p=generate(date(2026,12,16),'hard'); print(p.id, run(p,p.solution_ruleset).status, run(p,p.solution_ruleset).ticks)"
```

After changing the generator or puzzle model, also check several days for all
three difficulties (and ideally all 730 days × 3 when changing calibration):
`test_generator.py` is the quick one-week gate. After a UI or API change, run
the Docker stack and check `/health`, the three daily endpoints, a composite
solution run and the **Solution** + **Play** flow for medium or hard.

## Extending the project

### Add a condition

1. Add its value and label to `CONDITION_LABELS` in `ruleset.py` (it joins
   `CONDITIONS` automatically).
2. Evaluate it in `engine._condition_holds` relative to `facing`, boxes,
   targets and `puzzle.walkable`.
3. If the UI must offer it, add/update a subject in `CONDITION_SUBJECTS` with
   the right `kind` and `directions`, and keep `CATALOG` and the UI codec in
   `RulesEditor.tsx` consistent.
4. If the atom is directional and can appear in a blueprint solution, add its
   mirror to `_MIRROR_CONDITION` in `generator.py`.
5. Add tests in `test_engine.py`, `test_ruleset.py` (validation/catalog pairs)
   and, if it affects generation, `test_generator.py`. Update README/SDD and
   bump `GENERATOR_VERSION` if generated solutions change.

### Add an action

1. Add its value to `ACTION_LABELS` in `ruleset.py`.
2. Apply it in `engine._apply` and return the new `(robot, facing, boxes)`.
3. The UI action select is generated from `/api/catalog`; no frontend enum is
   hardcoded.
4. Add engine and API tests.

### Tune a difficulty or add an archetype

1. Change `DIFFICULTIES`/`ARCHETYPES` and/or add a blueprint builder in
   `generator.py` returning a `Blueprint` with a verified `Ruleset`.
2. Respect the bounds used by the blueprint (walls, targets, spacing ≥ 2 between
   box columns) and make the solution pass in both vertical orientations.
3. If you introduce a composite condition in a solution, update the feature
   requirements (medium non-empty, hard all four) and the mirror helper.
4. Bump `GENERATOR_VERSION` so stored daily rows regenerate; update expected
   test assertions if ids or thresholds change.
5. Re-measure the 730-day sweep before publishing new calibration claims.

### Change the API or database

- Edit the Pydantic models in `api/main.py`, then `Ruleset.from_dict`/engine
  validation as needed. Keep 422 details readable; the UI displays string
  details and the first Pydantic `msg`.
- `Puzzle.to_dict`/`Puzzle.from_dict` are the JSON contract for `/api/daily`,
  `/api/run` and PostgreSQL. Keep both directions in sync and test round-trip.
- There is no migration framework yet. If the `daily_puzzles` JSON shape
  changes in a breaking way, handle existing rows explicitly or delete them;
  `CREATE TABLE IF NOT EXISTS` will not alter an existing table.

### Dependencies and Docker images

- Python direct pins live in `pyproject.toml`; the runtime image installs the
  Linux/Python 3.12 closure in `requirements.lock` (16 packages). Do not copy a
  Windows-only freeze into it. After updating a runtime pin in `pyproject.toml`,
  regenerate the lock in a Linux Python 3.12 container from the repo root:

  ```sh
  docker run --rm -v "$PWD":/work -w /work python:3.12.16-slim-bookworm sh -c '
    python -m venv /tmp/lockenv &&
    /tmp/lockenv/bin/pip install --no-cache-dir "fastapi==0.167.0" "uvicorn==0.56.0" "psycopg[binary]==3.3.10" &&
    /tmp/lockenv/bin/pip freeze > requirements.lock
  '
  ```

  Keep the three quoted pins in sync with `pyproject.toml`, review the lock diff
  and rebuild the image. On Windows, run this from Git Bash or WSL.
- Frontend dependencies live in `frontend/package.json` and
  `frontend/package-lock.json`; run `npm ci` in Docker and commit the lockfile.
- Base images are pinned by multi-architecture digest (`node:22.22.3-alpine3.24`,
  `python:3.12.16-slim-bookworm`, `postgres:16.16-alpine`). To update one, get
  its current index digest and copy the top-level digest:

  ```sh
  docker buildx imagetools inspect node:22.22.3-alpine3.24
  docker buildx imagetools inspect python:3.12.16-slim-bookworm
  docker buildx imagetools inspect postgres:16.16-alpine
  ```

  Replace the `image:tag@sha256:...` values in `Dockerfile`/`compose.yaml`, then
  run `docker compose up -d --build`, check `docker compose ps` is healthy and
  run the API/UI checks above.
- Delete a stale daily row without wiping the volume:

  ```sh
  docker compose exec -T db psql -U ruledriven -d ruledriven \
    -c "DELETE FROM daily_puzzles WHERE day = '2026-12-16' AND difficulty = 'medium';"
  ```

  To clear all cached daily puzzles instead, run `TRUNCATE daily_puzzles;` in the
  same `psql` session or `docker compose down -v` to remove the volume.

## Troubleshooting

| Symptom | Likely cause and fix |
|---------|----------------------|
| `503` on `/api/daily/*` | PostgreSQL is down/unhealthy, `DATABASE_URL` is wrong, or a stored row cannot be parsed. Check `docker compose ps` and logs; delete/fix the bad row if a model changed. |
| `422 Unknown condition` / `Unknown action` | The ruleset has a value outside `CONDITION_LABELS`/`ACTION_LABELS` or a count/group shape that fails validation. Check `/api/catalog` and `ruleset.py`. |
| `422` with a list in `detail` | Pydantic rejected the request shape (missing field, bad type, invalid difficulty, `max_ticks` outside 1..2000). The UI shows the first `msg`. |
| Daily puzzle still has an old layout | Stored row predates the current generator. Bump `GENERATOR_VERSION`, or remove the row / `db-data` volume. The id mismatch triggers regeneration on the next read. |
| Default rules loop to tick 200 | Expected on daily open rooms: the starter wall follower only circles the border. Click **Solution** to load the puzzle ruleset. |
| Frontend dev shows loading or network errors | Start the backend on `127.0.0.1:8000` first; the Vite proxy targets `/api`. If you changed the backend port, update `frontend/vite.config.ts`. |
| Port already in use | Use `APP_PORT`/`DB_PORT` with compose. Locally, stop the conflicting process or change uvicorn's port and the Vite proxy. |
| A solution fails after a code change | Check `_MIRROR_CONDITION` for new directional conditions, pillar placement outside the solution path, and reflection of facing/actions. Run the generator tests and a sweep. |
| Docker image does not show new UI | Rebuild the image (`docker compose up -d --build`); the built assets are copied into the runtime stage. In local dev, run `npm run build` and restart the backend. |
| BFS is slow or raises `SolverLimit` | Hard 9×9 searches can explore many states. Reduce attempts/difficulty or improve pruning; raise `MAX_STATES`/`max_states` only with a measured budget. |

## Development workflow

- Branch work in small commits, one logical change per commit. Subjects are
  English imperative `type(scope): summary`, with a body that says why. Do not
  add AI attribution. Do not push unless asked.
- Local-only files stay ignored by git; do not ignore `docs/` itself (see the
  repository map). When the code and product description diverge, record the
  choice in `docs/DECISIONS.md`; record technical pitfalls in
  `docs/LEARNINGS.md`.
- Feedback files are review data. Timestamp the title and file name when read,
  then apply them.
- If several agents work at once, give each a branch and record intent/scope/
  branch in `AGENTS.md`; merge only after review.
- Product behavior belongs in the SDD; implementation, setup and handover
  details belong here.

## Known limitations and next steps

- No accounts, leaderboard, persistence of player rulesets, or metrics beyond
  the tick count/status shown by a run.
- No CI/CD pipeline, deployment configuration, frontend unit tests or E2E
  tests, and no Python static type checker configured.
- Generator uses five seeded archetypes and validates by brute-force BFS; very
  dense puzzles may need more solver budget.
- PostgreSQL schema has no migrations yet; local compose credentials are
  development defaults.
- Docker ARM64 has not been exercised on this machine; base images are
  multi-architecture and wheels should be available.
- Next product steps: CI/CD, deployment, accounts/leaderboard/metrics.
