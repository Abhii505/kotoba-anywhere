# Session State — Kotoba Everywhere

> **This is the file a new session reads first.** It records where we started, what is done, where we halted, and the next action. Update it at the end of every working session.

| | |
|---|---|
| **Last updated** | 2026-11-28 |
| **Current phase** | Phase 0 (audit) — **complete** |
| **Next phase** | Phase 1A (data safety + local dictionary slice) — **awaiting user approval** |
| **Halt point** | Planning/research only. No implementation. No Kotoba Deck source files modified. |
| **Full context** | `docs/KOTOBA_EVERYWHERE.md` |
| **Rules for agents** | `AGENTS.md` (project root) and `E:\trying apis\AGENTS.md` |

---

## Where we started

- Project: `E:\trying apis\KOTOBA DECK\kotoba-deck` (React 19 + TS + Vite + Tailwind).
- Duplicate: `E:\Bots\KOTOBA DECK\kotoba-deck` — byte-identical at audit time.
- No git repo. No backend. No tests. All user data lives in browser `localStorage`.
- Goal: evolve Kotoba Deck into Kotoba Everywhere without losing data or rewriting working features.

## What was done this session

1. **Audited the repo** — structure, stack, 485-line `src/App.tsx`, 73 phrases in `src/data.ts`, localStorage keys, Jisho-via-allorigins proxy, `Intl.Segmenter` tokenizer.
2. **Ran checks** — `npm run lint` → 14 errors / 2 warnings; `tsc --noEmit` passes; `strict` is off; no tests.
3. **Used the reverse-api-engineer skill for real**:
   - Fixed SDK auth blocker by writing `~/.reverse-api/config.json` = `{"sdk":"opencode"}` (user approved).
   - Run `af4c6bd4361d` → Jisho client (`ok`, $0).
   - Run `e674855b690a` → Jotoba client (`ok`, $0).
   - Verified both clients by executing them; also verified Jisho, Jotoba, Tatoeba and dataset sizes directly.
4. **Produced the full report** at `docs/KOTOBA_EVERYWHERE.md` (audit, migration matrix, architecture, schema, API, rae findings, licensing, roadmap, first milestone).
5. **Wrote handoff docs** — this file, `AGENTS.md`, workspace pointer `E:\trying apis\AGENTS.md`.

## Verified research (do not redo unless asked)

| Source | Endpoint / artifact | Status |
|---|---|---|
| Jisho | `GET https://jisho.org/api/v1/search/words?keyword=&page=` | ✅ works, 10–20/page |
| Jotoba | `POST https://jotoba.de/api/app/words`, `/api/app/kanji`, `/api/suggestion` | ✅ works, no auth |
| Tatoeba | `GET https://api.tatoeba.org/v1/sentences?q=&lang=&sort=relevance` | ✅ works, 50/page |
| JMdict_e.gz | 10,619,231 bytes | ✅ |
| kanjidic2.xml.gz | 1,488,573 bytes | ✅ |
| Tatoeba JP sentences | 3,419,139 bytes (bz2) | ✅ |
| KanjiVG r20260714 | 21.6 MB all-SVG zip | ✅ |

## Where we halted

- **No implementation started.** No changes to `src/`, `package.json`, configs, or data.
- Only docs were added (`docs/`, `AGENTS.md`) plus rae artifacts outside the project.
- The user has **not** yet exported `kotoba_deck_backup.json` from the running app. This is the first thing to do before any migration.

## Next action (after user approval)

1. Ask the user to open the current app and click **Export Backup**; store `kotoba_deck_backup.json` outside the repo.
2. `git init` in `kotoba-deck`; commit the untouched baseline.
3. Scaffold `backend/` (FastAPI + SQLAlchemy + Alembic + SQLite); create schema from §6.
4. Ingest `JMdict_e.gz`; build FTS index.
5. Implement `/api/dict/search`, `/api/dict/entries/{id}`, `/api/vocab/import/legacy`.
6. Rewire `DictionaryPanel` to the backend; keep Jisho enrichment behind a flag.
7. Enable `strict`, fix lint errors, add first pytest/Vitest suites.

## Open decisions

- [ ] Approve Phase 1A?
- [ ] Keep one working copy and archive `E:\Bots\KOTOBA DECK`?
- [ ] Where should the SQLite DB and downloaded datasets live (project `data/`, or a user dir)?
- [ ] Generate a `.docx` copy of the report as well?
- [ ] First enrichment provider: Jotoba (recommended) or Jisho?

## Changelog

| Date | Change |
|---|---|
| 2026-11-28 | Phase 0 audit complete; rae Jisho + Jotoba captures; report and handoff docs written. |
