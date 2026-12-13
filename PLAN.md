# PLAN — Terraform/AWS knowledge-transfer learning tool

**Status:** planning only. No code has been written.
**Challenge:** Go beyond your stack (Proxify Hackathon 2026)
**Deadline:** Wed 9 Dec 2026, 09:00 CET (today is Mon 7 Dec — ~2 days)
**Working title:** *Bridgeform* (alternatives: TerraTransfer, Skipform, TerraTutor)

---

## 1. Concept

A local web app that teaches **Terraform for AWS foundations** by mapping new concepts onto knowledge the user already has.

The user picks skills they already know (from `skills.json` plus free text), states a goal (e.g. "deploy AWS foundation infrastructure with Terraform"), and the app:

1. Scores every Terraform/AWS concept as **skip**, **brush-up**, or **learn** using a curated transfer matrix.
2. Shows the analogy that justifies each verdict (e.g. `kubectl diff` ~ `terraform plan`).
3. Builds an ordered, time-estimated learning path from the remaining concepts.
4. Tracks progress, and recalculates the path when the profile or goal changes.
5. Uses an LLM to generate personalized analogies, quiz the user, and explain replans — with a deterministic fallback when the LLM fails.

This directly matches the challenge's example: *"A tool that tells you what to skip, because you already know it from another language."*

---

## 2. Decisions made (Q&A)

| # | Question | Answer | Implication |
|---|---|---|---|
| 1 | Build stack | **Python API + Angular or Vue frontend** | FastAPI backend; Vue 3 recommended (see D1). Must still confirm the dashboard allows Python. |
| 2 | Interface | **Local web UI + REST API** | One SPA, one API; easiest to demo all five capabilities on screen. |
| 3 | LLM | **OpenCode LLM key**, provider-agnostic | Adapter reads `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL` from env; never committed. Verify the key is OpenAI-compatible. |
| 4 | Content scope | **Terraform foundation (init/plan/apply…) + AWS foundation layer** | ~23 concepts (see §6); no advanced modules/workspaces/remote backends in v1. |
| 5 | Deliverable now | **Plan in markdown only** | This file; implementation starts only after open questions are resolved. |

---

## 3. Stack risk (READ FIRST)

The challenge says: *"Build in one of the stacks that was assigned based on your distance tier. Solutions built in a different stack are discarded."*

- **Blocking question:** does your dashboard assign **Python**? If yes, Python + a JS frontend is defensible as a Python solution with a UI.
- If Python is **not** in your assigned tier, the backend language must change (see Q1 in §14). The concept graph, transfer matrix, API shape, and UI do not change — only the implementation language.
- **Submit one declared stack.** Frontend framework choice should not be presented as a second stack.
- **Recommendation:** check the dashboard before writing any code.

---

## 4. User journey

1. **Create profile** — name (optional), current skills with level 1–5 + confidence, free-text experience, goal.
2. **Run gap analysis** — see every concept as skip / brush-up / learn, with analogy and rationale; manually override any verdict, add or remove skills.
3. **Generate path** — ordered steps with prerequisites, effort estimates, and total time; grouped into sessions.
4. **Work the path** — mark steps complete with evidence (self-report or agent quiz); see next step.
5. **Change something** — edit goal or profile → replan → see a diff of added/removed/reordered steps and why.
6. **Agent interactions** — ask for an analogy, take a quiz, ask why the path changed.

---

## 5. Five core capabilities → implementation

| Capability | What the app does | Where |
|---|---|---|
| **Skill profile** | Stores skills, level, years, confidence, free-text experience, and goal (role / project / new stack). | `profiles`, `profile_skills` tables; Profile screen |
| **Gap analysis** | Walks the concept DAG, applies transfer rules from known skills, classifies each concept; user can override, add, remove. | `analyses`, `concept_scores`; Gap screen |
| **Learning path** | Topological order of learn/brush-up concepts, effort estimates, prerequisite links, session grouping. | `paths`, `path_steps`; Path screen |
| **Progress check** | Step status, evidence, next step, and replan diff when profile/goal changes. | `progress_events`; Progress screen |
| **Agent feature** | Personalized analogy, Socratic quiz, path critique, replan explanation; visible degraded mode on failure. | `agent` adapter + Agent panel |

---

## 6. Concept graph (v1 seed)

**Terraform foundations (TF)**

| Code | Concept | Prereqs | Effort |
|---|---|---|---|
| TF-01 | Infrastructure as Code, declarative vs imperative | — | 20 min |
| TF-02 | Terraform CLI install, version, workflow overview | TF-01 | 15 min |
| TF-03 | HCL syntax, file layout (`main.tf`, `variables.tf`, `outputs.tf`) | TF-01 | 30 min |
| TF-04 | Providers and version pinning | TF-03 | 20 min |
| TF-05 | `terraform init` | TF-02, TF-04 | 20 min |
| TF-06 | Resources, arguments, references | TF-03, TF-04 | 30 min |
| TF-07 | State: what it is, local state file | TF-05, TF-06 | 25 min |
| TF-08 | `terraform plan` and reading the diff | TF-06, TF-07 | 30 min |
| TF-09 | `terraform apply` and convergence | TF-08 | 25 min |
| TF-10 | `terraform destroy` | TF-09 | 15 min |
| TF-11 | Variables, `tfvars`, precedence | TF-03 | 25 min |
| TF-12 | Outputs | TF-06, TF-11 | 15 min |
| TF-13 | Data sources | TF-04, TF-06 | 20 min |
| TF-14 | Modules (basics) | TF-06, TF-11, TF-12 | 35 min |

**AWS foundations (AW)**

| Code | Concept | Prereqs | Effort |
|---|---|---|---|
| AW-01 | AWS account, credentials, IAM user vs role | — | 25 min |
| AW-02 | Regions and availability zones | AW-01 | 10 min |
| AW-03 | AWS provider authentication | TF-04, AW-01 | 20 min |
| AW-04 | IAM policy basics (least privilege) | AW-01 | 25 min |
| AW-05 | VPC and subnets | AW-02 | 35 min |
| AW-06 | Security groups | AW-05 | 20 min |
| AW-07 | S3 bucket and basic settings | AW-01, AW-02 | 20 min |
| AW-08 | EC2 instance (with SG + subnet) | AW-05, AW-06 | 30 min |

Total: **23 concepts**, ~9.5 hours naive. Transfer scoring removes most of it for experienced users — that is the product.

**Stretch only if time allows:** remote backend (S3 + lock), `terraform fmt/validate`, workspaces, Lambda deployment.

### Curated transfer rules (examples)

| Known skill / experience | Terraform concept | Analogy | Strength |
|---|---|---|---|
| Docker Compose service | TF-06 resource | "A service block declares one running thing; a `resource` block declares one managed thing." | high |
| `docker pull` / image cache | TF-05 init | "init fetches providers and modules, like pulling images before `up`." | medium |
| `kubectl diff` / `--dry-run` | TF-08 plan | "Both show what would change before changing it." | high |
| `kubectl apply` | TF-09 apply | "Converge live state to the declared manifest." | high |
| `docker ps` / `inspect` | TF-07 state | "State is Terraform's record of what it believes exists." | medium |
| AWS Console click-ops | TF-06 resource | "A resource block is a console action written down and repeatable." | medium |
| Function with parameters | TF-14 module | "Inputs, locals, outputs — a module is a reusable function." | medium |
| `.env` / config files | TF-11 variables | "Variables are typed, declared inputs, with defaults and overrides." | high |
| JSON/YAML config | TF-03 HCL | "Declarative config, but with expressions and references." | medium |
| Git branches | *(none)* | No real transfer — do not fake it. | low |

Rules live in `transfer_rules` data, keyed by `skills.json` skill IDs or tags, with `strength` in `low|medium|high` and a human-written analogy. The LLM may add analogies for uncovered concepts but cannot invent new concept IDs.

---

## 7. Data model (SQLite)

| Table | Purpose |
|---|---|
| `profiles` | id, display_name, goal_type (`role`/`project`/`stack`), goal_text, created_at |
| `skill_catalog` | id, name, parent_id — imported from `skills.json` |
| `profile_skills` | profile_id, skill_id (nullable for free text), label, level 1–5, years, confidence, source (`catalog`/`free_text`) |
| `concepts` | code, title, description, domain (`terraform`/`aws`), effort_min |
| `concept_edges` | concept_code, prereq_code |
| `transfer_rules` | id, source_skill_id, source_tag, concept_code, strength, analogy, origin (`curated`/`llm`) |
| `analyses` | id, profile_id, goal, status, llm_model, created_at |
| `concept_scores` | analysis_id, concept_code, status (`skip`/`brushup`/`learn`), score, rationale, overridden |
| `paths` | id, analysis_id, version, created_at, reason |
| `path_steps` | id, path_id, concept_code, position, est_min, status (`todo`/`doing`/`done`/`skipped`) |
| `progress_events` | id, path_step_id, event, evidence, created_at |
| `llm_interactions` | id, kind, prompt_hash, model, latency_ms, status (`ok`/`error`/`fallback`), error, response_json |

SQLite keeps local setup to `uv sync && uvicorn ...` with no external service.

---

## 8. REST API (FastAPI + Pydantic)

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness + LLM provider status (`ok`/`degraded`/`unconfigured`) |
| GET | `/api/skills` | Skill catalog from `skills.json` |
| POST | `/api/profiles` | Create profile + skills + goal |
| GET | `/api/profiles/{id}` | Read profile |
| PUT | `/api/profiles/{id}/skills` | Add/remove/update skills |
| PUT | `/api/profiles/{id}/goal` | Change goal |
| POST | `/api/analyses` | Run gap analysis for profile |
| GET | `/api/analyses/{id}` | Read analysis with per-concept verdicts |
| PATCH | `/api/analyses/{id}/concepts/{code}` | Override verdict / add / remove concept |
| POST | `/api/analyses/{id}/path` | Generate path |
| GET | `/api/paths/{id}` | Read path + steps |
| POST | `/api/paths/{id}/steps/{step_id}/complete` | Mark done with evidence |
| POST | `/api/analyses/{id}/replan` | New path version + diff |
| POST | `/api/agent/explain` | Analogy for a concept (profile-aware) |
| POST | `/api/agent/quiz` | Generate or grade a quiz item |
| GET | `/api/agent/status` | Provider health + last failure |

Errors: RFC 7807-style `application/problem+json`; validation via Pydantic; 4xx for bad input, 503 for degraded agent.

---

## 9. Web UI (Vue 3 + Vite + TypeScript, recommended)

| Screen | Contents |
|---|---|
| **Profile** | Skill picker (grouped tree from `skills.json`), level/confidence sliders, free-text experience, goal selector |
| **Gap** | Three columns (Skip / Brush-up / Learn), analogy card per concept, override buttons, add/remove concept |
| **Path** | Vertical timeline, prerequisite badges, effort + total, session grouping, "mark done" |
| **Progress** | Done/next summary, path version, replan diff (added/removed/reordered with reasons) |
| **Agent panel** | "Explain with my background", quiz card, degraded-mode banner, retry button |

Keep it one page with tabs; no router complexity, no state library — Pinia only if needed.

---

## 10. Agent feature design

**Adapter interface**

```text
complete_json(task, schema, payload) -> validated object
```

- Provider: OpenAI-compatible chat completions (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`), so the OpenCode key works if it exposes that API.
- Tasks: `analogy`, `path_critique`, `quiz_generate`, `quiz_grade`, `replan_explain`.
- Structured output only (JSON schema); concept IDs validated against the graph; unknown IDs rejected and retried once, then fallback.
- Timeout 8 s, 1 retry with jitter, simple circuit breaker (3 consecutive failures → open for 60 s).
- Cache by `(task, profile_hash, concept_code)` to keep the demo fast and deterministic.
- Log to `llm_interactions` without prompts containing personal data; never log keys.

**Deterministic fallback (required by scoring)**

- Curated analogy bank for the top 10 concepts (covers the demo path).
- Heuristic path ordering (DAG + effort) when the LLM is unavailable.
- Canned replan explanations generated from the diff.
- UI banner: "Agent unavailable — showing built-in guidance" + retry. The demo will deliberately force this state.

**Failure matrix**

| Failure | Detection | Behavior |
|---|---|---|
| No key / unconfigured | Env check at startup | Baseline mode; banner; all features still work |
| Timeout | 8 s deadline | Fallback content; log `error`; retry button |
| 401/403 | HTTP status | Mark provider `unconfigured`; no repeated calls |
| 429 | HTTP status + `Retry-After` | Backoff, fallback, show "rate limited" |
| 5xx | HTTP status | One retry, then fallback + circuit breaker |
| Malformed JSON | Schema validation | One repair attempt, then fallback |
| Hallucinated concept | ID whitelist | Reject item; keep curated verdict; log |
| Prompt injection via free text | Delimit + ignore instructions; output schema | Reject off-schema output; never execute content |

---

## 11. Security & secrets

- `.env` only; `.env.example` documents variable names; `.gitignore` includes `.env`.
- The OpenCode/LLM key must never appear in code, logs, fixtures, screenshots, or the video.
- No AWS credentials are needed for v1 (the tool teaches; it does not deploy). No real AWS calls.
- Demo data is synthetic; no client data.
- Sanitize profile free text before logging; keep `llm_interactions` free of raw prompts.

---

## 12. Demo video storyboard (≤ 3 min, screen only)

| Time | Scene |
|---|---|
| 0:00–0:15 | Problem: "New stack, limited time — what can I skip?" |
| 0:15–0:40 | Create profile: known skills (Docker, kubectl, AWS console), goal |
| 0:40–1:10 | Gap analysis: skip/brush-up/learn with analogies, one manual override |
| 1:10–1:35 | Generate path: order, estimates, total time |
| 1:35–1:55 | Complete a step, show next step |
| 1:55–2:15 | Change goal → replan diff with reasons |
| 2:15–2:35 | Agent: personalized analogy + quiz |
| 2:35–2:50 | Force LLM failure → degraded banner, fallback still works |
| 2:50–3:00 | Wrap: stack, repo, what was skipped |

---

## 13. Milestones (compressed — deadline in ~2 days)

| When | Deliverable |
|---|---|
| **Dec 7 (today)** | Resolve open questions; scaffold FastAPI + SQLite + Vue; import `skills.json`; concept graph + transfer rules as JSON; profile + gap analysis |
| **Dec 8 morning** | Path + progress + replan; automated tests for gap/path logic |
| **Dec 8 afternoon** | UI screens wired; agent adapter + fallback; failure states |
| **Dec 8 evening** | README (stack, run instructions), worklog finalize, demo data, rehearse |
| **Dec 9 before 09:00** | Record video, submit, verify no secrets in repo/logs |

**Scope cuts if behind:** quiz grading (keep generation), replan explanation via LLM (use canned), module/data-source concepts, Angular-specific polish.

---

## 14. Open questions (resolve before coding)

1. **BLOCKING — stack eligibility:** does the dashboard allow Python? If not, which assigned stack (Go/TS/Java/C#/PHP…)?
2. **Frontend:** Angular or Vue 3? *Recommendation: Vue 3 + Vite + TS* — smaller and faster for a 2-day demo. Angular only if you already know it well.
3. **LLM access:** what exact base URL/model does the OpenCode key expose? Is it OpenAI-compatible? Run one smoke request before designing prompts.
4. **Key handling:** will you use the OpenCode key directly, or a personal provider key? Either way: env only, never committed.
5. **Database:** SQLite acceptable, or does the demo need Postgres? *Recommendation: SQLite* (zero setup).
6. **Auth/multi-user:** single local profile, no login? *Recommendation: no auth.*
7. **Goal taxonomy:** free text, or fixed presets (role / project / stack)? *Recommendation: presets + free text.*
8. **Concept content source:** hand-curated JSON in-repo (recommended) vs generated at runtime? Curated keeps the demo reliable and reviewable.
9. **Tool name:** Bridgeform / TerraTransfer / Skipform / other?
10. **Video hosting:** YouTube / Loom / Vimeo?
11. **Definition of "done" for a step:** self-report only, or require an agent quiz? *Recommendation: self-report, quiz optional.*
12. **Language of UI copy:** English only?

---

## 15. Decision log seeds (paste into `.worklog/README.md` when committing)

> Log each decision in the same commit as the first code that carries it, and add the `Decision: Dn` trailer.

### D1. Build with FastAPI + Vue 3
- **When:** day 1
- **Area:** architecture
- **Context:** need a local web UI and API within ~2 days; must match the assigned stack.
- **Options considered:** Python API + Vue; Python API + Angular; single-stack Node/TypeScript; CLI only.
- **Choice:** FastAPI backend, Vue 3 + Vite + TypeScript frontend, SQLite.
- **Why:** fastest path to a demoable UI with typed API contracts and idiomatic Python; SQLite removes setup. Trade-off: two runtimes to start locally.
- **Agent's role:** scaffolded structure and typed models; I steered scope down to five screens.
- **Commits:** _fill in_
- **Looking back:** _fill in_

### D2. Transfer-rule-driven gap analysis
- **When:** day 1
- **Area:** data / algorithm
- **Context:** "what can I skip?" needs defensible verdicts, not LLM vibes.
- **Options considered:** pure LLM classification; embedding similarity; curated transfer matrix + prerequisite closure.
- **Choice:** curated `transfer_rules` + DAG prerequisite closure, with LLM only enriching analogies.
- **Why:** deterministic, testable, works offline, and degrades cleanly. Trade-off: manual content work up front.
- **Agent's role:** drafted the initial rule set; I reviewed each analogy for accuracy.
- **Commits:** _fill in_
- **Looking back:** _fill in_

### D3. Provider-agnostic LLM adapter with deterministic fallback
- **When:** day 1
- **Area:** agent setup
- **Context:** judging includes LLM failure; the key is external and may be unavailable.
- **Options considered:** direct SDK calls only; adapter with fallback; mock only.
- **Choice:** OpenAI-compatible adapter, schema-validated JSON, timeout/retry/circuit breaker, curated fallback.
- **Why:** demo never breaks, failures are visible and honest, provider can change via env.
- **Agent's role:** implemented adapter and failure matrix; I chose the degraded UX.
- **Commits:** _fill in_
- **Looking back:** _fill in_

### D4. Scope: Terraform workflow + AWS foundation only
- **When:** day 1
- **Area:** product scope
- **Context:** two-day build; broad AWS content would produce shallow paths.
- **Options considered:** broad AWS coverage; core Terraform only; foundation subset.
- **Choice:** 14 Terraform concepts + 9 AWS foundation concepts, no remote backend/workspaces.
- **Why:** coherent, demoable end-to-end path with real prerequisites.
- **Agent's role:** proposed the concept DAG; I cut services that did not support the demo story.
- **Commits:** _fill in_
- **Looking back:** _fill in_

---

## 16. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Stack not allowed by dashboard | Disqualified | Resolve before coding (Q1) |
| Two-day deadline | Incomplete demo | Cut quiz grading, modules, remote backend |
| OpenCode key not OpenAI-compatible | Agent feature blocked | Smoke-test early; adapter can swap provider; fallback still scores |
| Mixed Python + JS reads as two stacks | Scoring confusion | Declare one stack; present frontend as UI only |
| Curated analogies wrong | Credibility | Review each rule; low-strength rules marked as such |
| Secret leaked in logs/video | Rule violation | Env-only, redaction, pre-submit grep for keys |

---

## 17. What "done" looks like

- Local run: one command for API, one for UI, seeded demo profile.
- All five capabilities visible in under 3 minutes.
- Gap verdicts change when skills change, with visible rationale.
- Replan shows a real diff.
- Killing the LLM key still leaves a working app with a clear degraded banner.
- README names the stack and how to run; worklog decisions D1–D4 linked to commits.

---

## 18. Implementation progress

**Slice 1 — backend foundation (built, tests passing)**

| Item | Location |
|---|---|
| App factory + OpenAPI metadata | `backend/app/main.py` |
| Health endpoint | `backend/app/api/health.py` |
| Skill catalog endpoints | `backend/app/api/skills.py` |
| Catalog service (small pure functions) | `backend/app/services/catalog.py` |
| Env-driven settings, secrets as `SecretStr` | `backend/app/config.py` |
| Optional Langfuse tracer | `backend/app/observability.py` |
| Tests (10) | `backend/tests/` |
| UI mockup | `docs/ui-mockup.svg` |
| Exported OpenAPI document | `docs/openapi.json` |
| Terraform Lab design | `docs/terraform-lab.md` |

Run:

```powershell
backend/.venv/Scripts/python.exe -m uvicorn app.main:app --reload --app-dir backend
```

Docs: `http://127.0.0.1:8000/docs` · spec: `/openapi.json`

**New decisions**

- **D5:** the first API slice is read-only (health + catalog), no database yet. Keeps the first commit small and reviewable.
- **D6:** Langfuse is optional tracing/eval, not orchestration. A no-op tracer keeps the app running when keys or the package are missing.
- **D7:** the Terraform Lab uses a canvas plus a read-only CLI allowlist; no real `apply` to AWS (see `docs/terraform-lab.md`).

**Slice 2 — UX + Vue shell (built, production build passing)**

| Item | Location |
|---|---|
| UX spec (principles, flow, states, a11y, tokens) | `docs/wireframe.md` |
| Clickable low-fi wireframe (6 screens + Gap state previews) | `docs/wireframe.html` |
| Vue 3 + Vite + TypeScript app | `frontend/` |
| App shell, hash tabs, API status pill | `frontend/src/App.vue` |
| Profile screen (catalog, levels, goals, draft) | `frontend/src/views/ProfileView.vue` |
| Gap preview (payload contract for next endpoint) | `frontend/src/views/GapView.vue` |
| Typed API client + composables | `frontend/src/api/`, `frontend/src/composables/` |
| Dev proxy `/api` + `/health` → FastAPI | `frontend/vite.config.ts` |

Run the API, then `cd frontend && npm install && npm run dev` → `http://127.0.0.1:5173`.
Verified: production build passes (`vue-tsc` + Vite), web root HTTP 200, health and
skills work through the Vite proxy.

**New decisions**

- **D8:** Vue 3 + Vite + TypeScript over Angular. Smaller surface, faster iteration, strong typing without Angular's ceremony for a two-day build.
- **D9:** wireframe before implementation, as a clickable HTML artifact plus a written state/a11y spec. Cheaper to change than code and reviewable without running the app.
- **D10:** profile drafts live in `localStorage`; submitting creates a persisted profile and analysis. The draft itself is never sent anywhere until “Find my gaps”.

**Slice 3 — persistent profiles + real gap analysis (built, 26 tests passing)**

| Item | Location |
|---|---|
| Concept graph: 14 Terraform + 9 AWS concepts with prerequisites | `backend/data/concepts.json` |
| ~70 curated transfer rules (skill → concept, strength, analogy) | `backend/data/transfer_rules.json` |
| Deterministic scoring + summaries | `backend/app/services/analysis.py` |
| SQLite tables: profiles, profile_skills, analyses, concept_scores | `backend/app/models/db.py` |
| Profile create/read | `backend/app/api/profiles.py` |
| Analysis create/read, verdict override, exclude/restore | `backend/app/api/analyses.py` |
| In-memory API tests (26) with DB override | `backend/tests/test_analyses.py`, `test_profiles.py` |
| Vue Gap screen wired to the real endpoint | `frontend/src/views/GapView.vue` |
| Async profile submit → analysis | `frontend/src/views/ProfileView.vue` |
| Typed profile/analysis API calls | `frontend/src/api/client.ts` |

Scoring: `high/medium/low` transfer × skill-level factor (0.2–1.0) → skip ≥ 0.8,
brush-up ≥ 0.4, otherwise learn. Brush-up costs half the concept effort; skipped and
excluded cost nothing. A sample Docker (4) + Kubernetes (4) + AWS (2) profile scores
23 concepts: 4 skip, 7 brush-up, 12 learn, 345 of 520 minutes.

Verified: 26 backend tests pass, Ruff clean, 8 OpenAPI paths exported, production
frontend build passes, and the full flow (profile → analysis → override → exclude)
works end-to-end through the Vite proxy.

**New decisions**

- **D11:** curated scoring decides skip/brush-up/learn; the LLM may later enrich explanations but never overrides the deterministic verdict.
- **D12:** SQLite lives at `backend/data/bridgeform.db` (gitignored), created by `init_db()` on startup; tests use an in-memory engine with `get_db` overridden.
- **D13:** overrides and exclusions are stored per analysis, so a re-run still reflects the raw profile while manual edits stay visible and reversible.

**Not built yet:** path generation, progress tracking, agent enrichment panel, Lab runner, profile edit endpoints.

**P0 checks — 7 Dec (blockers)**

| Check | Result | Action |
|---|---|---|
| Python stack eligibility | Cannot be verified from the repo; the dashboard is authoritative. Python is allowed only for some home stacks: Close for TypeScript, JavaScript, PHP, Ruby, Elixir; Medium for Java, C#, Kotlin, Scala, Swift, Dart, Go, Clojure. It is **not** offered for home stacks Python, Rust, or C/C++. | Confirm on the dashboard before building further. |
| LLM access | The stored OpenCode Go key is **expired** (`HTTP 401`, `api_key_expired`). Correct OpenAI-compatible endpoint confirmed: `https://opencode.ai/inference/go/v1`, model `glm-5.4`. No local Ollama or LM Studio fallback available. | Create a new key at `https://opencode.ai/console/account#api-keys` and paste it into `backend/.env` (already scaffolded, gitignored). |
| Git history | `origin` still points at the read-only starter repo; all Bridgeform files are untracked and there are no project commits. `gh` is not installed. | Create a public repository, then commit in slices with `Decision: Dn` trailers so the worklog grows with the code. |

---

## 19. Slice 4 — bridge & maturity redesign (built, 35 tests passing)

The five-tab dashboard was replaced by a two-screen, journey-first product. The
thesis changed from "gap analysis" to **transfer**: your background is an asset,
and the remaining climb is measured.

**Backend**

| Item | Location |
|---|---|
| Five backgrounds (`typescript`, `python`, `java`, `csharp`, `docker`) | `backend/data/stacks.json` |
| Per-concept bridge bank (idea, boundary, per-stack anchors, `plain`) | `backend/data/bridges.json` |
| `target_maturity` per concept (4 Terraform / 3 AWS) | `backend/data/concepts.json` |
| Transfer rules extended to React, TS, JS, Django, Python, Spring, Java, C#, .NET (107 total) | `backend/data/transfer_rules.json` |
| Maturity start/band/progress + effort-weighted summary | `backend/app/services/analysis.py` |
| Persistence, `advance_concept`, bridge-aware output | `backend/app/services/analyses.py` |
| Stacks/bridges loading, validation, bridge output | `backend/app/services/concepts.py` |
| Agent: personalized bridge/quiz, curated fallback | `backend/app/services/agent.py` |
| New endpoints: stacks, concepts, bridge, progress, agent | `backend/app/api/` |
| SQLite in-place column migration | `backend/app/db.py` |
| Maturity/bridge/agent tests | `backend/tests/test_maturity.py` |

**Frontend**

| Item | Location |
|---|---|
| New warm, editorial light theme | `frontend/src/styles/tokens.css`, `base.css` |
| Two-screen shell (intake / journey), saved analysis | `frontend/src/App.vue` |
| Background picker + experience description + generated profile | `frontend/src/views/IntakeView.vue` |
| Deterministic experience-to-paragraph writer | `frontend/src/lib/experience.ts` |
| Maturity headline, path, next-up, bridge bank | `frontend/src/views/JourneyView.vue` |
| Slide-over teaching surface (bridge / boundary / check) | `frontend/src/components/BridgePanel.vue` |
| Dots-and-line path | `frontend/src/components/JourneyLine.vue` |
| Progress ring | `frontend/src/components/MaturityRing.vue` |
| Typed stacks/bridges/agent calls | `frontend/src/api/client.ts`, `frontend/src/types/` |
| Model write-up | `docs/concept.md` |

Old five-tab files (`ProfileView`, `GapView`, `NextSliceView`, `TabNav`,
`useTabs`) were removed.

Verified: 35 backend tests pass, Ruff clean, production frontend build passes
(`vue-tsc` + Vite), and a live API run created a React profile, produced maturity
starts (e.g. `TF-08` skipped at 4/4), advanced a concept, served bridges for all
five stacks, and returned `mode="fallback"` with a curated quiz when the provider
was unavailable.

**New decisions**

- **D14:** organize the curriculum by paradigms, not languages; keep one concept
  graph and attach a per-stack anchor to each concept. Scales to five backgrounds
  without duplicating content.
- **D15:** maturity (0–5) is the primary measure; skip/brush-up/learn become a view
  over the gap. Start = `round(transfer × target)`, target is 4 for Terraform and
  3 for AWS.
- **D16:** the path is a single line of dots, not a DAG. Prerequisites gate dots,
  but the promise stays "the exact path", which is easier to read and demo.
- **D17:** curated rules and bridges are the source of truth; the agent may
  personalize wording and write checks but never changes maturity or verdicts,
  and always degrades to curated content with a visible fallback state.
