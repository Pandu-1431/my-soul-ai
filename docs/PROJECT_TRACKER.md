# MY SOUL AI — Project Tracker

Single source of truth for building MY SOUL AI from the prototype to the full product.
Read this at the start of every session; update it at the end of every step.

## Vision
The owner's product idea lives in 8 Mermaid diagrams in `docs/blueprint/` (originally `MY_SOUL_AI_MASTER.zip`):
architecture, central brain flow, 14 departments, research pipeline, memory, approval/security, infrastructure, roadmap.
The current code (SQLite + Starlette + HTML, built on Android/Termux) is a working prototype. It moves to `legacy/` and its logic is ported, not thrown away.

## Working agreement
- We build step by step. Claude proposes each step; the owner approves before it runs.
- Every approval request states: **what**, **why it is needed**, and **cost** (free choices preferred; anything paid is flagged clearly).
- Harness engineering: specs and tests first, `make check` must pass, one branch + pull request per phase.
- Never commit secrets or personal data. The SQLite database is intentionally not in git.

## Decisions
| Date | Decision | Reason |
|---|---|---|
| 2026-11-19 | Backend: Python FastAPI | Keeps ~4,400 lines of existing Python logic |
| 2026-11-19 | Frontend: Next.js (App Router) + TypeScript + Tailwind, installable PWA | Blueprint diagram 07 |
| 2026-11-19 | Database: PostgreSQL + pgvector, SQLAlchemy 2 + Alembic | Blueprint; pgvector covers optional vector search |
| 2026-11-19 | Hosting (free tiers): Vercel (web + FastAPI as Python functions), Neon (Postgres + pgvector), GitHub Actions scheduled jobs (background work) | Owner chose free hosted services |
| 2026-11-19 | Local dev: Homebrew Postgres on the Mac instead of Docker | Docker not installed; Homebrew is lighter and free |

## Phases
Status: ⬜ not started · 🟨 in progress · ✅ done

| Phase | Scope | Status |
|---|---|---|
| M0 | Harness + skeleton: tools, `legacy/`, monorepo layout, CLAUDE.md, `make check`, guardrails, blueprint into repo | 🟨 |
| M1 | PostgreSQL schema + migrations + SQLite→Postgres import | ⬜ |
| M2 | Port backend to FastAPI, merge duplicate versions, parity tests | ⬜ |
| M3 | Authentication + sessions (roadmap P1) | ⬜ |
| M4 | Next.js PWA: dashboard, chat, UPSC, approval inbox shell (P2, P8) | ⬜ |
| M5 | User-controlled memory (P3) | ⬜ |
| M6 | Central brain flow + research pipeline + routing evals (P4, P5) | ⬜ |
| M7 | Approval engine + audit log (P7) | ⬜ |
| M8 | Connectors behind approval (email, calendar, social, documents) | ⬜ |
| M9 | Specialist departments, one per PR (P9) | ⬜ |
| M10 | Deploy, backups, monitoring (P10) | ⬜ |

## Open items
- Phone database (`~/my-soul-ai/database/mysoul.db` in Termux) is not in git — by design. Needed for the M1 import; transfer method to be agreed then.
- GitHub CLI not yet logged in (`gh auth login`) — needed when we open the first pull request.
- Tests show a harmless deprecation warning (Starlette prefers `httpx2` over `httpx`); swapping packages was blocked by the auto-mode safety check, so the owner decides later.
- Web app has lint + type checks but no unit test runner yet; add Vitest in M4 when real UI arrives.
- No GitHub Actions CI yet; add it when M0 is pushed (free for public repos; 2,000 free minutes/month for private).
- PostgreSQL 17 is keg-only in Homebrew: binaries at `/opt/homebrew/opt/postgresql@17/bin` (not on PATH by default).

## Dev environment (Mac)
Node 26.13.1 · npm 11.20 · Python 3.12.16 (`python3.12`) · PostgreSQL 17.12 running as a Homebrew service on localhost:5432 · pgvector 0.8.7 · gh 2.105.0

## Current step
M0 step 2 done on branch `m0-harness` (committed locally, not pushed). Next: M0 step 3 — push branch + open pull request + GitHub Actions CI (awaiting approval).

## Session log
- 2026-11-19: Studied prototype and blueprint. Agreed stack, hosting and working agreement. Created this tracker.
- 2026-11-19: M0 step 1 done — installed Node, Python 3.12, PostgreSQL 17 + pgvector, GitHub CLI; Postgres service started and pgvector verified.
- 2026-11-19: M0 step 2 done — prototype moved to `legacy/`, blueprint into `docs/blueprint/`, FastAPI skeleton (`/api/health` + test, Alembic, mypy strict, ruff), Next.js 16 skeleton, Makefile (`make dev`/`check`/`check-fast`), CLAUDE.md, `.claude/settings.json` (deny .env/database reads and git push; Stop hook runs `make check-fast`). Local DBs `mysoul_dev`/`mysoul_test` created. `make check` passes; live `/api/health` returns ok.
