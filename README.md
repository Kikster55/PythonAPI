# Football League API

[![CI](https://github.com/Kikster55/football-league-api/actions/workflows/ci.yml/badge.svg)](https://github.com/Kikster55/football-league-api/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)

A small REST API for running a recreational football league: manage teams, schedule
matches, record results and get a league table that is always computed from the
current results. Built as a compact but production-style FastAPI service with typed
models, validation, tests and CI.

![Swagger UI](docs/swagger.png)

## Tech stack

- **Python 3.12**, **FastAPI**, **Pydantic v2**
- **SQLAlchemy 2.0** (typed `Mapped[...]` models) on **SQLite**
- **pytest** + FastAPI `TestClient` (in-memory database per test)
- **ruff** for linting and formatting
- **Docker** and **GitHub Actions**

## Features

- CRUD for teams and matches
- Match list filtering by `team_id` and `played`, with `limit`/`offset` pagination
- League table: played, won, drawn, lost, goals for/against, goal difference, points (3/1/0),
  ordered by points → goal difference → goals scored
- Validation with clear errors: no self-matches, non-negative goals, unique team names (`409`),
  unknown ids (`404`), teams with matches can't be deleted (`409`)
- Documented OpenAPI schema with tags, summaries, response models and examples
- Idempotent seed script with demo data

## Running locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python seed.py                      # optional: demo teams and matches
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs. The database is a local `league.db` file; set
`DATABASE_URL` to use a different path.

## Running with Docker

```bash
docker build -t football-league-api .
docker run --rm -p 8000:8000 football-league-api
```

The container seeds demo data on start (safe to repeat) and serves on port 8000.
To keep data between runs, mount a volume: `-v league-data:/app/data`.

## Running tests

```bash
pytest              # test suite
ruff check .        # lint
ruff format --check .
```

## Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| `GET` | `/teams` | List teams |
| `POST` | `/teams` | Create a team |
| `GET` | `/teams/{id}` | Get a team |
| `PUT` | `/teams/{id}` | Replace a team |
| `DELETE` | `/teams/{id}` | Delete a team (only if it has no matches) |
| `GET` | `/matches` | List matches (`team_id`, `played`, `limit`, `offset`) |
| `POST` | `/matches` | Schedule a match, optionally with a result |
| `GET` | `/matches/{id}` | Get a match |
| `PUT` | `/matches/{id}` | Replace a match / record the result |
| `DELETE` | `/matches/{id}` | Delete a match |
| `GET` | `/standings` | League table |

### Example

```bash
curl http://localhost:8000/standings
```

```json
[
  {
    "position": 1,
    "team_id": 4,
    "team_name": "Zelena Dolina",
    "played": 3,
    "won": 2,
    "drawn": 1,
    "lost": 0,
    "goals_for": 6,
    "goals_against": 1,
    "goal_difference": 5,
    "points": 7
  },
  {
    "position": 2,
    "team_id": 1,
    "team_name": "Savski Vukovi",
    "played": 3,
    "won": 2,
    "drawn": 1,
    "lost": 0,
    "goals_for": 6,
    "goals_against": 3,
    "goal_difference": 3,
    "points": 7
  }
]
```

## Project structure

```
app/
  main.py              # FastAPI app, router registration, OpenAPI metadata
  database.py          # engine, session factory, get_db dependency
  models.py            # SQLAlchemy ORM models
  schemas.py           # Pydantic request/response models
  routers/             # teams, matches, standings endpoints
  services/
    standings.py       # pure league-table calculation
tests/                 # API tests and standings unit tests
seed.py                # idempotent demo data
Dockerfile
.github/workflows/ci.yml
```

## Design decisions

- **The table is computed, not stored.** Standings are derived from played matches on every
  request. There is no second source of truth to keep in sync, so editing or deleting a result
  can never leave the table stale. At the scale of a league (tens of matches) the cost is
  negligible; if it ever mattered, caching would be the next step, not a stored table.
- **Ranking logic is a pure function.** `compute_standings()` takes plain dataclasses and
  returns rows, with no database or HTTP involved. Tie-breaking rules are unit-tested
  directly and the router only maps ORM rows into the service.
- **SQLite.** Zero setup, a single file and enough for this workload. SQLAlchemy keeps the
  code portable, so switching to PostgreSQL is a `DATABASE_URL` change. Foreign keys are
  explicitly enabled, since SQLite ignores them by default.
- **Validation in two layers.** Pydantic validates the request shape (self-match, negative
  goals, half-entered scores) and returns `422`. The same rules are also `CHECK` constraints in
  the database, so invalid data can't get in through other paths, such as the seed script.
- **Schemas separate from models.** API contracts (`schemas.py`) are independent from the
  persistence layer (`models.py`), so the database can change without breaking clients.
- **Status codes.** A missing resource in the URL is `404`. An unknown team id inside a request
  body is `422`, because the request itself is invalid. Uniqueness and "team still has
  matches" are `409` conflicts.
- **No migrations.** Tables are created on startup to keep the project small. A real
  deployment would add Alembic.
