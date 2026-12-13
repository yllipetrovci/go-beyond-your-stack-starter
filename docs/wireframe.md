# Bridgeform — wireframe & UX spec (v1)

> **Superseded (day 2):** the five-tab flow below was replaced by a two-screen,
> journey-first UI (Intake → Journey + Bridge panel). See `docs/concept.md` for the
> current bridge/maturity model and screen structure. This file is kept as the
> design history for the original profile/gap/path/progress/lab exploration.

**Artifact:** `docs/wireframe.html` — open it in a browser; tabs switch screens, the
Gap screen has state previews (normal / loading / LLM degraded / all skipped).

**Scope:** first Vue slice covers the shell + Profile. The other screens are
specified here and drawn in the wireframe so the flow is reviewable before code.

---

## 1. Experience principles

| Principle | What it means in the UI |
|---|---|
| **Answer "what can I skip?" fast** | Gap result appears in one screen; summary banner before the columns. |
| **Every verdict is explainable** | Each card shows the analogy and the source skill; "Explain" expands more. |
| **The user stays in control** | Override any verdict, add/remove skills, reset to the suggestion. |
| **No dead ends** | LLM failure shows a banner, keeps curated analogies, and leaves every action working. |
| **Paths fit real life** | Steps are 15–45 min, grouped into sessions, with a "fit to 20 min/day" control. |
| **Learn → build** | Lab unlocks after the path, with a canvas and a safe CLI. |
| **Nothing surprising** | Replans are explicit and show a diff before they replace the path. |

**Primary user:** a developer with 5+ years in one stack who has 2–5 hours to get
productive with Terraform on AWS. They want to skip what transfers, not sit
through another beginner course.

**Success moment:** within 60 seconds they see a credible skip list, with reasons
they recognise.

---

## 2. Flow

```
Profile ──▶ Find my gaps ──▶ Gap analysis ──▶ Build my path ──▶ Path
                                                              │
                                              mark done / quiz ▼
                                                           Progress
                                                              │
                                                   path complete ▼
                                                              Lab
```

Shortcuts:

- Returning user with a saved draft → lands on Profile, draft restored.
- "I'm completely new" → skips the skills requirement, everything is `learn`.
- Profile edit after analysis → Gap shows "Profile changed · re-run analysis",
  not a silent stale result.

Decision points:

| Moment | Behaviour |
|---|---|
| LLM call fails | Curated fallback + amber banner "Agent offline"; retry button. |
| User overrides a verdict | Card updates immediately; toast with Undo. |
| Goal changes | Path marked stale; "Replan" previews the diff before applying. |
| All concepts skipped | Celebration + "try a stretch goal" (modules / remote backend). |
| Zero skills selected | Validation: pick at least one, or choose "I'm completely new". |

---

## 3. Screen specs

### 3.1 Profile (step 1 of 3)

**Purpose:** capture goal + existing knowledge with minimal typing.

Layout (desktop): form column (left, ~2/3) + summary rail (right, ~1/3).

Content:

1. Header: eyebrow "Step 1 of 3", H1 "What do you already know?", one-line help.
2. Goal presets as selectable cards:
   - "Deploy AWS foundations with Terraform" (default)
   - "Pass a Terraform interview"
   - "Migrate an existing AWS project"
3. Skill search: input with placeholder "Search 100 skills — try Docker, SQL, Git".
4. Skill browser: roots with expandable children, checkbox/plus to add.
5. Selected skills: rows with name, source, level segmented control (1–5), remove.
6. Level legend: 1 Heard of · 2 Can read · 3 Can write with help · 4 Can build alone · 5 Can teach.
7. Free-text experience (optional, 3 lines): "Anything else? e.g. I run Docker Compose daily."
8. "I'm completely new to this" toggle.
9. Primary CTA: "Find my gaps →". Secondary: "Clear".

Summary rail:

- "Your goal" recap.
- "Selected: 4 skills · strongest: Docker (4)".
- "What happens next" 3 bullets: map transfer, list gaps, build a path.
- Privacy note: "No account. Draft stays in this browser until you submit."

States:

| State | UI |
|---|---|
| Catalog loading | Skeleton rows in the browser; search disabled. |
| Catalog error | Inline card: "Could not load skills" + Retry. Rest of form still usable. |
| Empty selection | CTA disabled with helper "Pick at least one skill or choose 'I'm completely new'". |
| Draft restored | Subtle chip "Draft restored · Clear". |
| Free text too long | Soft counter at 280 chars; no hard block until 500. |

Exit criteria: goal chosen + (≥1 skill or "completely new").

### 3.2 Gap analysis (step 2 of 3)

**Purpose:** make the skip/brush-up/learn decision, with reasons, in one screen.

Layout: summary banner, filter row, three columns (Skip / Brush-up / Learn),
sticky action bar.

Summary banner:

> **You can skip 6 of 23 concepts.** 4 need a brush-up, 13 are new.
> Estimated path: **6 h 10 m** (was 9 h 30 m).

Filter row: segmented `All · Skip · Brush-up · Learn`, plus "Sort: path order /
confidence", and a search-within-results input.

Card anatomy:

```
┌──────────────────────────────────────┐
│ [verdict dot] Resources        [⋯]   │
│ Compose service ≈ resource block     │
│ from Docker Compose · high confidence│
│ [Explain] [Override ▾]               │
└──────────────────────────────────────┘
```

- Verdict dot + text label (never colour alone).
- Concept name, analogy (one line, expandable), source chip, confidence.
- `⋯`: Mark as brush-up / learn, Remove concept, Reset to suggested.
- Expanded state: 2–3 sentence rationale + "add a related skill".

Sticky bar: `Build my path · 17 concepts · 6 h 10 m` + "Add a skill".

States:

| State | UI |
|---|---|
| Analyzing | Step progress: "Mapping 4 skills → 23 concepts…", then results. |
| LLM degraded | Amber banner above columns: "Agent offline — showing curated analogies." Everything still editable. |
| All skipped | Empty state: "Nothing to learn here — pick a stretch goal or add a harder target." |
| Stale profile | Blue banner: "Profile changed after this analysis. Re-run" (keeps old result visible). |
| No search results | "No concepts match 'xyz' — clear filter." |

Interactions:

- Override is immediate, persisted to the analysis, undo via toast (5 s).
- "Explain" opens the agent panel; if offline, opens the curated note.
- Keyboard: `/` focuses search, `1/2/3` filter columns, `Esc` closes panel.

Exit criteria: user accepts the verdicts → path generated.

### 3.3 Learning path (step 3 of 3)

**Purpose:** turn the accepted gaps into a realistic, ordered plan.

Header: "Your path · 17 concepts · 6 h 10 m" + fit control
`20 min/day · 1 h/day · weekend sprint`.

Layout: timeline (left) + rail (right).

Timeline:

- Session groups: "Session 1 · 45 min", each with 2–3 steps.
- Step row: index, title, one-line why, estimate, prerequisite chips, resource link.
- First step highlighted with "Start here".
- Actions: `Start` (sets doing), `Mark done` (evidence menu), `I already know this`
  (re-evaluates that concept; warns if it unblocks others).

Rail:

- "Why this order": top 3 prerequisites.
- "If you have 20 minutes": next step only.
- Replan card when profile/goal changed: `Preview changes` → diff.

States:

| State | UI |
|---|---|
| Generating | 3 skeleton sessions + "Ordering by prerequisites…". |
| Empty | "No gaps — nothing to schedule." + stretch goals. |
| Replan pending | Banner "Profile changed · path may be stale", with Preview. |
| Step skipped out of order | Inline warning: "This unblocks 2 later steps; still allowed." |

### 3.4 Progress

**Purpose:** answer "where am I, what's next?" in 5 seconds.

Layout: top stats row + timeline + replan diff.

- Progress ring with `62%`.
- Stats: steps done / total, time left, skipped count.
- "Next up" card: one primary action (`Open step`), estimate, why it matters.
- Timeline list: done (with evidence badge: self / quiz), skipped, current, upcoming.
- Replan diff card: `Because you added Docker: 2 steps removed, 1 reordered`
  with `View diff`.

States: not started, in progress, complete (CTA to Lab), path changed.

### 3.5 Lab (final build)

**Purpose:** apply the path in a real Terraform project, safely.

Three panes:

1. **Canvas** — VPC → subnet → SG → EC2 + S3; click a node to highlight HCL.
2. **Files** — tabs (`main.tf`, `variables.tf`, `outputs.tf`) with syntax-ish text.
3. **Terminal** — command chips (`init`, `validate`, `plan`), streaming output,
   exit status. `apply` disabled unless LocalStack mode; tooltip explains why.

States: terraform missing (install hint), running (spinner + cancel), validate
error (line pointer + plain-English hint), plan ready (`+3 to add`), sandbox only.

### 3.6 Agent panel (global)

- Opens from "Explain", "Quiz me", or the sparkle FAB.
- Context-aware: knows the concept and the user's source skill.
- Shows: analogy, 2-sentence rationale, one quiz question, "not helpful" control.
- Failure: banner inside the panel, curated content stays, `Retry`.
- Never blocks navigation or the core flow.

---

## 4. State matrix

| Screen | Empty | Loading | Error | Degraded |
|---|---|---|---|---|
| Profile | CTA disabled + helper | skeleton list | retry card | n/a |
| Gap | all-skipped celebration | step progress | retry + keep profile | amber banner |
| Path | no gaps | skeleton sessions | retry | curated order |
| Progress | not started | skeleton stats | retry | n/a |
| Lab | not unlocked | command running | line-level error | simulated plan |
| Agent | closed | typing indicator | inline retry | curated fallback |

---

## 5. Interaction & accessibility

- Tabs use `role="tablist"` / `aria-selected`; arrow keys move between tabs.
- Focus ring on every interactive element; visible at 200% zoom.
- Colour is never the only signal: verdicts have dots **and** labels.
- Contrast target 4.5:1 for text, 3:1 for UI borders.
- `prefers-reduced-motion`: no skeleton shimmer, no slide-over animation.
- Toasts are `role="status"`, not focus traps.
- Number keys `1–5` switch tabs; `/` focuses search; `Esc` closes panels.
- All destructive actions (remove skill, remove concept) are undoable.

---

## 6. Design tokens

| Token | Value |
|---|---|
| Background | `#0b1322` |
| Panel | `#0f182b` |
| Panel raised | `#101c30` |
| Border | `#1f2f4a` |
| Text | `#e6edf7` |
| Muted | `#8ea0bd` |
| Teal (primary) | `#2dd4bf` |
| Green (skip) | `#34d399` |
| Amber (brush-up) | `#fbbf24` |
| Blue (learn) | `#60a5fa` |
| Danger | `#f87171` |
| Radius | 8 / 12 / 16 px |
| Spacing | 4 / 8 / 12 / 16 / 24 / 32 px |
| Type | Inter / Segoe UI / system-ui; 12 / 13 / 15 / 20 / 26 px |
| Motion | 150 ms ease-out; none under reduced motion |

---

## 7. Copy deck

- "What do you already know?"
- "We map Terraform concepts to what you already use, so you only learn what's new."
- "You can skip 6 of 23 concepts."
- "Agent offline — showing curated analogies."
- "Profile changed — re-run the analysis."
- "This step unblocks 2 later steps."
- "Apply is disabled: the lab never touches a real AWS account."
- "Draft stays in this browser."

---

## 8. Deliberately out of scope (v1)

- Accounts, teams, sharing.
- Real AWS `apply` in the default demo.
- Mobile-native layout (responsive web only).
- Drag-and-drop path reordering (prerequisites make it misleading).
- Gamification beyond progress and streaks-free stats.

---

## 9. Open questions

1. Level labels: keep 1–5 wording above, or simplify to Beginner / Comfortable / Confident?
2. Time estimates: curated per concept or LLM-adjusted per profile? (Start curated.)
3. Fit control default: 20 min/day or 1 h/day?
4. Quiz strictness: optional vs required evidence for "done"?
5. Angular vs Vue (recommendation stands: Vue 3 + Vite + TS).
