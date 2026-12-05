# Session State — Kotoba Everywhere

> **This is the file a new session reads first.** It records where we started, what is done, where we halted, and the next action. Update it at the end of every working session.

| | |
|---|---|
| **Last updated** | 2026-12-03 |
| **Current phase** | Phase 8 (External enrichment) — **code committed as `05a433f`; docs sync follows**. Phase 7 (`ea23ad3`), Phase 6 (`afd3b45`), Phase 5 (`d531a53`), and the N5 Practice Tests side track (`f386e0f`) are committed and pushed. |
| **Next phase** | Phase 9 is not started. Review Phase 8 in the browser, then choose the next phase explicitly. |
| **Halt point** | Phase 8 provider abstraction, TTL cache, Jotoba word/kanji and Jisho word adapters, `/api/providers/*`, opt-in Dictionary/Kanji enrichment UI, fresh-migration fix, and migration `0006_provider_cache` are committed as `05a433f`. 60 backend tests, lint, and build pass. Real DB is upgraded to `0006_provider_cache`; provider cache is empty after smoke cleanup. No user vocab/cards/reviews/attempts yet. |
| **Full context** | `docs/KOTOBA_EVERYWHERE.md` |
| **Rules for agents** | `AGENTS.md` (project root) and `E:\trying apis\AGENTS.md` |

---

## Where we are

- Project: `E:\trying apis\KOTOBA DECK\kotoba-deck` (React 19 + TS + Vite + Tailwind).
- Git repo initialized; baseline commit `65d314d` (`chore: baseline audit and handoff docs`). Phase 1A `6ab5b48`, Phase 2 `828e531`, Phase 3 `1fec8f5`, Phase 4 `90a6fd7`, and Phase 5 `d531a53` are committed and pushed to `origin/master`. All commits were re-authored to `Abhii505 <195654307+Abhii505@users.noreply.github.com>`. Phase 5 docs followed in `3354c58` and `5925393`; `master` was synced at `5925393` before the N5 side track. The N5 Practice Tests side track is committed as `f386e0f`; docs synced at `d0b13c6`. Phase 6 is committed as `afd3b45`; Phase 6 docs synced at `947eec2` and corrected at `806317d`. Phase 7 is committed as `ea23ad3`. Phase 8 code is committed as `05a433f`; docs sync follows.
- Backend: `backend/` FastAPI + SQLAlchemy 2 + Alembic + SQLite. Venv at `backend/.venv` (Python 3.12 via uv).
- Dictionary DB: `backend/data/kotoba.db` (~279 MB, git-ignored), loaded from `JMdict_e.gz`, `kanjidic2.xml.gz`, and `kanjivg-all.zip`. Tatoeba `.tsv.bz2` files live in `backend/data/tatoeba/` (git-ignored). OpenJLPT `n5.json`–`n1.json` live in `backend/data/openjlpt/` (git-ignored).
- Kanji data: 13,108 KANJIDIC2 entries; 6,431 base KanjiVG SVGs in `backend/data/kanjivg/` (git-ignored); 37,532 components; 505,645 word→kanji links.
- Frontend: `DictionaryPanel` calls local `/api/dict/search`; standalone **Dictionary**, **Kanji**, **Sentences**, **Vocabulary Vault**, **Flashcards**, and **N5 Tests** views are in the sidebar. The Sentence Lab shows token ruby, clickable dictionary links, translations, and one-click vocabulary extraction. Phrase status clicks upsert to `/api/vocab` while still caching in `localStorage`. The allorigins/Jisho path is gone.
- Quality: `strict` enabled; `npm run lint`, `npm run build`, and `npm run backend:test` (60 tests) all pass. Migrations `0002_vocab_vault`, `0003_srs_cards`, `0004_practice_tests`, `0005_sentence_lab`, and `0006_provider_cache` are applied to the real DB. The real DB contains 126 imported N5 practice tests, 0 practice attempts, 10,659 sentence rows (5,000 Japanese + 5,659 English), 74,174 Japanese tokens, 5,737 sentence links, and 7,687 JLPT-labeled dictionary entries.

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

## What was done (Phase 4 — Vocabulary Vault)

1. **Schema** — added `vocab_collections` join table; `VocabItem` now has `collections` and `tags` relationships. `Collection` and `Tag` have reverse relationships. Migration `0002_vocab_vault` uses `Base.metadata.create_all` so it is safe for fresh and existing DBs.
2. **Vocab API** — `POST /api/vocab` upserts by surface and only updates explicitly supplied fields, so status-only writes preserve notes/favourites. Added `GET /api/vocab` filters (`state`, `favorite`, `collection_id`, `tag`, `q`, `limit`, `offset`), `GET/PATCH/DELETE /api/vocab/{id}`, and `DELETE /api/vocab` (reset progress).
3. **Collections/tags API** — `GET/POST/PATCH/DELETE /api/collections` and `/api/tags`, with case-insensitive duplicate protection and association cleanup on delete.
4. **Versioned transfer** — `GET /api/vocab/export` emits v3 with collection metadata and per-item collection/tag names; `POST /api/vocab/import` restores v3 (and accepts v2-shaped items). Legacy import remains available.
5. **Frontend** — new **Vocabulary Vault** sidebar view: add/search/filter words, state/favourite editing, notes, collection checkboxes, comma-separated tags, collection/tag management, v3 export/import, and an explicit **Browser progress** import button. Phrase status buttons now upsert to the DB; API statuses hydrate `localStorage` on load.
6. **Tests** — new `tests/test_vocab_vault.py` covers upsert preservation, collections/tags/filters, v3 round-trip, validation, delete, and reset. Suite: **29 passed**.

## What was done (Phase 5 — Flashcards & SRS)

1. **Scheduler** — `backend/app/services/srs.py` implements deterministic SM-2: ratings `1/2/3/4` map to quality `1/3/4/5`; failed reviews (`q<3`) reset reps, increment lapses, and reschedule +10 minutes; successful intervals are `1 day`, `6 days`, then `round(interval × previous_ease)`; ease is adjusted per quality and floored at `1.3`.
2. **Schema/migration** — `Card` gained a unique `(vocab_item_id, format)` index and `ix_cards_due_at`; migration `0003_srs_cards` is applied to the real DB. Legacy `due_at IS NULL` cards are treated as due.
3. **SRS API** — `GET/PUT /api/srs/settings`, `GET /api/srs/stats`, `GET /api/srs/queue`, `GET /api/srs/cards`, `POST /api/srs/cards`, `POST /api/srs/cards/from-vault`, `GET /api/srs/cards/{id}`, `PATCH /api/srs/cards/{id}`, `DELETE /api/srs/cards/{id}`, `POST /api/srs/cards/{id}/review`, `GET /api/srs/reviews`.
4. **Frontend** — new **Flashcards** sidebar view with queue, stats, daily-target editing, reveal/rating flow, recent review history, and **Cards from Vault** generation. The Vault editor can add a `recall`, `recognition`, or `production` card for the selected word.
5. **Tests** — `tests/test_srs_schedule.py` covers deterministic scheduling vectors; `tests/test_srs_api.py` covers card creation, from-vault generation, queue, review, stats, settings, history, validation, and deletion. Suite: **36 passed**.

## What was done (N5 Practice Tests side track)

1. **Source** — JTest4You WordPress REST API: N5 grammar (26), vocabulary (24), kanji (19), listening (43), reading (14) = **126 posts**. The user confirmed permission to import; the UI links every test back to its original page.
2. **Importer** — `backend/app/services/ingest_jtest4you.py` fetches the N5 categories with the stdlib HTTP client (the site returns 403 to some HTTP clients), parses question blocks, radio options, answer keys, explanations, audio/image URLs, reading fallbacks, and new-word lists. Media stays remote and is not copied into the repo. CLI: `python -m app.cli import-jtest4you-n5` (optional `--limit`).
3. **Schema/migration** — `PracticeTest` and `PracticeAttempt`; migration `0004_practice_tests` creates `practice_tests` and `practice_attempts`. Tests are upserted by `(source, source_id)`.
4. **API** — `GET /api/practice/tests` (summary, attempts, best score), `GET /api/practice/tests/{id}` (blocks with answers/explanations stripped), `POST /api/practice/tests/{id}/submit` (scores answers, records an attempt, returns per-question feedback and best score).
5. **Frontend** — new **N5 Tests** sidebar view: category filters, test list, best/attempt stats, text/audio/image/question blocks, answer selection, submit/results, correct-answer feedback, new words, retry, and original-source links.
6. **Tests** — `tests/test_practice_import.py` covers radio, reading fallback, and listening media parsing; `tests/test_practice_api.py` covers list/detail answer hiding, scoring, attempt persistence, and 404s. Suite: **42 passed**.

## What was done (Phase 6 — Sentence Laboratory)

1. **Source** — Tatoeba Japanese/English sentence and link exports (`jpn_sentences`, `eng_sentences`, `jpn-eng_links`) under CC BY 2.0 FR. Files are downloaded into `backend/data/tatoeba/` and git-ignored.
2. **Tokenization** — `backend/app/services/tokenize.py` uses SudachiPy (`SplitMode.C`) for surface, dictionary form, hiragana reading, and POS. Content-token extraction covers nouns, pronouns, verbs, adjectives, 形状詞, adverbs, 連体詞, conjunctions, and interjections. Particles, auxiliaries, punctuation, and whitespace are not linked.
3. **Dictionary linking** — Entry candidates are matched by surface, lemma, and reading. The linker prefers dictionary POS matches (e.g. 代名詞 → pronoun), then exact forms, primary forms, and `common_rank`, so kana like きみ resolves to 君 rather than 気味.
4. **Schema/migration** — `sentence_tokens` gained `pos` plus indexes on sentence language, token entry, token lemma, and unique `(sentence_id, ord)`. Migration `0005_sentence_lab` is applied to the real DB.
5. **Importer** — `backend/app/services/ingest_tatoeba.py` streams TSV/BZ2 files, upserts Japanese and English rows, links translations, tokenizes in batches, and links dictionary entries. CLI: `python -m app.cli ingest-tatoeba --limit 5000 --replace`.
6. **API** — `GET /api/sentences` (search over Japanese text, English translations, and token surfaces/lemmas; random/limit/offset), `GET /api/sentences/{id}` (tokens, readings, dictionary entries, translations), and `POST /api/sentences/{id}/extract` (add content words to the Vault).
7. **Frontend** — new **Sentences** sidebar view: search/random, sentence list, token-level ruby, clickable dictionary links, translations, Tatoeba attribution, linked-token counts, and **Add words to Vault**.
8. **Data/tests** — 5,000 Japanese sentences (plus 5,659 English translations) imported: 74,174 tokens and 5,737 links. `tests/test_sentences.py` covers tokenizer output, TSV import, POS-aware linking, particle skipping, search/detail, extraction, and 404s. Suite: **47 passed**.

## What was done (Phase 7 — JLPT Dashboard)

1. **JLPT source** — selected OpenJLPT (CC BY-SA 4.0), which is built from Jonathan Waller's community lists and maps vocabulary to JMdict `ent_seq`. The Japan Foundation publishes no official post-2010 vocabulary lists, so levels are approximate.
2. **Dataset** — downloaded `n5.json`–`n1.json` into `backend/data/openjlpt/` (git-ignored). 7,811 raw rows; 11 rows lacked `jmdict_id`; 7,687 unique JMdict entries after collapsing duplicates. Duplicate IDs across levels use the easiest level (N5 > N4 > N3 > N2 > N1).
3. **Importer** — `backend/app/services/ingest_jlpt.py` maps OpenJLPT `jmdict_id` to `dict_entries.source_id`, supports `replace`, and reports assigned/unchanged/missing/skipped plus per-level counts. CLI: `python -m app.cli ingest-jlpt --path data\openjlpt --replace`.
4. **Real DB** — 7,687 entries labeled: N5 669, N4 626, N3 1,628, N2 1,726, N1 3,038. No schema migration was needed; `dict_entries.jlpt` already existed.
5. **Stats API** — new `backend/app/routers/stats.py` with `GET /api/stats/summary` (vocab states, cards/due, all-time accuracy, today, streaks, practice totals, 30-day activity, labeled/unlabeled counts) and `GET /api/stats/jlpt` (per-level dictionary/vocab/card/review/practice stats plus category accuracy).
6. **Frontend** — the **JLPT Dashboard** sidebar view now shows summary `StatCard`s, N5–N1 progress rows with dictionary coverage and due counts, weakest practice categories, a 30-day activity chart, and the original local phrase-deck stats below. It handles loading/error/empty states without synchronous effect `setState`.
7. **Tests** — `tests/test_jlpt_import.py` covers labeling, easiest-level duplicates, missing IDs, and replace; `tests/test_stats.py` covers summary reconciliation, 30-day activity, per-level splits, and category accuracy. Suite: **52 passed**.

## What was done (Phase 8 — External enrichment, committed `05a433f`)

1. **Provider abstraction** — `backend/app/services/providers/` contains a shared HTTP helper, base types, TTL cache, manager, Jotoba adapter, and Jisho adapter. Core local search never calls a provider.
2. **Jotoba** — word lookup via `POST /api/app/words` and kanji lookup via `POST /api/app/kanji`; parses furigana, common flag, JLPT, glosses, POS, pitch accents, kanji readings, parts, and similar kanji.
3. **Jisho** — word lookup via `GET /api/v1/search/words`; parses forms, readings, common flag, JLPT tags, glosses, and POS. It intentionally does **not** ship the hard-coded anonymous session cookie found in the reverse-engineering client.
4. **Cache and limits** — `provider_cache` stores JSON payloads with TTL; requests have a timeout and response-size cap; providers are individually disableable with environment flags. Cache can be cleared with `DELETE /api/providers/cache`.
5. **API** — new `backend/app/routers/providers.py` with `GET /api/providers`, `GET /api/providers/word`, `GET /api/providers/kanji/{literal}`, and `DELETE /api/providers/cache`. Errors distinguish disabled (409), unsupported (400), and upstream failure (502).
6. **UI** — Dictionary detail has an opt-in external enrichment panel with provider selection; Kanji detail has an opt-in “Enrich with Jotoba” panel. Both show attribution and cached status, and local data remains primary.
7. **Migration fix** — `0005_sentence_lab` now checks for the `pos` column before adding it; new migration `0006_provider_cache` adds a cache expiry index. A fresh `init-db` now reaches `0006_provider_cache`.
8. **Tests** — `tests/test_migrations.py` upgrades an empty database to head; `tests/test_providers.py` covers status, Jotoba parsing/caching, Jisho parsing, disabled providers, unsupported kanji, unknown provider, and cache clearing. Suite: **60 passed**.

## Verified behaviour

- Japanese lookup: `食べる` → 食べる; `たべる` → 食べる; `ネコ` → 猫; `語学校` → 日本語学校.
- English lookup: `to eat` → 食べる; `food` → 食品.
- Romaji lookup: `taberu` → 食べる; `neko` → 猫; `sushi` → 寿司; `kanpai` → 乾杯; `gakkou` → 学校; `toukyou` → 東京.
- Kanji lookup: `猫` → 11 strokes, radical ⺨, components ⺨/犬/苗/艹/艸/田, 6 linked words; `日` → radical 日; `食` → radical 食; `𠮟` (astral plane) → radical 口, 3 linked words.
- Warm local latency: Japanese exact 12–80 ms; English exact gloss ~50 ms after the expression index; romaji 12–46 ms; kanji detail/words ~10–30 ms.
- Sentence search: `猫` → 677 results; English `cats` → 1 result; sentence detail returns tokens, readings, translations, and linked entries.
- Sentence linking: `きみ` → 君 (pronoun), not 気味; particle `に` is intentionally unlinked.
- Tatoeba import (5,000): 5,000 Japanese sentences, 5,659 English translations, 5,737 links, 74,174 tokens, 34,532 linked tokens in ~25 s.
- `npm run backend:test` → 60 passed.
- `npm run build` → succeeds; `npm run lint` → clean.
- Alembic: `0006_provider_cache (head)`; a fresh `init-db` succeeds, the `sentence_tokens.pos` guard works, and the provider-cache expiry index exists in the real DB.
- Provider smoke (real network): Jotoba returned 2 words and 1 kanji for `猫`; Jisho returned 3 words. Test cache entries were cleared afterward.
- Provider disabled path: `KOTOBA_PROVIDER_JISHO_ENABLED=0` returns 409 with no external call.
- Dashboard smoke (real DB): `/api/stats/summary` returns 30 activity days, 0 reviews/attempts, 7,687 labeled entries; `/api/stats/jlpt` returns N5 669 / N4 626 / N3 1,628 / N2 1,726 / N1 3,038 dictionary words and 126 N5 practice tests.
- SRS smoke (real DB): `cards=0 due=0 target=20 queue=0`.
- N5 import smoke: 126 tests imported, 0 skipped, 0 errors; 988 question blocks, 220 audio, 266 images; category counts 26/24/19/43/14; 0 malformed question blocks. Reading and early listening sets have 5–10 questions each.
- Practice API smoke: list returns 126 tests with correct category counts; detail returns blocks without answers; submit/attempt flow covered by tests.
- Vite proxy verified: `/api/health`, dictionary search, `/api/kanji/猫`, and `/api/kanji/猫/svg` all work through `http://localhost:5173`.

## Halt point / pending

- **Phase 5 (`d531a53`) and the N5 Practice Tests side track (`f386e0f`) are committed and pushed.** `master` is synced at `806317d`.
- **Phase 6 is committed and pushed (`afd3b45`).** Migration `0005_sentence_lab` is applied; the real DB has 5,000 Japanese sentences.
- **Phase 7 is committed and pushed (`ea23ad3`).** OpenJLPT labels are applied to the real DB; 52 tests, lint, and build passed.
- **Phase 8 code is committed as `05a433f`.** Provider abstraction, cache, Jotoba/Jisho adapters, `/api/providers/*`, opt-in UI, migration fix, and `0006_provider_cache` are present; 60 tests, lint, and build pass. Real DB is at `0006_provider_cache` and the provider cache was cleared after smoke testing.
- Phase 8 UI has not been manually reviewed in a live browser yet. The Dictionary/Kanji enrichment buttons are opt-in and should be checked with providers both enabled and disabled.
- `backend/data/tatoeba/`, the `.bz2` exports, and `backend/data/openjlpt/` are git-ignored. Only the 5,000-sentence Tatoeba sample is imported; use `--limit 0` for the full export.
- Legacy backup import was not auto-run. Browser statuses can be imported explicitly from the Vault; phrase status clicks now write to the DB.
- KanjiVG variant diagrams (`-Kaisho`, `-VtLst`, etc.) are not imported; only the base SVG per character.
- Romaji long vowels (`tokyo`, `kyoto`, `osaka`) are not expanded to `う`; use kana or `toukyou` style.
- Manual browser check of the Vault, Flashcards, N5 Tests, and Sentence Lab views is still worthwhile.
- N5 imported media uses remote JTest4You URLs; if the site blocks requests, audio/image blocks may not render offline.
- Tatoeba attribution (CC BY 2.0 FR) is shown in the Sentence Lab detail; keep it visible.

## Next action

1. Manual browser review of Phase 8: Dictionary enrich (Jotoba/Jisho), Kanji enrich (Jotoba), cached badge, disabled-provider errors, and attribution.
2. Push the Phase 8 code commit and this docs sync; verify `origin/master` matches local `master`.
3. Manual browser review of the JLPT Dashboard remains worthwhile: summary cards, N5–N1 rows, weak categories, activity chart, local phrase deck.
4. Add user study data (Vault words/cards or practice attempts) to verify live dashboard reconciliation.
5. Keep this file and the status lines in `AGENTS.md`/`README.md` current after every commit/push.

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
.\.venv\Scripts\python.exe -m app.cli import-jtest4you-n5
.\.venv\Scripts\python.exe -m app.cli ingest-tatoeba --limit 5000 --replace
.\.venv\Scripts\python.exe -m app.cli ingest-jlpt --path data\openjlpt --replace

# Frontend (from repo root)
npm run dev
npm run lint
npm run build
```

## Open decisions

- [ ] Keep `E:\Bots\KOTOBA DECK` or archive it?
- [ ] Move SQLite/data outside the repo for distribution?
- [x] JLPT source and labeling: OpenJLPT / Jonathan Waller levels imported into `dict_entries.jlpt`.
- [ ] Optional manual JLPT override UI for words whose community level looks wrong.
- [ ] First enrichment provider: Jotoba (recommended) or Jisho.
- [x] localStorage → API cutover: DB is now the durable source; `localStorage` remains a cache/fallback.

## Changelog

| Date | Change |
|---|---|
| 2026-11-28 | Phase 0 audit complete; rae Jisho + Jotoba captures; report and handoff docs written. |
| 2026-11-29 | Phase 1A implemented: git baseline, FastAPI/SQLite backend, JMdict ingest, dictionary/vocab APIs, frontend rewire, strict/lint/build/tests green. Committed as `6ab5b48`. |
| 2026-11-29 | Phase 2 implemented: romaji→hiragana search, 5 new tests (20 total), standalone Dictionary view with detail panel. Committed as `828e531`. |
| 2026-11-29 | Phase 3 implemented: KANJIDIC2 + KanjiVG ingest, 13,108 kanji / 6,431 SVGs / 505,645 word links, kanji API + UI, 25 tests. Committed as `1fec8f5` and pushed. |
| 2026-11-29 | All commits re-authored to `Abhii505`; hashes rewritten (`65d314d`, `6ab5b48`, `828e531`, `1fec8f5`). Remote force-pushed and verified. |
| 2026-11-30 | Phase 4 implemented: vocab collections/tags schema + migration, full vocab/collection/tag API, v3 export/import, Vocabulary Vault UI, DB status sync, 29 tests. Committed as `90a6fd7` and pushed. |
| 2026-12-01 | Phase 5 implemented: deterministic SM-2 scheduler, SRS schema/indexes + migration `0003_srs_cards`, full `/api/srs/*` API, Flashcards UI, Vault add-card actions, 36 tests. Committed as `d531a53` and pushed. |
| 2026-12-01 | N5 Practice Tests side track: JTest4You importer, `PracticeTest`/`PracticeAttempt` + migration `0004_practice_tests`, practice API, N5 Tests UI, 6 new tests (42 total). 126 tests imported into the real DB. Committed as `f386e0f` and pushed. |
| 2026-12-02 | Phase 6 Sentence Laboratory: Sudachi tokenizer, Tatoeba importer, migration `0005_sentence_lab`, `/api/sentences/*`, Sentence Lab UI, POS-aware dictionary linking, 5 new tests (47 total), 5,000 Japanese sentences imported. Committed as `afd3b45` and pushed. |
| 2026-12-03 | Phase 7 JLPT Dashboard: OpenJLPT importer/CLI, 7,687 dictionary entries labeled N5–N1, `/api/stats/summary` + `/api/stats/jlpt`, dashboard UI with streak/accuracy/weak categories/30-day activity, 5 new tests (52 total). Committed as `ea23ad3` and pushed. |
| 2026-12-03 | Phase 8 External enrichment (code `05a433f`): provider abstraction, TTL cache, Jotoba word/kanji and Jisho word adapters, `/api/providers/*`, opt-in Dictionary/Kanji UI, fresh-migration fix, `0006_provider_cache`, 8 new tests (60 total). |
