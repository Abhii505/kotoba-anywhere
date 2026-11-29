# Session State — Kotoba Everywhere

> **This is the file a new session reads first.** It records where we started, what is done, where we halted, and the next action. Update it at the end of every working session.

| | |
|---|---|
| **Last updated** | 2026-11-29 |
| **Current phase** | Phase 1A + Phase 2 (Universal Dictionary: standalone search + romaji) — **implementation complete; uncommitted** |
| **Next phase** | Phase 3 (Kanji) — not started. Phase 1B deferred by user. |
| **Halt point** | Phase 2 code is complete and verified. Nothing committed yet; waiting for explicit commit/push approval. Legacy backup import was skipped by the user. |
| **Full context** | `docs/KOTOBA_EVERYWHERE.md` |
| **Rules for agents** | `AGENTS.md` (project root) and `E:\trying apis\AGENTS.md` |

---

## Where we are

- Project: `E:\trying apis\KOTOBA DECK\kotoba-deck` (React 19 + TS + Vite + Tailwind).
- Git repo initialized; baseline commit `f201e62` (`chore: baseline audit and handoff docs`). Phase 1A committed and pushed as `3aef861`. Phase 2 changes are uncommitted.
- Backend: `backend/` FastAPI + SQLAlchemy 2 + Alembic + SQLite. Venv at `backend/.venv` (Python 3.12 via uv).
- Dictionary DB: `backend/data/kotoba.db` (~247 MB, git-ignored), loaded from `JMdict_e.gz`.
- Frontend: `DictionaryPanel` calls local `/api/dict/search`; new standalone **Dictionary** view in the sidebar searches the same API with debounced queries. The allorigins/Jisho path is gone.
- Quality: `strict` enabled; `npm run lint`, `npm run build`, and `npm run backend:test` all pass.

## What was done (Phase 1A)

1. **Data safety** — confirmed real data lives in browser `localStorage` (`kotoba_vocab`, `kotoba_dict_cache`); the app's **Export Backup** produces `kotoba_deck_backup.json`.
2. **Backend scaffold** — `backend/app` (FastAPI app, SQLAlchemy models, Alembic migration, CLI), `backend/tests`, `backend/requirements*.txt`.
3. **Schema** — dictionary entries/forms/senses/glosses, kanji/components/word-kanji, sentences/links/tokens, collections/tags, vocab items/cards/reviews, provider cache, settings. FTS5 tables: `forms_fts` (trigram) and `gloss_fts` (unicode61); expression index `ix_glosses_text_lower`.
4. **JMdict ingestion** — `python -m app.cli ingest-jmdict`: 219,294 entries, 500,421 forms, 254,537 senses, 445,357 glosses in ~40 s. `common_rank` derived from EDRDG `ichi1`/`news1`/`nfXX` priority tags.
5. **API** — `GET /api/health`, `GET /api/dict/search`, `GET /api/dict/entries/{id}`, `POST /api/vocab/import/legacy`, `GET /api/vocab`, `GET /api/vocab/export`, `PATCH /api/vocab/{id}`.
6. **Frontend rewire** — Vite proxy `/api` → `http://127.0.0.1:8000`; `DictionaryPanel` maps the local response into the existing `DictEntry` shape; cache still uses `kotoba_dict_cache`.
7. **Quality** — `strict` on; removed `any` props and the sync `setState` effects; fixed lint; first backend test suite (15 tests).

## What was done (Phase 2 — Universal Dictionary)

1. **Romaji search** — `backend/app/services/romaji.py` converts Hepburn/Kunrei romaji to hiragana (digraphs, small kana, `n'`/`nn`, `m` before b/p/m, double consonants, `tch`/`matcha`).
2. **Search integration** — `_form_candidates` helper in `search.py`; Latin queries of length ≥3 also search romaji-derived kana at ranks 0.5 (exact) / 1.5 (prefix). English gloss search is unchanged.
3. **Tests** — `tests/test_romaji.py` plus `test_search_romaji` / `test_search_romaji_neko`; suite now **20 passed**.
4. **Dictionary UI** — new `'dictionary'` view with sidebar **Search** button: debounced `/api/dict/search?q=&limit=30`, result cards (headword, readings, meanings, POS, common badge), and a detail panel with numbered senses, POS/misc tags, cross-references, and JLPT.
5. **Smoke test** — Vite proxy verified end-to-end: `http://localhost:5173/api/dict/search?q=neko` returns 猫.

## Verified behaviour

- Japanese lookup: `食べる` → 食べる; `たべる` → 食べる; `ネコ` → 猫; `語学校` → 日本語学校.
- English lookup: `to eat` → 食べる; `food` → 食品.
- Romaji lookup: `taberu` → 食べる; `neko` → 猫; `sushi` → 寿司; `kanpai` → 乾杯; `gakkou` → 学校; `toukyou` → 東京.
- Warm local latency: Japanese exact 12–80 ms; English exact gloss ~50 ms after the expression index; romaji 12–46 ms.
- `npm run backend:test` → 20 passed.
- `npm run build` → succeeds; `npm run lint` → clean.
- Vite proxy verified: `http://localhost:5173/api/health` → `{"status":"ok"}` and dictionary search through the proxy.

## Halt point / pending

- **Phase 2 is uncommitted.** Ask the user before committing/pushing.
- Legacy backup import was explicitly skipped by the user. The endpoint remains available; `localStorage` is still the source of truth for statuses.
- Frontend dictionary search is verified via the proxy; manual UI check in a browser is still worthwhile.
- Romaji long vowels (`tokyo`, `kyoto`, `osaka`) are not expanded to `う`; use kana or `toukyou` style.

## Next action

1. Ask for approval to commit Phase 2.
2. Phase 3: ingest KANJIDIC2 + KanjiVG; kanji endpoints/UI. Tatoeba sentences and SRS remain later phases.
3. Revisit the legacy import + localStorage → API cutover when the user wants it.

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
| 2026-11-29 | Phase 1A implemented: git baseline, FastAPI/SQLite backend, JMdict ingest, dictionary/vocab APIs, frontend rewire, strict/lint/build/tests green. Committed as `3aef861`. |
| 2026-11-29 | Phase 2 implemented: romaji→hiragana search, 5 new tests (20 total), standalone Dictionary view with detail panel. Uncommitted. |
