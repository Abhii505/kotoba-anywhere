# Session State — Kotoba Everywhere

> **This is the file a new session reads first.** It records where we started, what is done, where we halted, and the next action. Update it at the end of every working session.

| | |
|---|---|
| **Last updated** | 2026-11-29 |
| **Current phase** | Phase 1A (data safety + local dictionary slice) — **implementation complete; pending user backup export** |
| **Next phase** | Phase 1B (kanji + sentences + SRS) — not started |
| **Halt point** | Backend and dictionary slice are working. The user has not yet exported `kotoba_deck_backup.json`, so legacy vocabulary has not been imported into SQLite. |
| **Full context** | `docs/KOTOBA_EVERYWHERE.md` |
| **Rules for agents** | `AGENTS.md` (project root) and `E:\trying apis\AGENTS.md` |

---

## Where we are

- Project: `E:\trying apis\KOTOBA DECK\kotoba-deck` (React 19 + TS + Vite + Tailwind).
- Git repo initialized; baseline commit `f201e62` (`chore: baseline audit and handoff docs`). Phase 1A changes are currently uncommitted.
- Backend: `backend/` FastAPI + SQLAlchemy 2 + Alembic + SQLite. Venv at `backend/.venv` (Python 3.12 via uv).
- Dictionary DB: `backend/data/kotoba.db` (~247 MB, git-ignored), loaded from `JMdict_e.gz`.
- Frontend: `DictionaryPanel` now calls local `/api/dict/search` through the Vite proxy. The allorigins/Jisho path is gone.
- Quality: `strict` enabled; `npm run lint`, `npm run build`, and `npm run backend:test` all pass.

## What was done (Phase 1A)

1. **Data safety** — confirmed real data lives in browser `localStorage` (`kotoba_vocab`, `kotoba_dict_cache`); the app's **Export Backup** produces `kotoba_deck_backup.json`.
2. **Backend scaffold** — `backend/app` (FastAPI app, SQLAlchemy models, Alembic migration, CLI), `backend/tests`, `backend/requirements*.txt`.
3. **Schema** — dictionary entries/forms/senses/glosses, kanji/components/word-kanji, sentences/links/tokens, collections/tags, vocab items/cards/reviews, provider cache, settings. FTS5 tables: `forms_fts` (trigram) and `gloss_fts` (unicode61); expression index `ix_glosses_text_lower`.
4. **JMdict ingestion** — `python -m app.cli ingest-jmdict`: 219,294 entries, 500,421 forms, 254,537 senses, 445,357 glosses in ~40 s. `common_rank` derived from EDRDG `ichi1`/`news1`/`nfXX` priority tags.
5. **API** — `GET /api/health`, `GET /api/dict/search`, `GET /api/dict/entries/{id}`, `POST /api/vocab/import/legacy`, `GET /api/vocab`, `GET /api/vocab/export`, `PATCH /api/vocab/{id}`.
6. **Frontend rewire** — Vite proxy `/api` → `http://127.0.0.1:8000`; `DictionaryPanel` maps the local response into the existing `DictEntry` shape; cache still uses `kotoba_dict_cache`.
7. **Quality** — `strict` on; removed `any` props and the sync `setState` effects; fixed lint; first backend test suite (15 tests).

## Verified behaviour

- Japanese lookup: `食べる` → 食べる; `たべる` → 食べる; `ネコ` → 猫; `語学校` → 日本語学校.
- English lookup: `to eat` → 食べる; `food` → 食品.
- Warm local latency: Japanese exact 12–80 ms; English exact gloss ~50 ms after the expression index.
- `npm run backend:test` → 15 passed.
- `npm run build` → succeeds; `npm run lint` → clean.
- Vite proxy verified: `http://localhost:5173/api/health` → `{"status":"ok"}`.

## Halt point / pending

- **User must export `kotoba_deck_backup.json`** from the current app (sidebar → **Export Backup**) and keep it outside the repo.
- Then import it (with the backend running):
  ```powershell
  Invoke-RestMethod -Method Post `
    -Uri 'http://127.0.0.1:8000/api/vocab/import/legacy' `
    -ContentType 'application/json' `
    -InFile 'C:\path\to\kotoba_deck_backup.json'
  ```
  Expected response: `{ imported, linked, unlinked, skipped }`. The endpoint is tested with synthetic payloads, not with the real backup yet.
- The frontend still treats `localStorage` as the source of truth for statuses; the API import is the bridge. Decide whether to switch the UI to `/api/vocab` in Phase 1A or 1B.

## Next action

1. Obtain the exported backup; validate its shape; POST to `/api/vocab/import/legacy`; record counts.
2. Decide the localStorage → API cutover point.
3. Phase 1B: ingest KANJIDIC2 + KanjiVG; kanji endpoints/UI; Tatoeba sentences; SRS schema/UI.

## Commands

```powershell
# Backend (from repo root)
npm run backend
npm run backend:test

# Backend CLI (from backend/)
Set-Location backend
.\.venv\Scripts\python.exe -m app.cli stats
.\.venv\Scripts\python.exe -m app.cli ingest-jmdict --path data\JMdict_e.gz --replace

# Frontend (from repo root)
npm run dev
npm run lint
npm run build
```

## Open decisions

- [ ] Keep `E:\Bots\KOTOBA DECK` or archive it?
- [ ] Move SQLite/data outside the repo for distribution?
- [ ] JLPT source (external list) and labeling.
- [ ] First enrichment provider: Jotoba (recommended) or Jisho.
- [ ] localStorage → API cutover: Phase 1A or Phase 1B?

## Changelog

| Date | Change |
|---|---|
| 2026-11-28 | Phase 0 audit complete; rae Jisho + Jotoba captures; report and handoff docs written. |
| 2026-11-29 | Phase 1A implemented: git baseline, FastAPI/SQLite backend, JMdict ingest, dictionary/vocab APIs, frontend rewire, strict/lint/build/tests green. Pending real backup import. |
