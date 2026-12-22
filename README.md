# Advertisements API

A REST API for buy/sell advertisements, built with **FastAPI**, **async SQLAlchemy 2.0**, **PostgreSQL** and **JWT authentication**, fully containerized with Docker.

Users can register, log in, create/update/delete their own advertisements, while anonymous clients can browse ads and look up users by id. 

Two roles exist: `user` and `admin`.

## Features

- Create, read, update, delete advertisements
- Search by `title`, `description`, `author`, and `price` range
- Pagination (`limit` / `offset`) and ordering by creation date (newest first)
- JWT authentication (HS256, 48-hour tokens) via `POST /login`
- User management with two roles: `user`, `admin`
- Role-based access control on all mutating endpoints
- Password hashing with bcrypt
- Async SQLAlchemy 2.0 ORM + `asyncpg` driver
- Input validation via Pydantic (`extra="forbid"`, price precision enforced)
- Health check endpoint (`GET /health`)
- Fully Dockerized (app + PostgreSQL), plus a native local-run setup

## Tech stack

- **FastAPI** 0.168
- **uvicorn** 0.58.0 (ASGI server, `standard` extras)
- **SQLAlchemy** 2.1.10 (async ORM) + **asyncpg** 0.32.0 (PostgreSQL driver)
- **Pydantic** 2.14.4
- **PostgreSQL 16** (via Docker or native install)
- **python-dotenv** (environment configuration)
- **PyJWT** 2.10.1 (JWT encoding/decoding)
- **bcrypt** 4.2.0 (password hashing)

## Project structure

```
ads-fastapi/
├── app/
│   ├── routers/
│       ├── __init__.py
│       ├── advertisement.py   # /advertisement endpoints
│       ├── auth.py            # POST / login
│       └── users.py           # /user endpoints
│   ├── __init__.py
│   ├── database.py       # async engine, session, get_db
│   ├── main.py           # FastAPI app, lifespan, /health
│   ├── models.py         # ORM models
│   ├── schemas.py        # Pydantic schemas
│   └── security.py       # password hashing, JWT, dependencies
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

---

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

Set a strong `JWT_SECRET_KEY` — the default is for local development only.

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
---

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

---
## Authentication

Tokens are **JWT** signed with `JWT_SECRET_KEY` (HS256). Default lifetime: **48 hours** (`JWT_EXPIRE_HOURS`).

### Obtaining a token

```http
POST /login
Content-Type: application/json

{"username": "oleg", "password": "oleg123"}
```

Response (200):

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

Wrong credentials → **401**:

```json
{"detail": "Invalid username or password"}
```

### Using the token

Include it in the `Authorization` header:

```http
Authorization: Bearer <access_token>
```

### Token payload

The token contains `sub` (user id), `username`, `role`, `iat`, `exp`. Expired or invalid tokens are rejected with 401.


## Roles and Permissions

Two roles exist: **`user`** and **`admin`**.

### Anonymous (no token required)

| Endpoint                                | Description           |
|-----------------------------------------|-----------------------|
| `POST /user`                            | Create a user         |
| `GET /user/{user_id}`                   | Get a user by id      |
| `GET /advertisement/{advertisement_id}` | Get an advertisement  |
| `GET /advertisement?…`                  | Search advertisements |

### Authenticated `user`

All anonymous rights **plus**:

| Endpoint                                   | Restriction                            |
|--------------------------------------------|----------------------------------------|
| `PATCH /user/{user_id}`                    | Self only (403 otherwise)              |
| `DELETE /user/{user_id}`                   | Self only (403 otherwise)              |
| `POST /advertisement`                      | Any authenticated user                 |
| `PATCH /advertisement/{advertisement_id}`  | Own advertisement only (403 otherwise) |
| `DELETE /advertisement/{advertisement_id}` | Own advertisement only (403 otherwise) |

### `admin`

All operations on all entities, regardless of ownership.

### Role changes

Only `admin` may change another user's `role`. A `user` trying to send `role` in `PATCH /user/{id}` gets **403**.

### Status codes for permission failures

| Situation                                                     | HTTP    |
|---------------------------------------------------------------|---------|
| No token where one is required                                | **401** |
| Invalid / expired token                                       | **401** |
| Valid token, insufficient permissions (not owner / not admin) | **403** |
| Wrong username or password at `/login`                        | **401** |

---

## API endpoints

| Method | Path                  | Auth required     | Description             |
|--------|-----------------------|-------------------|-------------------------|
| POST   | `/login`              | No                | Get JWT token           |
| POST   | `/user`               | No                | Create a user           |
| GET    | `/user/{user_id}`     | No                | Get a user by id        |
| PATCH  | `/user/{user_id}`     | Yes (self/admin)  | Update a user           |
| DELETE | `/user/{user_id}`     | Yes (self/admin)  | Delete a user           |
| POST   | `/advertisement`      | Yes               | Create an advertisement |
| GET    | `/advertisement`      | No                | Search advertisements   |
| GET    | `/advertisement/{id}` | No                | Get an advertisement    |
| PATCH  | `/advertisement/{id}` | Yes (owner/admin) | Update an advertisement |
| DELETE | `/advertisement/{id}` | Yes (owner/admin) | Delete an advertisement |
| GET    | `/health`             | No                | Health check            |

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

### 1. Create a regular user and an admin

```bash
curl -X POST http://localhost:8000/user \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"alice123","role":"user"}'

curl -X POST http://localhost:8000/user \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123","role":"admin"}'
```

### 2. Log in and store the token

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/login \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"alice123"}' | jq -r .access_token)
```

### 3. Create an advertisement (requires auth)

```bash
curl -X POST http://localhost:8000/advertisement \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "title": "iPhone 14 Pro",
    "description": "New sealed, 256GB",
    "price": 90000,
    "author": "Alice"
  }'
```

### 4. Public endpoints (no token)

```bash
curl http://localhost:8000/advertisement/1
curl "http://localhost:8000/advertisement?title=iPhone&price_min=50000"
curl http://localhost:8000/user/1
```

### 5. Update your own ad

```bash
curl -X PATCH http://localhost:8000/advertisement/1 \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"price": 85000}'
```

### 6. Update your own profile

```bash
curl -X PATCH http://localhost:8000/user/1 \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"password": "newpassword123"}'
```

### 7. Delete your own ad

```bash
curl -X DELETE http://localhost:8000/advertisement/1 \
  -H "Authorization: Bearer $TOKEN"
```


## Error Handling

The API returns JSON errors with appropriate HTTP status codes.

| Status | Meaning                                                                        |
|--------|--------------------------------------------------------------------------------|
| 400    | Bad request — e.g. `PATCH` with an empty body                                  |
| 401    | Unauthorized — missing/invalid/expired token, or wrong credentials at `/login` |
| 403    | Forbidden — valid token, insufficient permissions                              |
| 404    | Resource not found                                                             |
| 409    | Conflict — e.g. username already exists                                        |
| 422    | Validation error — invalid body or query parameters                            |
| 500    | Internal server error                                                          |

Example error response:

```json
{
  "detail": "Advertisement not found"
}
```

## Validation rules

## Validation rules

| Field         | Required in           | Rule                                            |
|---------------|-----------------------|-------------------------------------------------|
| `username`    | `POST /user`          | 3–255 characters, unique                        |
| `password`    | `POST /user`          | 6–255 characters                                |
| `role`        | `POST /user`          | `"user"` or `"admin"`, default `"user"`         |
| `title`       | `POST /advertisement` | 1–255 characters                                |
| `description` | `POST /advertisement` | at least 1 character                            |
| `price`       | `POST /advertisement` | `>= 0`, up to 12 digits total, 2 decimal places |
| `author`      | `POST /advertisement` | 1–255 characters                                |

All fields above are **optional** on `PATCH` endpoints — only the fields present in the body are validated and updated. 
Fields not included in the body are left unchanged. `PATCH` with an empty body (`{}`) returns **400** (`"No fields to update"`).

Unknown fields in the request body are rejected with `422`
(`extra="forbid"` on input schemas).

All `price` values are stored as `NUMERIC(12, 2)` and returned as a JSON string (`"90000.00"`) to avoid floating-point precision issues.

## Notes for Production

- **Set a strong `JWT_SECRET_KEY`.** The default is for local development only.
- Serve behind a reverse proxy (Nginx, Traefik) with HTTPS.
- Consider adding **token revocation** (denylist or refresh tokens), **rate limiting** on `/login`, and **2FA**.
- Run with multiple Uvicorn workers (`--workers N`) or behind Gunicorn with `uvicorn.workers.UvicornWorker`.
- Errors are logged by uvicorn; for production, add structured logging and a global exception handler to hide stack traces from clients.

## License

This project is provided as-is for educational purposes.