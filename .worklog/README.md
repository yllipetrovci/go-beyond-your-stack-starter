# Work log

Record the decisions that shaped your solution, and why you made them. Pick real choices you had to weigh, not every small step. Judges and reviewers read this alongside your code, demo and agent files.

Keep it short: a few lines per field is enough. Don't put your name or other personal details in this file.

## Linking decisions to your git history

Every decision must be traceable in your commits. Follow these three rules:

1. **Give each decision an ID**: `D1`, `D2`, `D3`, and so on, in the order you make them.
2. **Log it when you make it.** Add the entry to this file in the same commit as the first code that carries the decision out, or in an earlier commit. Don't write the log at the end.
3. **Tag every commit that carries the decision out** with a trailer on the last line of the commit message:

   ```
   Add retry wrapper for outbound HTTP calls

   Decision: D4
   ```

   A commit that carries out more than one decision gets one trailer line per decision.

Don't squash, rebase or force-push your history, because that removes the link between this log and your code.

Check your links before you submit:

```
git log --grep="Decision: D4" --oneline
git log --oneline -- .worklog/README.md
```

The first command should list the commits for that decision. The second should show this file growing over the five days, not appearing in one commit at the end.

## About your build

| | |
|---|---|
| Stack you built in | Python 3.12 (FastAPI + SQLite) with a Vue 3 + Vite + TypeScript UI |
| Interface (API, CLI, UI, other) | Local web UI + REST API |
| Coding agent(s) and model(s) | OpenCode agent (see agent files in the repo) |
| LLM used in the agent feature | OpenAI-compatible endpoint via `LLM_BASE_URL` / `LLM_MODEL`; curated fallback when unavailable |
| Extensions built, if any | Per-stack bridge bank, measurable 0–5 maturity, dots-and-line journey, agent-written checks with degraded mode |

## Decisions

D1–D13 are recorded in `PLAN.md` (§15, §18). The decisions that shaped the final
bridge/maturity redesign follow.

### D14. Organize the curriculum by paradigms, not languages

- **When:** day 2
- **Area:** product / data
- **Context:** the first version assumed a React background. The learner may come
  from Python, Java, C#, or Docker/Kubernetes instead.
- **Options considered:** duplicate the concept graph per language; keep one graph
  and attach per-stack anchors; generate analogies only with the LLM.
- **Choice:** one concept graph, one bridge card per concept, with an anchor for
  each of five backgrounds. Curated first, agent-personalized second.
- **Why:** content stays maintainable and the same concept can be taught five ways.
  Trade-off: manual anchor writing for 23 concepts.
- **Agent's role:** drafted the anchors and validation; I cut forced metaphors for
  AWS concepts and added an honest `plain` explanation instead.
- **Commits:** pending — tag with `Decision: D14`
- **Looking back:** same choice. A per-language graph would have drifted apart.

### D15. Make maturity the primary measure

- **When:** day 2
- **Area:** algorithm / interface
- **Context:** skip/brush-up/learn is a verdict, not progress. The demo needed a
  number that visibly moves.
- **Options considered:** percent of concepts done; minutes remaining only; a 0–5
  maturity per concept with effort-weighted aggregates.
- **Choice:** start = `round(transfer × target)`, Terraform targets 4, AWS targets
  3, progress = `(current − start) / (target − start)`. Verdicts derive from the gap.
- **Why:** deterministic, testable, and it makes the journey line and the headline
  agree. Trade-off: one more concept to explain in the UI.
- **Agent's role:** implemented scoring and clamping; I set the target split so AWS
  is "understand", not "build alone".
- **Commits:** pending — tag with `Decision: D15`
- **Looking back:** same. The number is what makes the demo land.

### D16. Use a single line of dots, not a DAG

- **When:** day 2
- **Area:** interface
- **Context:** prerequisites form a graph, but a branching canvas is hard to read in
  a three-minute demo.
- **Options considered:** interactive DAG; tabs of columns; one linear line where
  prerequisites gate dots.
- **Choice:** one linear journey line. Locked dots stay visible but dimmed; the
  connector becomes solid as steps are climbed.
- **Why:** "the exact path" is the promise; a line shows it in one glance. The DAG
  remains in the data, so a graph view can come later.
- **Agent's role:** built the component and states; I rejected a branching layout
  for the demo.
- **Commits:** pending — tag with `Decision: D16`
- **Looking back:** same. If there were more time, an optional graph view.

### D17. The agent enriches; curated content stays authoritative

- **When:** day 2
- **Area:** agent setup
- **Context:** judging includes LLM failure, and an expired key must not break the
  lesson.
- **Options considered:** LLM-first with no fallback; curated-only; curated rules
  plus agent enrichment and a deterministic fallback.
- **Choice:** curated bridges and deterministic quizzes are built first. The agent
  may reword, personalize, and write a check, but never changes maturity or
  verdicts. Any failure returns `mode="fallback"` with HTTP 200.
- **Why:** reproducible scoring and a demo that survives a dead provider. Trade-off:
  the agent's role is narrower than a fully generative tutor.
- **Agent's role:** implemented the adapter, JSON parsing and the fallback; I chose
  the visible "agent offline" state over hiding the failure.
- **Commits:** pending — tag with `Decision: D17`
- **Looking back:** same. Failure is part of the demo, not an embarrassment.

## Anything else

Known limits: the journey line is linear; there is no remote Terraform backend or
real AWS apply in the demo; the agent needs an OpenAI-compatible endpoint. Next
steps would be an optional graph view, session time-boxing, and a safe `plan`
sandbox.
