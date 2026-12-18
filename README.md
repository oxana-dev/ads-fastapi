# Advertisements API

A small FastAPI service for buy/sell advertisements, backed by PostgreSQL and containerized with Docker.

## Features

- Create, read, update, delete advertisements
- Search by `title`, `description`, `author`, and `price` range
- Pagination (`limit` / `offset`) and ordering by creation date (newest first)
- Async SQLAlchemy 2.0 + `asyncpg`
- Fully Dockerized (app + PostgreSQL)

## Tech stack

- **FastAPI** 0.168
- **SQLAlchemy** 2.0.45 (async ORM) + **asyncpg** 0.32.0 (PostgreSQL driver)
- **PostgreSQL 16** (via Docker)
- **python-dotenv** (environment configuration)

## Project structure

```
ads-fastapi/
├── app/
│   ├── __init__.py
│   ├── main.py           # FastAPI app, lifespan, /health
│   ├── database.py       # async engine, session, get_db
│   ├── models.py         # ORM models
│   ├── schemas.py        # Pydantic schemas
│   └── routers/
│       ├── __init__.py
│       └── advertisement.py
├── .dockerignore
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Dockerfile
├── README.md
└── requirements.txt
```

## Quick start (Docker)

```bash
docker compose up --build
```

- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

Stop with `Ctrl+C`, remove containers with `docker compose down`, also wipe DB with `docker compose down -v`.

## Local run (without Docker)

Requires a running PostgreSQL and `DATABASE_URL` env var (default points at `db:5432` inside compose).

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

export DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/advertisements
uvicorn app.main:app --reload
```

## API endpoints

| Method | Path                       | Description                       |
|--------|----------------------------|-----------------------------------|
| POST   | `/advertisement`           | Create an advertisement           |
| GET    | `/advertisement/{id}`      | Get an advertisement by id        |
| GET    | `/advertisement`           | Search advertisements             |
| PATCH  | `/advertisement/{id}`      | Partially update an advertisement |
| DELETE | `/advertisement/{id}`      | Delete an advertisement           |
| GET    | `/health`                  | Health check                      |

### Search query parameters

| Param         | Type   | Description                                |
|---------------|--------|--------------------------------------------|
| `title`       | string | Case-insensitive substring match           |
| `description` | string | Case-insensitive substring match           |
| `author`      | string | Case-insensitive substring match           |
| `price`       | float  | Exact price match                          |
| `price_min`   | float  | Minimum price (inclusive)                  |
| `price_max`   | float  | Maximum price (inclusive)                  |
| `limit`       | int    | Page size, 1..500, default 50              |
| `offset`      | int    | Page offset, default 0                     |

## Example requests

### Create

```bash
curl -X POST http://localhost:8000/advertisement \
  -H "Content-Type: application/json" \
  -d '{
    "title": "iPhone 14 Pro",
    "description": "New, sealed, 256GB",
    "price": 90000,
    "author": "Ivan"
  }'
```

### Get by id

```bash
curl http://localhost:8000/advertisement/1
```

### Search

```bash
curl "http://localhost:8000/advertisement?title=iPhone&price_min=50000&price_max=100000&limit=10&offset=0"
```

### Update

```bash
curl -X PATCH http://localhost:8000/advertisement/1 \
  -H "Content-Type: application/json" \
  -d '{"price": 85000}'
```

### Delete

```bash
curl -X DELETE http://localhost:8000/advertisement/1
```

## Notes

- Authentication/authorization is intentionally not implemented (per task requirements).
- `price` is stored as `NUMERIC(12, 2)` and returned as a JSON string by Pydantic to avoid floating point precision issues.
- On startup, tables are created via `Base.metadata.create_all` (fine for a demo; use Alembic in production).