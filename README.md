# Bridgeform

**Terraform, in the stack you already know.**

Bridgeform is a learning tool for developers moving into Terraform/AWS. You pick
the background you know best (TypeScript/React, Python/Django, Java/Spring,
C#/.NET, or Docker/Kubernetes); the app transfers that knowledge onto every
Terraform concept, sets a measurable starting maturity, and shows the remaining
climb as a dots-and-line journey. Each concept comes with a bridge card: the shared
idea, an anchor in your own stack, and where the analogy breaks. An agent
personalizes the card and writes a check, with a curated fallback when the LLM is
unavailable. A lesson only moves forward after that check is answered correctly —
the API stores the answer, so progress cannot be clicked through.

**Built with:** Python 3.12 + FastAPI + SQLite, and Vue 3 + Vite + TypeScript.
The declared build stack is Python; Vue is the UI.

### Run locally

```powershell
# 1. Backend (from the repo root)
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements-dev.txt
backend/.venv/Scripts/python.exe -m uvicorn app.main:app --reload --app-dir backend

# 2. Frontend (second terminal)
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. The Vite dev server proxies `/api` and `/health` to
`http://127.0.0.1:8000`. API docs are at `http://127.0.0.1:8000/docs`.

No keys are required: without `LLM_API_KEY` the agent endpoints return curated
content with `mode="fallback"`, which is also the demo of graceful degradation.
Copy `backend/.env.example` to `backend/.env` to enable the LLM. Never commit it.

The model, data files, API and new UI are documented in `docs/concept.md`. Design
history and decisions are in `PLAN.md` and `.worklog/README.md`.

---

# Go beyond your stack  

**Build learning paths in an unfamiliar stack**

This repo contains the info to get you started with this challenge and submit your solution.

Questions go to the [#hackathon-2026](https://proxify.slack.com/archives/C0CM2646JDD) channel in the network Slack.

## Your distance and stacks

Your distance (close, medium, or far) and available stacks are on your dashboard in the Proxify Hackathons app. Pick one stack for your solution and start building with it.

## In this repo

- **`README.md`**: the one you and your agents are reading now.
- **`skills.json`:** the skill graph, a simplified version of Proxify's skill taxonomy.
- **`.worklog/README.md`:** the work log template.
- **`STACK_TIERS.md`:** the stack tiers table, showing the stacks in each distance for every home stack.

Clone this repo, then copy these files into your own new repository and build there. You can't push to this one. Your first commit in your own repository comes after kick-off.

## What you need

You need git and a coding agent signed in with your own account.

**Never keep a secret.** No keys, tokens or `.env` values in your repo, your logs or the data your service stores.

## The five core capabilities of your solution

All five core capabilities must be shown working on screen in your demo.

| Capability | It must |
|---|---|
| Skill profile | Store skills, levels, experience and goal (a role, a project or a new stack) of users. |
| Gap analysis | List the skills missing for the goal, starting from the skill graph. Additional skills can be added or removed. |
| Learning path | Show the path to achieve the missing skills. |
| Progress check | Tell when a step is done, what comes next, and what happens if the path changes. |
| Agent feature | Show how the use of LLM/agent changes the experience. |

Judges score every entry the same way. Your video must show the five core capabilities working. Then we score how idiomatic your code is in the stack you built in, and how well your agent feature works, including when an LLM call fails.

## Extensions

Done with the five core capabilities? Go further with features of your own, and show each one in your video. Extensions don't add points, but if two shortlisted entries are tied, the one with more extensions wins.

## Interface and running it

- Any interface works: API, command line or UI.
- Your README explains how to run it locally.

## Submission checklist

| Item | What we need |
|---|---|
| Repository | A link to your code in your own public repository. |
| README | Names the stack you built in and explains how to run the service locally. |
| Stack | The stack you built in, entered in the submission form. |
| Demo video | Up to 3 minutes, screen recording only. All five core capabilities running on screen. Host it anywhere (YouTube, Vimeo, Loom) and send the link. |
| Decision log | Your main decisions and why you made them. Use the template, keep it under 200 lines, and be kind to the humans that will read it. |
| Agent files | Your agent configuration as it lives in your repo (for example AGENTS.md, hooks, plugins, a `.claude` folder), plus any session logs your tool keeps. There's no set format. Remove paths, emails and account IDs from your logs before you submit. |
| Git history | Keep it as it is: don't squash, rebase or force-push. |

If your tool keeps no session logs, you can still submit your solution. The downside is that your agentic engineering practice will not be reviewed.

## Where to submit

Submit using the challenge page in the Proxify Hackathons app, **before Wed 9 Dec, 09:00 CET**. Results come on Mon 14 Dec, 12:00 CET.

## Rules reminder

- Solo.
- No client code or client data in your repo, your video or your examples.
- Your first commit comes after kick-off. Public templates, generators, libraries, plugins, and skills are fine; your own earlier code isn't, unless it's a public plugin or skill you wrote that other people already use.
- Build in one of the stacks that was assigned based on your distance tier. Solutions built in a different stack are discarded.
- Deadline: Wed 9 Dec, 09:00 CET.
