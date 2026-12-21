# Advertisements API

A small FastAPI service for buy/sell advertisements, backed by PostgreSQL and containerized with Docker.

## Features

- Create, read, update, delete advertisements
- Search by `title`, `description`, `author`, and `price` range
- Pagination (`limit` / `offset`) and ordering by creation date (newest first)
- Async SQLAlchemy 2.0 ORM + `asyncpg` driver
- Input validation via Pydantic (`extra="forbid"`, price precision enforced)
- Health check endpoint (`GET /health`)
- Fully Dockerized (app + PostgreSQL), plus a native local-run setup

## Tech stack

- **FastAPI** 0.168
- **Uvicorn** 0.58.0 (ASGI server, `standard` extras)
- **SQLAlchemy** 2.1.10 (async ORM) + **asyncpg** 0.32.0 (PostgreSQL driver)
- **Pydantic** 2.14.4
- **PostgreSQL 16** (via Docker or native install)
- **python-dotenv** (environment configuration)

## Project structure

```
ads-fastapi/
├── app/
│   ├── routers/
│       ├── __init__.py
│       └── advertisement.py
│   ├── __init__.py
│   ├── database.py       # async engine, session, get_db
│   ├── main.py           # FastAPI app, lifespan, /health
│   ├── models.py         # ORM models
│   └── schemas.py        # Pydantic schemas
├── .dockerignore
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Dockerfile
├── README.md
└── requirements.txt
```

## Requirements

- Python 3.12+ (tested on 3.14)
- Docker Desktop (or PostgreSQL)

## Getting Started

## Mode A — Docker Compose (recommended)

Everything (FastAPI app + PostgreSQL 16) runs in containers. Nothing needs to be
installed on the host except Docker Desktop.

### 1. Clone the repository and navigate into it

```bash
git clone git@github.com:oxana-dev/ads-fastapi.git
cd ads-fastapi
```

### 2. Copy the example environment file

```bash
cp .env.example .env
```
The default `.env.example` is already correct for Docker mode.

### 3. Build and start

```bash
docker compose up --build
```
Wait for:

```bash
db-1   | database system is ready to accept connections
app-1  | INFO:     Application startup complete.
app-1  | INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 4. Verify

```bash
docker compose ps          # both db and app should be "healthy"
curl http://localhost:8000/health
# {"status":"ok"}
```

- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### 5. Stop / reset

Stop with `Ctrl+C`, remove containers:

```bash
docker compose down        # stop containers, keep DB data
docker compose down -v     # stop containers AND wipe the database volume
```

## Mode B — Local `.venv` + native PostgreSQL (without Docker)

Use this if you want to run uvicorn directly in your IDE (PyCharm, VS Code)
and use a PostgreSQL instance installed on your machine.

### 1. Clone the repository and navigate into it

```bash
git clone git@github.com:oxana-dev/ads-fastapi.git
cd ads-fastapi
```

### 2. Copy the example environment file and adjust values for local mode

```bash
cp .env.example .env
```
Change the host and password:

```bash
# Local development with native PostgreSQL
POSTGRES_USER=postgres
POSTGRES_PASSWORD=YOUR_PG_PASSWORD          # ← must match your PG password
POSTGRES_DB=advertisements
POSTGRES_HOST=localhost                     # ← was db
POSTGRES_PORT=5432

# NOTE: change `db` → `localhost` and `postgres:postgres` → `postgres:<your password>`
DATABASE_URL=postgresql+asyncpg://postgres:YOUR_PG_PASSWORD@localhost:5432/advertisements
SQLALCHEMY_ECHO=false

APP_HOST=0.0.0.0
APP_PORT=8000
```

The password in DATABASE_URL is the one actually used. 

POSTGRES_PASSWORD is ignored for local runs — it's only read by the postgres Docker image and as a fallback when DATABASE_URL is not set.

### 3. Create the database

One-time, in psql (or pgAdmin):

```bash
CREATE DATABASE advertisements;
```

### 4. Create and activate a virtual environment

Windows (PowerShell):
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS / Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the app

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

On Windows, if uvicorn is not on PATH, use:

```bash
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 7. Verify

```bash
curl.exe http://localhost:8000/health
# {"status":"ok"}
```

Or open http://localhost:8000/docs in a browser.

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

| Param         | Type    | Description                      |
|---------------|---------|----------------------------------|
| `title`       | string  | Case-insensitive substring match |
| `description` | string  | Case-insensitive substring match |
| `author`      | string  | Case-insensitive substring match |
| `price`       | decimal | Exact price match                |
| `price_min`   | decimal | Minimum price (inclusive)        |
| `price_max`   | decimal | Maximum price (inclusive)        |
| `limit`       | int     | Page size, 1..500, default 50    |
| `offset`      | int     | Page offset, default 0           |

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

## Error Handling

The API returns JSON errors with appropriate HTTP status codes.

| Status      | Meaning                                             |
|-------------|-----------------------------------------------------|
| 400         | Bad request - `PATCH` with an empty body            |
| 404         | Resource not found (unknown `advertisement_id`)       |
| 422         | Validation error (invalid body or query parameters) |
| 500         | Internal server error                               |

Example error response:

```json
{
  "detail": "Advertisement not found"
}
```

## Validation rules

| Field         | Rule                                                      |
|---------------|-----------------------------------------------------------|
| `title`       | required, 1–255 characters                                |
| `description` | required, at least 1 character                            |
| `price`       | required, `>= 0`, up to 12 digits total, 2 decimal places |
| `author`      | required, 1–255 characters                                |

Unknown fields in the request body are rejected with `422`
(`extra="forbid"` on input schemas).

## Notes for Production

- Authentication/authorization is intentionally not implemented (per task requirements).
- `price` is stored as `NUMERIC(12, 2)` and returned as a JSON string (`90000.00`) to avoid floating-point precision issues.
- Errors are logged by uvicorn; for production, add structured logging and a global exception handler to hide stack traces from clients.

## License

This project is provided as-is for educational purposes.