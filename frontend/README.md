# Bridgeform web (Vue 3 + Vite + TypeScript)

Terraform, in the stack you already know. The app has two screens: **Intake**
(background, goal, skills) and **Journey** (maturity headline, a dots-and-line
path, the bridge bank, and a slide-over bridge panel with a check). Warm, light,
editorial theme; no dark dashboard.

Model and data: [`docs/concept.md`](../docs/concept.md). Earlier design history:
[`docs/wireframe.md`](../docs/wireframe.md).

## Run locally

1. Start the API from the repository root:

   ```powershell
   backend/.venv/Scripts/python.exe -m uvicorn app.main:app --reload --app-dir backend
   ```

2. Start the web app:

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

3. Open http://127.0.0.1:5173

Vite proxies `/health` and `/api` to `http://127.0.0.1:8000`, so no CORS setup is
needed. To point at another API, copy `.env.example` to `.env` and set
`VITE_API_BASE_URL`.

## Scripts

| Command | What |
|---|---|
| `npm run dev` | Vite dev server with API proxy |
| `npm run build` | Type-check (`vue-tsc`) + production build |
| `npm run typecheck` | Types only |
| `npm run preview` | Serve the production build |

## What works now

- Tabs with hash routing (`#profile`, `#gap`, `#path`, `#progress`, `#lab`).
- API status pill: connected / offline with retry, plus agent configured state.
- Profile: goal presets, searchable skill catalog, expandable groups, selected
  skills with levels 1–5, free-text notes, “completely new” mode.
- Draft persistence in `localStorage`.
- “Find my gaps” creates a profile and analysis, then opens the real Gap screen.
- Gap: summary with time saved, filter + search, per-concept rationale and source
  skill, verdict overrides, remove/restore concepts, empty / loading / error states.
- Analysis and verdicts persist in SQLite (`backend/data/bridgeform.db`).

## Not built yet

- Path generation, progress tracking, replan diff.
- Agent panel and LLM enrichment.
- Terraform lab.

## Structure

```text
src/
  api/client.ts       # fetch wrapper + typed endpoints
  components/         # TabNav, SkillBrowser, SelectedSkillCard
  composables/        # useHealth, useSkills, useTabs
  lib/                # goals, skill tree helpers, storage
  types/              # API, analysis and profile types
  views/              # ProfileView, GapView, NextSliceView
  App.vue             # shell + tab switch
```
