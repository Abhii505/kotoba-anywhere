# Session State — Kotoba Everywhere

> **This is the file a new session reads first.** It records where we started, what is done, where we halted, and the next action. Update it at the end of every working session.

| | |
|---|---|
| **Last updated** | 2026-11-29 |
| **Current phase** | Phase 1A, Phase 2, and Phase 3 (Kanji Explorer) — **committed** |
| **Next phase** | Phase 4 (Vocabulary Vault) — not started. |
| **Halt point** | Phase 3 committed and verified. User asked to stop. All commits were re-authored to `Abhii505`; the remote still has pre-rewrite history. Legacy backup import was skipped. |
| **Full context** | `docs/KOTOBA_EVERYWHERE.md` |
| **Rules for agents** | `AGENTS.md` (project root) and `E:\trying apis\AGENTS.md` |

---

## Where we are

- Project: `E:\trying apis\KOTOBA DECK\kotoba-deck` (React 19 + TS + Vite + Tailwind).
- Git repo initialized; baseline commit `65d314d` (`chore: baseline audit and handoff docs`). Phase 1A `6ab5b48`, Phase 2 `828e531`, and Phase 3 committed. All commits were re-authored to `Abhii505 <195654307+Abhii505@users.noreply.github.com>`; the remote still has the pre-rewrite history.
- Backend: `backend/` FastAPI + SQLAlchemy 2 + Alembic + SQLite. Venv at `backend/.venv` (Python 3.12 via uv).
- Dictionary DB: `backend/data/kotoba.db` (~250 MB, git-ignored), loaded from `JMdict_e.gz`, `kanjidic2.xml.gz`, and `kanjivg-all.zip`.
- Kanji data: 13,108 KANJIDIC2 entries; 6,431 base KanjiVG SVGs in `backend/data/kanjivg/` (git-ignored); 37,532 components; 505,645 word→kanji links.
- Frontend: `DictionaryPanel` calls local `/api/dict/search`; standalone **Dictionary** and **Kanji** views are in the sidebar. The allorigins/Jisho path is gone.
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
3. **Tests** — `tests/test_romaji.py` plus `test_search_romaji` / `test_search_romaji_neko`; the suite later grew to 25 with Phase 3.
4. **Dictionary UI** — new `'dictionary'` view with sidebar **Search** button: debounced `/api/dict/search?q=&limit=30`, result cards (headword, readings, meanings, POS, common badge), and a detail panel with numbered senses, POS/misc tags, cross-references, and JLPT.
5. **Smoke test** — Vite proxy verified end-to-end: `http://localhost:5173/api/dict/search?q=neko` returns 猫.

## What was done (Phase 3 — Kanji Explorer)

1. **Datasets** — downloaded `kanjidic2.xml.gz` (1.49 MB, EDRDG CC BY-SA 4.0) and `kanjivg-all.zip` (21.6 MB, CC BY-SA 3.0) into `backend/data/` (git-ignored).
2. **Ingestion** — `backend/app/services/ingest_kanji.py` streams KANJIDIC2 (readings, meanings, grade, frequency, old JLPT, SKIP) and parses KanjiVG SVGs for components and radical glyphs. CLI: `ingest-kanjidic`, `ingest-kanjivg`, `link-kanji-words`.
3. **Data loaded** — 13,108 kanji (10,384 with meanings, 12,356 with readings); 6,431 base SVGs extracted; 37,532 components; 6,412 radicals; 505,645 `word_kanji` links. KanjiVG variant SVGs (`-Kaisho`, etc.) are skipped; 14 KanjiVG literals are absent from KANJIDIC2.
4. **API** — `GET /api/kanji/{literal}` (readings, meanings, grade, JLPT, frequency, radical, SKIP, components, `has_svg`), `GET /api/kanji/{literal}/words?limit=`, `GET /api/kanji/{literal}/svg` (cached `image/svg+xml`).
5. **UI** — new **Kanji** sidebar view: one-character lookup + quick picks, stroke diagram on a light panel, facts grid, readings (on/kun/nanori), components (radical/part/original), linked vocabulary, and KANJIDIC2/KanjiVG attribution.
6. **Tests** — `tests/test_kanji.py` covers the KANJIDIC2 parser, KanjiVG component/radical parsing, detail/words/SVG endpoints, and 404s. Suite: **25 passed**.

## Verified behaviour

- Japanese lookup: `食べる` → 食べる; `たべる` → 食べる; `ネコ` → 猫; `語学校` → 日本語学校.
- English lookup: `to eat` → 食べる; `food` → 食品.
- Romaji lookup: `taberu` → 食べる; `neko` → 猫; `sushi` → 寿司; `kanpai` → 乾杯; `gakkou` → 学校; `toukyou` → 東京.
- Kanji lookup: `猫` → 11 strokes, radical ⺨, components ⺨/犬/苗/艹/艸/田, 6 linked words; `日` → radical 日; `食` → radical 食; `𠮟` (astral plane) → radical 口, 3 linked words.
- Warm local latency: Japanese exact 12–80 ms; English exact gloss ~50 ms after the expression index; romaji 12–46 ms; kanji detail/words ~10–30 ms.
- `npm run backend:test` → 25 passed.
- `npm run build` → succeeds; `npm run lint` → clean.
- Vite proxy verified: `/api/health`, dictionary search, `/api/kanji/猫`, and `/api/kanji/猫/svg` all work through `http://localhost:5173`.

## Halt point / pending

- **Phase 3 is committed.** User asked to stop; do not start Phase 4 or push without explicit approval.
- Local history was rewritten so every commit is authored/committed by `Abhii505`. The GitHub remote still points at the old `3aef861` history; publishing requires a force-push (`git push --force-with-lease origin master`).
- Legacy backup import was explicitly skipped by the user. The endpoint remains available; `localStorage` is still the source of truth for statuses.
- KanjiVG variant diagrams (`-Kaisho`, `-VtLst`, etc.) are not imported; only the base SVG per character.
- Romaji long vowels (`tokyo`, `kyoto`, `osaka`) are not expanded to `う`; use kana or `toukyou` style.
- Manual UI check in a browser is still worthwhile for both Dictionary and Kanji views.

## Next action

1. Wait for explicit approval before Phase 4.
2. Phase 4: Vocabulary Vault — DB-backed vocab, collections, tags, notes, favourites, versioned export.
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
.\.venv\Scripts\python.exe -m app.cli ingest-kanjidic --replace
.\.venv\Scripts\python.exe -m app.cli ingest-kanjivg --replace
.\.venv\Scripts\python.exe -m app.cli link-kanji-words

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
| 2026-11-29 | Phase 1A implemented: git baseline, FastAPI/SQLite backend, JMdict ingest, dictionary/vocab APIs, frontend rewire, strict/lint/build/tests green. Committed as `6ab5b48`. |
| 2026-11-29 | Phase 2 implemented: romaji→hiragana search, 5 new tests (20 total), standalone Dictionary view with detail panel. Committed as `828e531`. |
| 2026-11-29 | Phase 3 implemented: KANJIDIC2 + KanjiVG ingest, 13,108 kanji / 6,431 SVGs / 505,645 word links, kanji API + UI, 25 tests. Committed. |
| 2026-11-29 | All commits re-authored to `Abhii505`; hashes rewritten (`65d314d`, `6ab5b48`, `828e531`, Phase 3). Remote not yet force-pushed. |
