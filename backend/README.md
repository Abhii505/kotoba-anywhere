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

## Load kanji data

Download `kanjidic2.xml.gz` (EDRDG, CC BY-SA 4.0) and `kanjivg-all.zip`
(KanjiVG, CC BY-SA 3.0) into `backend/data/`, then:

```powershell
.\.venv\Scripts\python.exe -m app.cli ingest-kanjidic
.\.venv\Scripts\python.exe -m app.cli ingest-kanjivg
.\.venv\Scripts\python.exe -m app.cli link-kanji-words
```

`ingest-kanjivg` extracts the base SVGs to `backend/data/kanjivg/` (ignored by git),
stores components/radicals, and `link-kanji-words` indexes dictionary entries by
kanji literal. Use `--replace` to rebuild a dataset and `--limit` for smoke tests.

## Import N5 practice tests

JTest4You N5 practice tests are imported with permission from the public site.
The importer stores question text, options, answers, explanations, and remote
audio/image URLs; it does not copy media into the repo.

```powershell
.\.venv\Scripts\python.exe -m app.cli import-jtest4you-n5
```

Use `--limit 5` for a smoke test. Tests are upserted by `(source, source_id)`.

## Run

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Endpoints:

- `GET /api/health`
- `GET /api/dict/search?q=食べる&limit=20`
- `GET /api/dict/entries/{id}`
- `GET /api/kanji/{literal}`
- `GET /api/kanji/{literal}/words?limit=20`
- `GET /api/kanji/{literal}/svg`
- `POST /api/vocab/import/legacy`
- `POST /api/vocab` (upsert by surface)
- `GET /api/vocab?state=&favorite=&collection_id=&tag=&q=&limit=&offset=`
- `GET /api/vocab/{id}`
- `PATCH /api/vocab/{id}`
- `DELETE /api/vocab/{id}`
- `DELETE /api/vocab` (reset progress)
- `GET /api/vocab/export` (v3)
- `POST /api/vocab/import` (v2/v3)
- `GET/POST /api/collections` · `PATCH/DELETE /api/collections/{id}`
- `GET/POST /api/tags` · `PATCH/DELETE /api/tags/{id}`
- `GET/PUT /api/srs/settings`
- `GET /api/srs/stats`
- `GET /api/srs/queue?limit=20`
- `GET /api/srs/cards?due_only=&suspended=&limit=&offset=`
- `POST /api/srs/cards`
- `POST /api/srs/cards/from-vault` (`vocab_item_id`, optional `format`, default `recall`)
- `GET/PATCH/DELETE /api/srs/cards/{id}`
- `POST /api/srs/cards/{id}/review` (`rating` 1–4, optional `elapsed_ms`)
- `GET /api/srs/reviews?limit=`
- `GET /api/practice/tests`
- `GET /api/practice/tests/{id}`
- `POST /api/practice/tests/{id}/submit` (`answers` map of question number → option)

## Test

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## Database

Default path: `backend/data/kotoba.db`. Override with `KOTOBA_DB=/absolute/path.db`.
KanjiVG SVGs are read from `backend/data/kanjivg/`; override with
`KOTOBA_KANJIVG=/absolute/path/kanjivg`.

Schema lives in `migrations/`; `python -m app.cli init-db` runs `alembic upgrade head`.
