# Kotoba Everywhere — Architecture & Research Report

| | |
|---|---|
| **Status** | Phases 1A–9B implemented, committed, and pushed. Phase 8 External Enrichment is committed and pushed as `05a433f`; Phase 9A/9B Guided Roadmap is committed and pushed as `394933d`; the editorial ink & vermilion UI overhaul is committed as `0339a0f`. Phase 9C content expansion is not started. See `SESSION_STATE.md` for the live halt point. |
| **Date** | 2026-11-28 (audit); updated 2026-12-08 |
| **Audited project** | `E:\trying apis\KOTOBA DECK\kotoba-deck` |
| **Duplicate copy** | `E:\Bots\KOTOBA DECK\kotoba-deck` (byte-identical at audit time, MD5 diff = 0) |
| **Git** | Phase 7 code at `ea23ad3`; docs synced at `9fda662`; Phase 8 code at `05a433f`, docs pushed; Phase 9A/9B code at `394933d`, docs synced at `bb7c6ca`; UI overhaul at `0339a0f` |
| **Author** | opencode session (deepseek-v4.1-flash-free) |

> **How to resume:** read `docs/SESSION_STATE.md` first (halt point + next action), then this file.
> Project rules for future sessions live in `AGENTS.md` (project root) and `E:\trying apis\AGENTS.md` (workspace pointer).

## Contents

1. [Existing codebase audit](#1-existing-codebase-audit)
2. [Current feature inventory](#2-current-feature-inventory)
3. [Feature reuse & migration matrix](#3-feature-reuse--migration-matrix)
4. [Code quality & technical debt](#4-code-quality--technical-debt)
5. [Proposed architecture](#5-proposed-architecture)
6. [Database schema](#6-database-schema)
7. [API design](#7-api-design)
8. [Reverse API Engineering findings](#8-reverse-api-engineering-findings)
9. [External data sources & licensing](#9-external-data-sources--licensing)
10. [UI/UX evolution](#10-uiux-evolution)
11. [Search & performance](#11-search--performance)
12. [Data migration & backup](#12-data-migration--backup)
13. [Testing](#13-testing)
14. [Risks & solutions](#14-risks--solutions)
15. [Phased roadmap](#15-phased-roadmap)
16. [Recommended first milestone](#16-recommended-first-milestone)
17. [Appendix — environment & artifacts](#appendix--environment--artifacts)

**Legend:** ✅ verified in this session · 🔶 estimate / assumption · ⚠️ caveat

---

## 1. Existing codebase audit

**Verified facts**

| Area | Finding |
|---|---|
| Stack | React 19.2.8 + TypeScript 6.0.2 + Vite 8.3.0 + Tailwind 3.4.19, `lucide-react` (`package.json:12-33`) |
| Shape | One 485-line component file `src/App.tsx`; all UI, state, networking and logic inside it |
| Data | 73 hard-coded phrases in `src/data.ts:8` (`PHRASES`) |
| Persistence | `localStorage` keys `kotoba_vocab` and `kotoba_dict_cache` (`App.tsx:32-46`) |
| Dictionary | Jisho API via the `api.allorigins.win` CORS proxy (`App.tsx:281`) |
| Tokenizer | `Intl.Segmenter('ja', {granularity:'word'})` cast to `any` (`App.tsx:18`) |
| Routing | None — `viewMode` state switches views (`App.tsx:25`) |
| Styling | Tailwind tokens `deck.*`/`status.*` (`tailwind.config.js:9-22`), `font-jp` (`index.css:33`) |
| Build | `tsc -b && vite build`; stale `dist/` from 9/16/2026 |
| Lint | **Fails**: 14 errors, 2 warnings (§4) |
| Typecheck | `tsc --noEmit` passes, but `strict` is **not enabled** (`tsconfig.app.json`) |
| Tests | None, no framework, no CI |
| Dead files | `src/App.css`, `src/assets/*`, `src/report.html` unused |
| Entry | `main.tsx` → `<App/>`; `index.html` is the Vite shell |

**What works:** phrase deck, token colouring, status buttons, search/filter, reveal study mode, basic stats, JSON export/import, dark theme.

**Incomplete:** no real dictionary UI (per-token popup only), no SRS, no notes/tags/collections, no kanji explorer, no sentence lab, no JLPT dashboard, no backend, no data model beyond two `Record<string,string>` maps.

⚠️ **Critical:** the user's real data lives in the **browser profile's localStorage**, not in the repo. Migration must start with the app's own *Export Backup* (`App.tsx:52-59`). Nothing is recoverable from files alone.

---

## 2. Current feature inventory

| # | Feature | Where | State |
|---|---|---|---|
| 1 | Phrase grid + search | `App.tsx:79-100, 167-181` | Working |
| 2 | Word tokenization + click | `App.tsx:18, 216-259` | Working, no lemma |
| 3 | Status colouring (new/seen/known) | `App.tsx:243-259` | Working |
| 4 | Dictionary popup | `App.tsx:261-347` | Working but fragile (proxy, first sense only) |
| 5 | Study/reveal mode | `App.tsx:369-427` | Working, not SRS |
| 6 | Stats | `App.tsx:429-476` | Working, shallow |
| 7 | Export/import/reset | `App.tsx:52-76, 126-137` | Working, no validation/merge |
| 8 | Sidebar nav | `App.tsx:107-140, 203-214` | Working, no routes |
| 9 | Theme/tokens | `tailwind.config.js`, `index.css` | Working |
| 10 | Flashcard component | `App.tsx:216-241` | Working, phrase-level only |

---

## 3. Feature reuse & migration matrix

| Existing feature | Current implementation | Decision | Proposed improvement |
|---|---|---|---|
| Dictionary search | `DictionaryPanel` + allorigins → Jisho (`App.tsx:281`) | **Refactor** | Keep panel UI; replace transport with local backend search + optional enrichment. Never depend on a CORS proxy. |
| Vocabulary | `vocabStatuses: Record<surface, status>` (`App.tsx:23`) | **Refactor** | Move to `vocab_items` in SQLite with state, notes, tags, SRS; migrate both localStorage maps verbatim. |
| Flashcards | Phrase-level reveal (`App.tsx:369`) | **Refactor** | Keep reveal UX; add card types + SM-2; study words and sentences, not just phrases. |
| Word colour coding | `InteractiveWord` (`App.tsx:243`) | **Keep** | Reuse tokens and `status.*` colours; add optional JLPT/collection colour mode. |
| Phrase deck | `PHRASES` (`data.ts:8`) | **Keep + import** | Seed into DB as starter corpus; preserve ids/romaji/English exactly. |
| Tokenizer | `Intl.Segmenter` (`App.tsx:18`) | **Keep as fallback** | Primary tokenizer server-side (SudachiPy) for lemmas + readings; browser segmenter for instant highlight. |
| Search/filter | `filteredPhrases` (`App.tsx:79`) | **Refactor** | Extract hook; add dictionary mode and DB pagination. |
| Stats | `StatsView` (`App.tsx:429`) | **Replace/extend** | JLPT dashboard + streaks + accuracy from review logs. |
| Import/export | `handleExport/Import` (`App.tsx:52`) | **Refactor** | Versioned, validated, mergeable export; keep legacy-format importer. |
| Reset | inline `confirm` (`App.tsx:133`) | **Keep, harden** | Typed confirmation + auto-backup before clearing. |
| Sidebar | `SidebarBtn` (`App.tsx:203`) | **Keep** | Extend to 8 destinations; wire to router. |
| Theme | `deck.*`/`status.*` | **Keep** | Add semantic tokens; keep exact palette. |
| Dead assets | `App.css`, `assets/*`, `report.html` | **Remove later** | Phase 1 cleanup after confirming no imports. |

---

## 4. Code quality & technical debt

| Severity | Issue | Evidence |
|---|---|---|
| High | No `strict` in TS config | `tsconfig.app.json` |
| High | 14 lint errors: `any`, setState-in-effect, use-before-declare, unused `err` | `npm run lint` |
| High | Data is browser-local; no backup discipline | `App.tsx:32-46` |
| High | Dictionary depends on a third-party CORS proxy | `App.tsx:281` |
| Medium | Tokens stored by surface form, no lemma (`やめ` ≠ `やめる`) | `App.tsx:48-50, 93` |
| Medium | Dictionary keeps only first form/sense, `romaji:''` | `App.tsx:288-294` |
| Medium | Import overwrites instead of merging/validating | `App.tsx:61-76` |
| Medium | `Intl.Segmenter` unsupported → crash | `App.tsx:18` |
| Medium | Keyboard handler captures `next/prev` before declaration | `App.tsx:373-392` |
| Low | `isSidebarOpen` has no setter | `App.tsx:29` |
| Low | Division-by-zero risk in distribution bar | `App.tsx:463-465` |
| Low | Unused assets + stale `dist/` | repo |
| Low | No accessibility roles on clickable spans | `App.tsx:252` |
| Low | Duplicate repo copies risk divergence | `E:\Bots` vs workspace |

---

## 5. Proposed architecture

**Keep the React/TS/Vite/Tailwind frontend; add a local FastAPI + SQLite backend.** Justification: JMdict/KANJIDIC2 ingestion, XML streaming, Sudachi tokenization and FTS are server-side jobs; browser-only would need WASM SQLite + JS tokenizer and still could not serve the future browser extension. No cloud, no paid APIs.

```
React (Vite, TS, Tailwind)
   │  fetch /api/*  (localhost only)
   ▼
FastAPI  ──  services: search, kanji, sentences, vocab, srs, stats, migration
   │
   ├── SQLite (WAL) + FTS5  ← local datasets (JMdict, KANJIDIC2, KanjiVG, Tatoeba)
   ├── Provider registry (Jisho, Jotoba)  ← optional enrichment, cached, rate-limited
   └── Ingestion CLI (streaming XML/TSV, checksums, dataset versions)
```

**Provider adapter contract** (independently removable):

```python
class DictionaryProvider(Protocol):
    name: str
    def lookup(self, query: str, *, lang: str = "en") -> ProviderResult: ...
```

Each adapter owns its mapping, timeout, token-bucket limiter, TTL cache and circuit breaker. Core search **always** answers from SQLite first; enrichment is best-effort and never blocks.

---

## 6. Database schema

SQLite, WAL, `foreign_keys=ON`. Core tables:

| Table | Key columns |
|---|---|
| `dict_entries` | `id`, `source` (jmdict), `source_id` (seq), `is_common`, `created_at` |
| `entry_forms` | `entry_id`, `text`, `reading`, `kind` (kanji/kana), `is_primary` |
| `senses` | `entry_id`, `ord`, `pos_json`, `misc_json`, `xref_json` |
| `glosses` | `sense_id`, `lang`, `text` |
| `kanji` | `literal` PK, `stroke_count`, `grade`, `jlpt`, `frequency`, `radical`, `skip`, `meanings_json`, `on_json`, `kun_json` |
| `kanji_components` | `kanji`, `component`, `kind` |
| `words_kanji` | `entry_id`, `literal`, `position` |
| `sentences` | `id`, `source` (tatoeba), `text`, `lang`, `license` |
| `sentence_links` | `sentence_id`, `translation_id` |
| `sentence_tokens` | `sentence_id`, `ord`, `surface`, `lemma`, `reading`, `entry_id` |
| `collections` | `id`, `name`, `color`, `created_at` |
| `tags` / `vocab_tags` | many-to-many |
| `vocab_items` | `id`, `surface`, `normalized`, `entry_id?`, `legacy_key?`, `state`, `notes`, `favorite`, `created_at` |
| `cards` | `vocab_item_id`, `format`, `ease`, `interval_days`, `reps`, `lapses`, `due_at`, `suspended` |
| `reviews` | `card_id`, `rating`, `reviewed_at`, `elapsed_ms`, `prev_interval`, `next_interval` |
| `provider_cache` | `provider`, `key`, `payload`, `fetched_at`, `expires_at` |
| `settings` / `schema_migrations` | kv / version log |

Indexes: `entry_forms(text)`, `entry_forms(reading)`, `vocab_items(normalized)`, `cards(due_at)`, `reviews(reviewed_at)`, `words_kanji(literal)`.

**Search index:** pre-segmented FTS column + trigram fallback.

```sql
CREATE VIRTUAL TABLE entries_fts USING fts5(
  entry_id UNINDEXED, surface, reading, gloss,
  tokenize='unicode61'
);
-- surface/reading are space-joined Sudachi morphemes;
-- also keep a trigram index for arbitrary substrings (>=3 chars).
```

Rationale: SQLite `unicode61` does not segment CJK, so pre-tokenize with SudachiPy; `trigram` handles partial kanji/kana lookups. 1–2 character queries use the B-tree prefix index on `entry_forms`.

🔶 **Size estimate (not measured):** JMdict_e.gz **10.6 MB** compressed ✅, KANJIDIC2 **1.49 MB** ✅, Tatoeba Japanese sentences **3.4 MB** bz2 ✅, KanjiVG all-SVG **21.6 MB** ✅. Expect a populated DB in the low hundreds of MB.

---

## 7. API design

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/dict/search?q=&mode=&limit=&offset=` | Local search (word/reading/romaji/English) |
| GET | `/api/dict/entries/{id}` | Full entry with forms, senses, glosses |
| GET | `/api/kanji/{literal}` | Kanji detail + components |
| GET | `/api/kanji/{literal}/words` | Vocabulary containing the kanji |
| GET | `/api/sentences/search?q=&limit=` | Local sentence search |
| GET | `/api/sentences/{id}` | Sentence + tokens + translation |
| GET/POST/PATCH/DELETE | `/api/vocab` | CRUD saved words |
| POST | `/api/vocab/import/legacy` | Import `{vocabStatuses, dictCache}` |
| GET | `/api/vocab/export?version=2` | Versioned backup |
| GET/POST | `/api/collections`, `/api/tags` | Organisation |
| GET | `/api/reviews/queue?limit=` | Due cards |
| POST | `/api/reviews/{card_id}` | Rate `again/hard/good/easy` |
| GET | `/api/stats/summary`, `/api/stats/jlpt` | Dashboard |
| GET | `/api/providers` | Adapter status (enabled, capabilities, cache count, last fetch) |
| GET | `/api/providers/word?q=&provider=&limit=&cache=` | Optional Jotoba/Jisho word enrichment |
| GET | `/api/providers/kanji/{literal}?provider=&cache=` | Optional Jotoba kanji enrichment |
| DELETE | `/api/providers/cache?provider=` | Clear cached provider responses |

Rules: JSON only; pagination everywhere; `Cache-Control` on dataset reads; errors `{code, message, detail}`; CORS restricted to local dev origin; bind `127.0.0.1`.

---

## 8. Reverse API Engineering findings (skill actually executed)

**Tooling:** `reverse-api-engineer 0.16.0`, Node 22.16.0, provider `chrome-mcp` (headless, own Chrome), SDK `opencode` (free model `big-pickle`), `total_cost_usd: 0` for both successful runs.

| Run | Site | Result | Client |
|---|---|---|---|
| `af4c6bd4361d` | Jisho | `ok` | `E:\opencode-home\.reverse-api\runs\scripts\af4c6bd4361d\api_client.py` |
| `e674855b690a` | Jotoba | `ok` | `E:\opencode-home\.reverse-api\runs\scripts\e674855b690a\api_client.py` |
| `86a17af96bcd` | Jisho (first try) | `error` — Claude SDK not logged in | none |

Both clients were read, then executed with `reverse-api-engineer run <id> --file api_client.py`; both returned real data (`食べる`, `猫`). rae synced copies to `E:\trying apis\scripts\{jisho_search,jotoba_search}`.

⚠️ **Security flag:** the Jisho client hard-codes an anonymous `_session_id` cookie (`api_client.py:22`). Do not ship that pattern; read cookies from the environment or fetch a fresh one.

| Platform | Discovered endpoints | Useful data | Access requirements | Feasibility |
|---|---|---|---|---|
| **Jisho** | `GET /api/v1/search/words?keyword=&page=` ✅ (page 2 differs); HTML `/search`, `/sentences` | word forms, readings, senses, POS, JLPT tags, `is_common`, WaniKani tags, attribution | none; anonymous cookie + UA; 10–20 results/page; rate limits unpublished | **High for enrichment**, not core. Public but not formally documented. |
| **Jotoba** | `POST /api/app/words`, `POST /api/app/kanji`, `POST /api/suggestion` ✅; `POST /api/search/words` also ✅ | furigana, pitch accents, glosses, POS, `jlpt_lvl`, example sentence, audio refs; kanji readings, parts, radical, similar kanji, frequency, grade | none; JSON; project states endpoints are documented and allowed “within a fair amount” | **High — best enrichment candidate.** App AGPL-3.0; data inherits EDRDG/Tatoeba/KanjiVG/WaniKani/Kanji alive. |
| **Tatoeba** | official `GET https://api.tatoeba.org/v1/sentences?q=&lang=&sort=relevance` ✅ (50/page, cursor paging); weekly downloads | sentence pairs, translations, tags, audio metadata, transcriptions | none; CC BY 2.0 FR (some CC0) | **High**; prefer downloads for offline. |
| **EDRDG (JMdict/KANJIDIC2)** | downloadable files ✅ | dictionary/kanji core | CC BY-SA 4.0, attribution + share-alike + regular updates | **Foundational** |
| **KanjiVG** | downloadable SVGs ✅ | stroke order, components | CC BY-SA 3.0 | High |
| WaniKani / Bunpro / jpdb / Kanshudo | official or login-gated | SRS data | token/paid/ToS | **Avoid** as dependencies |
| Weblio / goo / Kōjien-style sites | HTML | J–J definitions | scraping restrictions | **Avoid** |

**Verified request/response examples**

Jisho (direct, no proxy):
```
GET https://jisho.org/api/v1/search/words?keyword=食べる
→ {"meta":{"status":200},"data":[{"slug":"食べる","is_common":true,
   "tags":["wanikani6"],"jlpt":["jlpt-n5"],
   "japanese":[{"word":"食べる","reading":"たべる"}],
   "senses":[{"english_definitions":["to eat"],
   "parts_of_speech":["Ichidan verb","Transitive verb"], ...}], ...}]}
```

Jotoba (direct):
```
POST https://jotoba.de/api/app/words
{"query_str":"猫","settings":{"jlpt":5,"user_lang":"en-US","page_size":3,
 "show_example_sentences":true,"sentence_furigana":true},"page":1,"word_index":0}
→ {"content":{"words":[{"sequence":1467640,"is_common":true,
   "furigana":"[猫|ねこ]","jlpt_lvl":5,
   "accents":[{"parts":[{"part":"ね","high":true},{"part":"こ","high":false}]}],
   "senses":[{"glosses":["cat (esp. the domestic cat, Felis catus)"], ...}]}],
   "original_query":"猫"},"pages":22,"current_page":1}
```

Tatoeba (direct):
```
GET https://api.tatoeba.org/v1/sentences?q=食べる&lang=jpn&sort=relevance
→ {"data":[{"text":"..."} ... 50 items], "paging":{"next":"...&after=..."}}
```

**Not verified:** numeric rate limits for Jisho/Jotoba; Jotoba's formal API-docs page (only its repo statement); pitch-accent upstream license; anything behind login (WaniKani/Bunpro/jpdb).

**Conclusion:** no private endpoint is needed for core functionality. JMdict/KANJIDIC2 + Tatoeba + KanjiVG fully cover A–F; Jisho/Jotoba are optional enrichment only.

---

## 9. External data sources & licensing

| Source | Use | License | Redistribution | Notes |
|---|---|---|---|---|
| JMdict | words, readings, senses, POS | **CC BY-SA 4.0** | Yes, with attribution + share-alike; update monthly; commercial allowed | 10.6 MB gz ✅ |
| KANJIDIC2 | kanji readings, meanings, grade, frequency, radicals, SKIP | **CC BY-SA 4.0** (+ SKIP CC BY-SA) | Same | 1.49 MB gz ✅ |
| Tatoeba | example sentences + translations | **CC BY 2.0 FR** (some CC0) | Yes with attribution; audio per-contributor | 3.4 MB bz2 JP ✅ |
| OpenJLPT | N5–N1 vocabulary levels, joined on JMdict ID | **CC BY-SA 4.0** | Yes with attribution + share-alike | Built from Jonathan Waller's lists; 7,811 rows ✅ |
| KanjiVG | stroke order | **CC BY-SA 3.0** | Yes with attribution | 21.6 MB zip ✅ |
| Jisho | enrichment | inherits EDRDG/Tatoeba; JLPT from Jonathan Waller (unofficial); audio WaniKani | do not redistribute audio | unofficial API |
| Jotoba | enrichment | app AGPL-3.0; data per its About page | check each upstream | API allowed “within a fair amount” |
| JLPT official | — | **No official vocabulary lists** | — | Treat all JLPT tags as approximate/unofficial |
| Pitch accent | Jotoba response | upstream not confirmed | verify before redistribution | enrichment only |

**Action:** add an “About / Sources” screen and a persistent footer credit; include licence files; pin dataset versions; never claim copyright over EDRDG or OpenJLPT data.

---

## 10. UI/UX evolution

The implemented identity is an **ink & vermilion editorial** dark theme: sumi background `#0B0B0A`, raised surfaces `#141412`/`#1B1A17`, parchment text `#F2EBDD`, hairline borders `#2B2822`, vermilion accent `#E65A3F`, moss `#89A57A`, and brass `#D4A64C`. Display headings use a Japanese serif stack; labels use a sans stack. Global `src/index.css` adds a grid/grain atmosphere, custom scrollbar/selection/focus, square panels, `kicker`/`stamp`/`paper-panel`/`stat-cell` utilities, serif h2 at weight 400, and per-view Japanese watermarks via `view-frame[data-mark]`.

Navigation: Today · Roadmap · All Phrases · Dictionary · Kanji · Sentences · Vault · Flashcards · N5 Tests · Stats · Study.

| Reuse | Change |
|---|---|
| `SidebarBtn`, `Flashcard`, `InteractiveWord`, `StatusBtn`, `StatCard` | Split `App.tsx` into `components/` + `pages/`; add router |
| `deck.*` tokens, display/label fonts | Extend the editorial scale; keep the ink/vermilion palette |
| Token click → popup | Popup becomes route-aware drawer backed by local search |
| Study reveal | Becomes Review with 4 rating buttons and keyboard shortcuts |

Avoid: animation-heavy dashboards, generic admin chrome, new icon libraries.

---

## 11. Search & performance

- Ingest once, at build/first-run, via streaming `lxml.iterparse`; never load XML into RAM wholesale.
- Batch inserts in transactions; `PRAGMA journal_mode=WAL; synchronous=NORMAL; temp_store=MEMORY;`.
- Pre-tokenize with **SudachiPy** (Apache-2.0) for lemmas and readings; keep `Intl.Segmenter` client-side.
- FTS5: pre-segmented `unicode61` column + `trigram` fallback; B-tree prefix index for 1–2 char queries.
- NFKC normalization; store original and normalized; katakana→hiragana for reading match.
- Cache provider enrichment in `provider_cache` with TTL; token-bucket + circuit breaker.
- Paginate; cap `limit` (e.g. 50); `EXPLAIN QUERY PLAN` checks in tests.
- 🔶 Target: <100 ms search on a normal Windows laptop (target, not measured).

---

## 12. Data migration & backup

**Non-negotiable first step:** the user opens the current app and presses **Export Backup** (`App.tsx:52`) before any code change. Save `kotoba_deck_backup.json` outside the repo.

Migration rules:

1. Accept the exact legacy shape `{vocabStatuses, dictCache}`.
2. Validate with Pydantic; reject oversize/unexpected keys; never execute content.
3. For each `surface`: create `vocab_items` with `legacy_key = surface`, `surface` unchanged, `state` from `new|seen|known`.
4. Link to JMdict by exact form → reading → tokenized lemma; if no match, keep `entry_id NULL` and preserve the cached `dictCache` snapshot as `legacy_cache_json`. **No data is dropped.**
5. Idempotent: re-import updates by `legacy_key`, never duplicates.
6. Write a pre-import SQLite backup (`VACUUM INTO`), keep the JSON, show a diff count (imported / linked / unlinked).
7. Only after a verified round-trip (export → import → export equal) may the old keys be retired.

Backups: `VACUUM INTO` on demand, rolling daily copies, plus the versioned JSON export. Migrations: Alembic, forward-only, tested on a fixture DB.

---

## 13. Testing

| Layer | Tool | Coverage |
|---|---|---|
| Unit | Vitest | tokenizer wrapper, SRS math, formatters, filters |
| Component | React Testing Library | Flashcard, Review buttons, import dialog |
| Backend | pytest + httpx | search, entry detail, kanji, vocab CRUD, import/export |
| Data | pytest fixtures | JMdict/KANJIDIC2 parsers, Tatoeba parser, golden records |
| Migration | pytest | legacy JSON → DB, idempotency, unlinked preservation |
| E2E | Playwright (optional) | export → migrate → search → review |
| Perf | pytest-benchmark | search latency, ingestion time |

Add `npm run test`, `npm run typecheck`, `pytest`, and a lint gate; enable `strict` and fix the 14 errors before feature work.

---

## 14. Risks & solutions

| Risk | Impact | Solution |
|---|---|---|
| localStorage data loss | **Critical** | Mandatory export; backup before migration; idempotent importer |
| Surface-form keys don’t map to lemmas | Data appears “lost” | Keep raw + cached snapshot; heuristic linking + manual relink UI |
| CORS proxy disappears | Dictionary breaks | Remove proxy; backend fetches or local data |
| EDRDG share-alike/attribution | Legal | About screen, footer credit, licence files, monthly update job |
| JLPT lists unofficial | Misleading progress | Label “approximate”; allow manual override |
| Japanese FTS quality | Bad search | Sudachi pre-tokenization + trigram + prefix fallback |
| Scope creep | Never ships | Phased plan; no AI/cloud/paid APIs |
| Two divergent copies | Confusion | `git init`, single working copy, archive the other |
| Untrusted import JSON | Corruption/XSS | Schema validation, size caps, escape on render |
| SRS bugs | Bad scheduling | Deterministic SM-2 tests with known vectors |

---

## 15. Phased roadmap

**Phase 0 — Audit** ✅ done: inventory, debt, data locations. Complexity: Low.

**Phase 1 — Foundation & data safety**: `git init`; backup; scaffold `backend/` (FastAPI, SQLAlchemy, Alembic); schema; legacy importer; fix lint/strict; remove dead assets. Reuse: UI untouched. Acceptance: legacy JSON imports with 0 loss; lint/typecheck green; round-trip export equal. Complexity: Medium.

**Phase 2 — Universal Dictionary**: ingest JMdict; FTS; `/api/dict/*`; rewire `DictionaryPanel`; search page. Reuse: panel, tokens. Acceptance: offline search by kanji/kana/romaji/English; <100 ms target. Complexity: High.

**Phase 3 — Kanji Explorer**: ingest KANJIDIC2 + KanjiVG; kanji page, components, stroke animation. Reuse: entry links. Acceptance: kanji lookup with readings, radicals, words, SVG. Complexity: Medium.

**Phase 4 — Vocabulary Vault**: DB-backed vocab, collections, tags, notes, favourites, import/export. Reuse: status colours, sidebar. Acceptance: full CRUD, no data loss, versioned export. Complexity: Medium.

**Phase 5 — Flashcards & SRS**: SM-2, card formats, 4 ratings, history, daily target. Reuse: reveal UI. Acceptance: deterministic scheduling tests; due queue correct. Complexity: High. **Done** (`d531a53`).

**N5 Practice Tests side track**: import 126 JTest4You N5 tests (grammar, vocabulary, kanji, listening, reading), practice API with server-side answer checking, and an N5 Tests UI. Not a numbered roadmap phase; committed as `f386e0f`.

**Phase 6 — Sentence Laboratory**: ingest Tatoeba; tokenize; furigana; word links; extract vocab. Reuse: token UI. Acceptance: sentence breakdown with dictionary links. Complexity: High. **Done** (`afd3b45`).

**Phase 7 — JLPT Dashboard**: N5–N1 stats, streaks, accuracy, weak categories. Reuse: `StatCard`. Acceptance: figures reconcile with review logs. Complexity: Medium. **Done** (`ea23ad3`) with OpenJLPT labels and `/api/stats/summary` + `/api/stats/jlpt`.

**Phase 8 — External integrations**: Jisho/Jotoba adapters behind the provider interface, cache/limits; plan browser companion. Acceptance: adapters can be disabled with zero core impact. Complexity: Medium. **Done and committed as `05a433f`** with `/api/providers/*`, TTL cache, Jotoba word/kanji + Jisho word adapters, opt-in enrichment UI, and `0006_provider_cache`.

**Phase 9A/9B — Guided roadmap foundation**: local plan/progress persistence, level availability aggregation, deterministic Today tasks, and a Today/Roadmap/Onboarding UI. Acceptance: the N5 vertical slice works from local data while N4–N2 gaps are explicit. Complexity: High. **Done and committed as `394933d`** with `/api/roadmap/*`, `0007_roadmap_progress`, practice deep-linking, and soft readiness gating.

**Phase 9C — Content expansion**: fill N4–N2 grammar, reading, and listening plus verify kanji N-level mapping before claiming broader roadmap content. Not started; blocked on source/licence decisions.

---

## 16. Recommended first milestone

**“Phase 1A — Data safety + local dictionary vertical slice”**

1. User exports `kotoba_deck_backup.json` from the current app; store it safely.
2. `git init` in `kotoba-deck`; commit the untouched baseline.
3. Scaffold FastAPI + SQLite + Alembic; create the schema (§6).
4. Ingest `JMdict_e.gz`; build the FTS index.
5. Implement `/api/dict/search` and `/api/dict/entries/{id}`.
6. Implement `/api/vocab/import/legacy` with the rules in §12.
7. Point `DictionaryPanel` at the backend; keep Jisho enrichment behind a feature flag.
8. Fix lint/strict and add the first pytest/Vitest suites.

**Acceptance:** searching `食べる` returns JMdict data offline; the legacy backup imports with zero loss and a linked/unlinked report; existing UI still works; no project data is mutated until the user approves.

---

## Appendix — environment & artifacts

- rae `0.16.0`; Node `22.16.0`; Python `3.14.0`; `requests 2.32.5`.
- `~/.reverse-api/config.json` = `{"sdk":"opencode"}` (free model, $0/run).
- Generated clients: `~/.reverse-api/runs/scripts/af4c6bd4361d/` (Jisho), `~/.reverse-api/runs/scripts/e674855b690a/` (Jotoba).
- Synced copies: `E:\trying apis\scripts\jisho_search\`, `E:\trying apis\scripts\jotoba_search\`, plus failed-run folder `not_logged_in_please_run_login\`.
- **Not verified:** numeric rate limits, Jotoba’s formal docs page, pitch-accent licensing, any authenticated platform.
- 🔶 **Assumption:** DB size and search-latency targets are estimates, not measurements.
