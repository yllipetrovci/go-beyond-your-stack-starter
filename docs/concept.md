# Bridgeform — the bridge & maturity model

Bridgeform teaches Terraform by transferring what you already know. The model has
three layers: a **background**, a **bridge** per concept, and a **maturity** score
that makes progress measurable.

---

## 1. Backgrounds (not just React)

The learner picks the stack they know best. Nothing in the curriculum assumes
React; React is only one anchor set.

| id | Label | What the anchors lean on |
|---|---|---|
| `typescript` | TypeScript / React | components, props, render, reconciliation |
| `python` | Python / Django | models, migrations, packages, `.env` |
| `java` | Java / Spring | beans, Maven lifecycle, JPA/Flyway |
| `csharp` | C# / .NET | EF Core, DI, `dotnet` CLI, NuGet |
| `docker` | Docker / Kubernetes | manifests, `kubectl apply`, desired state |

Data: `backend/data/stacks.json`. Mirrored in `frontend/src/lib/stacks.ts` so the
intake screen renders before the API answers; the server validates on submit.

---

## 2. The bridge

Every concept has one teaching card (`backend/data/bridges.json`):

- **idea** — the universal concept, worded without Terraform jargon.
- **anchor** — the closest thing in *your* background, with a short snippet.
- **boundary** — where the analogy stops. This is the part you actually have to
  learn, and it is shown deliberately, not hidden.
- **plain** — for AWS concepts with no honest language analogy, a straight
  "this is a new domain" note instead of a forced metaphor.

Anchors are chosen **per concept**, not per user-session: `TF-07` (state) maps to
React's virtual DOM for a TypeScript learner, but to Django's migration ledger,
Flyway history, or `kubectl get all` for the others. The same universal idea,
different vocabulary.

```jsonc
{
  "code": "TF-07",
  "idea": "The engine's record of what it believes exists, so it can diff instead of recreate.",
  "boundary": "React's virtual DOM is in-memory. Terraform state is a persisted, shared, lockable file that can drift or be lost.",
  "anchors": {
    "python": { "label": "migrations ledger", "snippet": "...", "note": "A persisted ledger of what has been done." },
    "docker": { "label": "cluster state", "snippet": "kubectl get all", "note": "What the cluster has versus your manifest." }
  }
}
```

The agent personalizes the card and writes a check (see §5), but the curated
bridge is always the fallback and the source of truth.

---

## 3. Maturity (0–5), measured per concept

A single ruler is used everywhere:

| Value | Label |
|---|---|
| 0 | Never seen |
| 1 | Heard of |
| 2 | Can read |
| 3 | With help |
| 4 | Build alone |
| 5 | Can teach |

Each concept declares a **target**: Terraform concepts target `4`, AWS concepts
target `3`. The transfer rule does not just decide skip/learn — it sets where you
**start**:

```
start   = round(transfer_score × target)     # clamped to 0..target
gap     = target − start
verdict = gap ≤ 0 ? skip : gap = 1 ? brushup : learn
```

`transfer_score` is the same deterministic value as before: rule strength
(`high 1.0`, `medium 0.65`, `low 0.3`) × skill level factor (`0.2 … 1.0`). No
LLM is involved in the number, so the same profile always produces the same
starting line.

**Progress** is likewise measurable:

```
progress = (current − start) / (target − start)      # 0..1 per concept
```

- `POST /api/analyses/{id}/concepts/{code}/progress` with `{ "delta": 1 }` moves
  `current_maturity`, clamped to `[start, target]`, and re-derives the verdict.
- The summary aggregates maturity **weighted by concept effort**, so a 35-minute
  concept counts more than a 10-minute one.
- `remaining_minutes` shrinks as progress rises; the path never shows fake motion.

Terraform and AWS are intentionally different targets: you are expected to *build*
Terraform, but only to *understand* the AWS foundation.

---

## 4. The journey line

The UI is a single narrative, not five tabs:

1. **Intake** — two steps. First **your experience**: pick your background, describe
   what you have built, and the app writes a short profile paragraph from it. Then
   **goal & skills**, or "start from zero".
2. **Journey** — maturity headline (`current / target`, started at `start`), a
   progress bar, a **dots-and-line path**, a next-up card, and the full bridge bank.
3. **Bridge panel** — opens over the journey: *The bridge* / *Where it breaks* /
   *Check*, with `+1` / `−1` progress and "I already know this".

The path is **linear** on purpose. Prerequisites still gate a dot (it shows
`locked` until its prerequisites are covered), and the connector line turns solid
as each dot is climbed. A DAG is deliberately out of scope: the promise is "the
exact path", and a line is easier to read and demo than a graph.

Visual language: warm paper, editorial serif headings, muted ink, and one teal
accent. Status colours are reserved for meaning (green = done, amber = brush up,
blue = to learn).

---

## 5. Agent feature, including failure

`backend/app/services/agent.py` uses an OpenAI-compatible chat endpoint via
`urllib` (no SDK lock-in). It has two jobs:

- `POST /api/agent/explain` — personalize the bridge and return a quiz.
- `POST /api/agent/quiz` — return just the check.

Design rules:

- The curated bridge and a **deterministic quiz** are built first. They are always
  a valid response.
- If `LLM_API_KEY` is missing, the provider errors, times out, or returns
  malformed JSON, the endpoints return the curated content with
  `mode: "fallback"` and an `error` string. HTTP stays `200`; the learning flow
  never breaks.
- The UI labels the state honestly: *"Agent offline · curated"* with the reason,
  plus a retry affordance.
- The LLM may reword the idea, add one personalized sentence, and write a quiz.
  It never changes the maturity numbers or the semantic verdict.

The demo can therefore show both modes: the happy path when a key is valid, and a
deliberate expired-key/fallback path that still teaches.

---

## 6. API surface added for this model

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/stacks` | The five backgrounds |
| GET | `/api/concepts?stack=` | Every concept with its bridge for one background |
| GET | `/api/concepts/{code}/bridge?stack=` | One bridge card |
| POST | `/api/analyses/{id}/concepts/{code}/progress` | Move maturity by `delta` |
| POST | `/api/agent/explain` | Personalized bridge + quiz (fallback-safe) |
| POST | `/api/agent/quiz` | Check only (fallback-safe) |

Profiles and analyses now persist `stack_id`; concept scores persist
`start_maturity`, `target_maturity` and `current_maturity`. Existing SQLite files
are upgraded in place by `_ensure_columns()` in `backend/app/db.py`.

---

## 7. Why this shape

- **Honest transfer.** The boundary section prevents the classic failure mode of
  analogy-driven learning: believing Terraform state is just React state.
- **Two backgrounds, one curriculum.** Organizing by paradigm (declare → plan →
  apply → clean up) keeps content maintainable while the anchor layer scales to
  five stacks.
- **Measurable, not vibes.** Maturity gives the progress check a number, the path
  a finish line, and the demo a before/after that a judge can see.
- **Agent as enrichment, not oracle.** Deterministic scoring keeps verdicts
  reproducible and testable; the agent adds voice and checks, with a visible
  degraded mode.
