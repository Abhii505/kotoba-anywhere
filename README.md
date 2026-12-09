# Kotoba Deck

> **Project docs:** this repo is being evolved into **Kotoba Everywhere**. Start with
> [`AGENTS.md`](AGENTS.md), then [`docs/SESSION_STATE.md`](docs/SESSION_STATE.md) and
> [`docs/KOTOBA_EVERYWHERE.md`](docs/KOTOBA_EVERYWHERE.md).
> Status: Phases 1A–5 committed and pushed (`6ab5b48`, `828e531`, `1fec8f5`, `90a6fd7`, `d531a53`). N5 Practice Tests (126 JTest4You tests) are committed as `f386e0f`. Phase 6 (Sentence Laboratory: Tatoeba, Sudachi, `/api/sentences/*`, Sentence Lab UI) is committed as `afd3b45`. Phase 7 (JLPT Dashboard: OpenJLPT labels, `/api/stats/*`, dashboard UI) is committed as `ea23ad3`. Phase 8 (optional Jotoba/Jisho enrichment, `/api/providers/*`, provider cache, migration `0006_provider_cache`) is committed and pushed as `05a433f`. Phase 9A/9B (guided roadmap: `/api/roadmap/*`, Today/Roadmap/Onboarding UI, migration `0007_roadmap_progress`, honest N4–N2 gaps) is committed and pushed as `394933d`. The editorial ink & vermilion UI overhaul (palette/fonts/atmosphere, responsive shell, per-view watermarks, serif headings, square panels, refined empty states) is committed as `0339a0f`.

## Run locally

The UI talks to a local FastAPI + SQLite backend through the Vite `/api` proxy.

```powershell
# One-time backend setup (from repo root)
Set-Location backend
uv venv --python 'E:\PYTHON\python.exe' .venv
uv pip install --python '.venv\Scripts\python.exe' -r requirements-dev.txt
# Put JMdict_e.gz in backend/data/ first (EDRDG, CC BY-SA 4.0)
.\.venv\Scripts\python.exe -m app.cli init-db
.\.venv\Scripts\python.exe -m app.cli ingest-jmdict --path data\JMdict_e.gz

# Optional kanji data: kanjidic2.xml.gz (EDRDG, CC BY-SA 4.0)
# and kanjivg-all.zip (KanjiVG, CC BY-SA 3.0) in backend/data/
.\.venv\Scripts\python.exe -m app.cli ingest-kanjidic
.\.venv\Scripts\python.exe -m app.cli ingest-kanjivg
.\.venv\Scripts\python.exe -m app.cli link-kanji-words

# Optional: import 126 JLPT N5 practice tests (requires internet)
.\.venv\Scripts\python.exe -m app.cli import-jtest4you-n5

# Optional: Tatoeba sentence lab (CC BY 2.0 FR; files in backend/data/tatoeba/)
.\.venv\Scripts\python.exe -m app.cli ingest-tatoeba --limit 5000 --replace

# Optional: JLPT levels (OpenJLPT CC BY-SA 4.0; n5.json-n1.json in backend/data/openjlpt/)
$dir = 'data\openjlpt'; New-Item -ItemType Directory -Force $dir | Out-Null
foreach ($level in 'n5','n4','n3','n2','n1') { Invoke-WebRequest "https://raw.githubusercontent.com/evanclan/OpenJLPT/main/data/json/vocab/$level.json" -OutFile "$dir\$level.json" }
.\.venv\Scripts\python.exe -m app.cli ingest-jlpt --path data\openjlpt --replace
Set-Location ..

# Terminal 1: API
npm run backend

# Terminal 2: UI
npm run dev
```

Tests: `npm run backend:test`. Lint: `npm run lint`. Build: `npm run build`.

Optional enrichment: the Dictionary and Kanji detail panels have an **Enrich** button for Jotoba/Jisho. External calls happen only when clicked and are cached in SQLite. Disable with `KOTOBA_PROVIDER_JOTOBA_ENABLED=0` or `KOTOBA_PROVIDER_JISHO_ENABLED=0`; clear cached responses with `DELETE /api/providers/cache`. Local dictionary/kanji data remains the primary source and works with all providers disabled.

# React + TypeScript + Vite

This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the ESLint configuration

If you are developing a production application, we recommend updating the configuration to enable type-aware lint rules:

```js
export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...

      // Remove tseslint.configs.recommended and replace with this
      tseslint.configs.recommendedTypeChecked,
      // Alternatively, use this for stricter rules
      tseslint.configs.strictTypeChecked,
      // Optionally, add this for stylistic rules
      tseslint.configs.stylisticTypeChecked,

      // Other configs...
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
])

```

You can also install [eslint-plugin-react-x](https://npmx.dev/package/eslint-plugin-react-x) and [eslint-plugin-react-dom](https://npmx.dev/package/eslint-plugin-react-dom) for React-specific lint rules:

```js
// eslint.config.js
import reactX from 'eslint-plugin-react-x'
import reactDom from 'eslint-plugin-react-dom'

export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...
      // Enable lint rules for React
      reactX.configs['recommended-typescript'],
      // Enable lint rules for React DOM
      reactDom.configs.recommended,
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
])

```
