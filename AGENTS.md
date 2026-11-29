# AGENTS.md — Kotoba Everywhere

Read this first in every new session. It is the durable memory for this project.

## What this is

Evolution of **Kotoba Deck** (React 19 + TypeScript + Vite + Tailwind, localStorage) into **Kotoba Everywhere**, a Japanese learning platform.

- **Status:** Phase 1A (local dictionary slice) committed as `3aef861`. Phase 2 (Universal Dictionary: romaji search + standalone Dictionary view) implemented and verified; **uncommitted**. Legacy backup import was skipped by the user.
- **Halt point + next action:** `docs/SESSION_STATE.md`
- **Full report:** `docs/KOTOBA_EVERYWHERE.md`

## Read order

1. `docs/SESSION_STATE.md` — current phase, halt point, next action, open decisions.
2. `docs/KOTOBA_EVERYWHERE.md` — audit, architecture, schema, rae findings, licensing, roadmap.
3. `src/App.tsx`, `src/data.ts`, `package.json` — the actual app (read before changing).

Do **not** re-run the audit or the rae captures unless the user asks; the verified results are recorded.

## Hard rules

- **Preserve user data.** The real data is in browser `localStorage` (`kotoba_vocab`, `kotoba_dict_cache`). The user must export `kotoba_deck_backup.json` from the app before any migration.
- **Phase 1A and Phase 2 are approved.** Do not start Phase 3 or later without explicit approval.
- **Never commit, amend, or push unless the user explicitly asks.** Baseline `f201e62` and Phase 1A `3aef861` are committed; Phase 2 changes are uncommitted.
- **Local-first.** JMdict/KANJIDIC2/Tatoeba/KanjiVG in SQLite. External APIs are optional enrichment, never a core dependency.
- **Never ship** the `api.allorigins.win` CORS proxy or hard-coded session cookies.
- **Respect licences:** EDRDG CC BY-SA 4.0, Tatoeba CC BY 2.0 FR, KanjiVG CC BY-SA 3.0. Add attribution ("About / Sources") and keep datasets updated.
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
- Git repo initialized; baseline `f201e62`
- Working copy: `E:\trying apis\KOTOBA DECK\kotoba-deck`
- Duplicate (byte-identical at audit): `E:\Bots\KOTOBA DECK\kotoba-deck` — keep one, archive the other
- Backend: `backend/` (FastAPI + SQLAlchemy + Alembic + SQLite); DB `backend/data/kotoba.db` (~247 MB, ignored)
- Datasets: `backend/data/JMdict_e.gz` (ignored); KANJIDIC2/Tatoeba/KanjiVG not downloaded yet

## Commands

```powershell
Set-Location 'E:\trying apis\KOTOBA DECK\kotoba-deck'
npm run dev                 # frontend on localhost:5173
npm run backend             # API on 127.0.0.1:8000 (Vite proxies /api)
npm run backend:test        # pytest (20 tests)
npm run lint
npm run build

# Backend CLI (from backend/)
Set-Location backend
.\.venv\Scripts\python.exe -m app.cli stats
.\.venv\Scripts\python.exe -m app.cli ingest-jmdict --path data\JMdict_e.gz --replace

# rae preflight (no browser, no cost)
reverse-api-engineer agent -p "<goal>" -u "<url>" --dry-run --headless
```

## Next action

See `docs/SESSION_STATE.md` → **Next action**. Immediate step: ask for approval to commit Phase 2. Phase 3 (kanji) starts only after that.
