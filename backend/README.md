# Kotoba Everywhere backend

Local-first FastAPI + SQLite service for the dictionary and vocabulary data.

## Setup

```powershell
Set-Location 'E:\trying apis\KOTOBA DECK\kotoba-deck\backend'
uv venv --python 'E:\PYTHON\python.exe' .venv
uv pip install --python '.venv\Scripts\python.exe' -r requirements-dev.txt
.\.venv\Scripts\python.exe -m app.cli init-db
```

## Load JMdict

Download `JMdict_e.gz` into `backend/data/` (EDRDG, CC BY-SA 4.0), then:

```powershell
.\.venv\Scripts\python.exe -m app.cli ingest-jmdict --path data\JMdict_e.gz
```

Use `--limit 500` for a quick smoke test and `--replace` to rebuild.

## Run

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Endpoints:

- `GET /api/health`
- `GET /api/dict/search?q=食べる&limit=20`
- `GET /api/dict/entries/{id}`
- `POST /api/vocab/import/legacy`
- `GET /api/vocab`
- `GET /api/vocab/export`
- `PATCH /api/vocab/{id}`

## Test

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## Database

Default path: `backend/data/kotoba.db`. Override with `KOTOBA_DB=/absolute/path.db`.

Schema lives in `migrations/`; `python -m app.cli init-db` runs `alembic upgrade head`.
