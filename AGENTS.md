# AGENTS.md — Kotoba Everywhere

Read this first in every new session. It is the durable memory for this project.

## What this is

Evolution of **Kotoba Deck** (React 19 + TypeScript + Vite + Tailwind, localStorage) into **Kotoba Everywhere**, a Japanese learning platform.

- **Status:** Phases 1A–5 (`6ab5b48`, `828e531`, `1fec8f5`, `90a6fd7`, `d531a53`, docs `3354c58`/`5925393`) are committed and pushed. Phase 5 adds deterministic SM-2, card queue, 4 ratings, review history, daily target, and the Flashcards UI. The N5 Practice Tests side track (JTest4You importer, `/api/practice/*`, N5 Tests UI, 126 imported tests) is committed as `f386e0f` and pushed. **Phase 6 (Sentence Laboratory) is committed and pushed as `afd3b45`:** Tatoeba importer, Sudachi tokenizer with furigana/dictionary links, `/api/sentences/*`, migration `0005_sentence_lab`, Sentence Lab UI, 47 tests, lint/build green, 5,000 Japanese sentences imported. **Phase 7 (JLPT Dashboard) is committed and pushed as `ea23ad3`:** OpenJLPT N5–N1 labels (7,687 entries), `ingest-jlpt` CLI, `/api/stats/summary` + `/api/stats/jlpt`, dashboard UI, 52 tests, lint/build green. **Phase 8 (External enrichment) is committed and pushed as `05a433f`:** provider abstraction, provider cache, Jotoba word/kanji and Jisho word adapters, `/api/providers/*`, opt-in Dictionary/Kanji enrichment UI, fresh-migration fix (`0005` guard + `0006_provider_cache`), 60 tests, lint/build green. **Phase 9A/9B (Guided roadmap foundation) is committed and pushed as `394933d`:** plan/progress services, `RoadmapProgress` + `0007_roadmap_progress`, `/api/roadmap/*`, Today/Roadmap/Onboarding UI, practice deep-linking, honest N4–N2 availability gaps, 63 tests, lint/build green; docs synced at `bb7c6ca`. Phase 9C content expansion is not started and needs source/licence decisions. Legacy browser progress was not auto-imported; the Vault has an explicit import button. **The editorial ink & vermilion UI overhaul is committed as `0339a0f`:** new palette/fonts/atmosphere, responsive shell, per-view watermarks, serif headings, square panels, Dictionary search hero, Vault empty archive panel, and Study recall kicker; 63 tests, lint/build green, desktop and mobile captures clean.
- **Halt point + next action:** `docs/SESSION_STATE.md`
- **Full report:** `docs/KOTOBA_EVERYWHERE.md`

## Read order

1. `docs/SESSION_STATE.md` — current phase, halt point, next action, open decisions.
2. `docs/KOTOBA_EVERYWHERE.md` — audit, architecture, schema, rae findings, licensing, roadmap.
3. `src/App.tsx`, `src/data.ts`, `package.json` — the actual app (read before changing).

Do **not** re-run the audit or the rae captures unless the user asks; the verified results are recorded.

## Hard rules

- **Preserve user data.** The real data is in browser `localStorage` (`kotoba_vocab`, `kotoba_dict_cache`). The user must export `kotoba_deck_backup.json` from the app before any migration.
- **Phases 1A–9B are committed and pushed; Phase 9A/9B code is `394933d`, and the UI overhaul is `0339a0f`.** Do not start Phase 9C or later without explicit approval.
- **Never commit, amend, or push unless the user explicitly asks.** Baseline `65d314d`, Phases 1A–5 (`6ab5b48`, `828e531`, `1fec8f5`, `90a6fd7`, `d531a53`), the N5 side track (`f386e0f`), Phase 6 (`afd3b45`), Phase 7 (`ea23ad3`), and Phase 8 (`05a433f`) are committed and pushed. Phase 9A/9B is committed and pushed as `394933d`; the editorial UI overhaul is committed as `0339a0f`. All commits must use `Abhii505 <195654307+Abhii505@users.noreply.github.com>`.
- **Update durable docs after every commit/push without asking.** Keep `docs/SESSION_STATE.md`, `AGENTS.md`, and status lines in `README.md`/`docs/KOTOBA_EVERYWHERE.md` current, then commit and push the doc update automatically.
- **Local-first.** JMdict/KANJIDIC2/Tatoeba/KanjiVG in SQLite. External APIs are optional enrichment, never a core dependency.
- **Never ship** the `api.allorigins.win` CORS proxy or hard-coded session cookies.
- **Respect licences:** EDRDG CC BY-SA 4.0, Tatoeba CC BY 2.0 FR, KanjiVG CC BY-SA 3.0, OpenJLPT CC BY-SA 4.0. Add attribution ("About / Sources") and keep datasets updated.
- **Use the reverse-api-engineer skill** for API research; never claim research you did not run.
- **Keep the existing identity:** dark `deck.*` palette, `font-jp`, and reusable components (`SidebarBtn`, `Flashcard`, `InteractiveWord`, `StatusBtn`, `StatCard`).
- **No AI/cloud/paid services** for core features. Runs comfortably on a normal Windows laptop.
- **Do not overengineer.** Follow the phased roadmap; one phase at a time.

## Verified research (recorded, do not redo)

| Source | Endpoint | Notes |
|---|---|---|
| Jisho | `GET https://jisho.org/api/v1/search/words?keyword=&page=` | public, 10–20/page |
| Jotoba | `POST https://jotoba.de/api/app/words` · `/api/app/kanji` · `/api/suggestion` | public, no auth; best enrichment |
| Tatoeba | `GET https://api.tatoeba.org/v1/sentences?q=&lang=&sort=relevance` | official, 50/page |
| EDRDG | JMdict_e.gz (10.6 MB), kanjidic2.xml.gz (1.49 MB) | CC BY-SA 4.0 |
| KanjiVG | r20260714 all-SVG zip (21.6 MB) | CC BY-SA 3.0 |

rae runs: `af4c6bd4361d` (Jisho), `e674855b690a` (Jotoba) — both `ok`, cost $0.
Generated clients: `~/.reverse-api/runs/scripts/<run_id>/api_client.py`.

## Environment

- rae `0.16.0`; `~/.reverse-api/config.json` = `{"sdk":"opencode"}` (free model, $0/run)
- Node `22.16.0`; Python `3.14.0` default; backend venv uses Python `3.12` (`E:\PYTHON\python.exe`) via `uv`
- Git repo initialized; baseline `65d314d`; all commits authored by `Abhii505`
- Working copy: `E:\trying apis\KOTOBA DECK\kotoba-deck`
- Duplicate (byte-identical at audit): `E:\Bots\KOTOBA DECK\kotoba-deck` — keep one, archive the other
- Backend: `backend/` (FastAPI + SQLAlchemy + Alembic + SQLite); DB `backend/data/kotoba.db` (~279 MB, ignored)
- Datasets: `backend/data/JMdict_e.gz`, `kanjidic2.xml.gz`, `kanjivg-all.zip` (ignored); extracted SVGs in `backend/data/kanjivg/` (ignored); Tatoeba `jpn_sentences.tsv.bz2`, `eng_sentences.tsv.bz2`, `jpn-eng_links.tsv.bz2` in `backend/data/tatoeba/` (ignored); OpenJLPT `n5.json`–`n1.json` in `backend/data/openjlpt/` (ignored)
- Sentence tokenization: SudachiPy `0.7.0` + `sudachidict_core` `20261015` installed in `backend/.venv`; declared in `backend/requirements.txt`
- Enrichment env flags: `KOTOBA_PROVIDER_JOTOBA_ENABLED`, `KOTOBA_PROVIDER_JISHO_ENABLED` (default on, calls only on explicit user action), `KOTOBA_PROVIDER_TIMEOUT`, `KOTOBA_PROVIDER_JOTOBA_TTL`, `KOTOBA_PROVIDER_JISHO_TTL`; cache lives in `provider_cache`.

## Commands

```powershell
Set-Location 'E:\trying apis\KOTOBA DECK\kotoba-deck'
npm run dev                 # frontend on localhost:5173
npm run backend             # API on 127.0.0.1:8000 (Vite proxies /api)
npm run backend:test        # pytest (63 tests)
npm run lint
npm run build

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

# rae preflight (no browser, no cost)
reverse-api-engineer agent -p "<goal>" -u "<url>" --dry-run --headless
```

## Next action

See `docs/SESSION_STATE.md` → **Next action**. Phase 9A/9B guided roadmap is committed and pushed as `394933d`; the editorial UI overhaul is committed as `0339a0f`. Do not start Phase 9C without explicit approval; it is blocked on N4–N2 source/licence decisions and verified kanji N-level mapping.
