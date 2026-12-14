# Bridgeform web (Vue 3 + Vite + TypeScript)

Terraform, in the stack you already know. The intake is split into two routed
steps — **`/experience`** (background + description) and **`/goal`** (goal and
skills) — and both lead into **`/journey`**, a learning-platform course home:
course header with a Continue CTA, an ordered curriculum grouped in modules, a
sticky Up-next sidebar, and a guided 3-step lesson panel (Learn → Boundary →
Check). Clean education theme (cool slate + course blue, green mastery, amber
review) in the spirit of Coursera / Khan Academy / Duolingo; no dark dashboard.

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

- Vue Router routes: `/experience`, `/goal`, `/journey`; `/` redirects to the
  first step, and the stepper is made of real links, so browser back/forward and
  deep links work.
- API status pill: connected / offline with retry, plus agent configured state.
- Profile: goal presets, searchable skill catalog, expandable groups, selected
  skills with levels 1–5, free-text notes, “completely new” mode.
- Draft persistence in `localStorage`.
- “Build my journey” shows a staged loading screen (reading your background →
  matching skills → scoring maturity → building your path) with real backend
  phase tracking, then opens the course home.
- Journey course home: header with “X of Y lessons · ~Z min left” and a Continue
  CTA, four themed learning tracks (Foundations, Security, Scale & performance,
  Cost & lifecycle) ordered for your chosen goal — e.g. interview prep surfaces
  Cost before Scale — with a “★ Start here” badge and reason on the top track,
  numbered lessons with time, anchors and locked-by prerequisites, a sticky
  sidebar (Up next + queue, progress, how it works), search + “Up next & to do /
  Mastered” filters. Track order comes from `POST /api/agent/tracks`, currently
  a per-goal mock; the real LLM will answer the same endpoint dynamically
  without frontend changes.
- Every lesson opens a guided 3-step panel (Learn → Boundary → Check). Progress
  is gated: the “Complete lesson” controls stay disabled until the check is
  answered correctly, and locked lessons show which prerequisites unlock them.
  The API enforces the same rule, and a wrong answer never reveals the answer key.
- Learning assistant (“Ask Bridgeform”, `components/agent/AgentChat.vue`): a chat
  drawer with a floating button on the journey plus “Ask about this lesson” in
  every lesson panel. Starter questions, follow-up chips, practice checks (never
  move progress), and diagrams — SVG preview with SVG / draw.io / copy-XML
  actions. Multiple sessions per scope with a history picker: start a fresh chat,
  switch between past conversations, or delete them. History persists per
  analysis and resumes after reload; long chats compact with a notice. Answers
  come from `POST /api/agent/chat` (router → tools → responder, cached,
  compacted after 10 replies); the real LLM plugs into the same endpoint
  dynamically — set `LLM_API_KEY` and it answers with `mode:"llm"`, otherwise
  curated fallback.
- Analysis, verdicts, checks, conversations and the answer cache persist in
  SQLite (`backend/data/bridgeform.db`).

## Not built yet

- Replan / target-change diff.
- Terraform lab.

## Structure

```text
src/
  api/client.ts       # fetch wrapper + typed endpoints
  components/
    intake/           # stack, goal, skills and summary pieces for the routed steps
    journey/          # course header, curriculum list + rows, up-next, progress, check
    ui/               # small primitives: hero, tabs, search, progress, states
    BridgePanel.vue   # guided lesson panel: Learn → Boundary → gated Check
  composables/        # useHealth, useSkills, useProfileDraft (shared intake state)
  lib/                # goals, stacks, lesson helpers, storage
  router/             # route table + journey guard
  styles/             # tokens, base, shared intake layout
  types/              # API, analysis, agent and profile types
  views/              # ExperienceView, GoalView, JourneyView
  App.vue             # shell + router view
```
