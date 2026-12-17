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
| M0 | Harness + skeleton: tools, `legacy/`, monorepo layout, CLAUDE.md, `make check`, guardrails, blueprint into repo | ✅ |
| M1 | PostgreSQL schema + migrations + SQLite→Postgres import | ✅ |
| M2 | Port backend to FastAPI, merge duplicate versions, parity tests | ✅ |
| M3 | Authentication + sessions (roadmap P1) | ✅ |
| M4 | Next.js PWA: dashboard, chat, UPSC, approval inbox shell (P2, P8) | ✅ |
| M5 | User-controlled memory (P3) | ✅ |
| M6 | Central brain flow + research pipeline + routing evals (P4, P5) | ✅ |
| M7 | Approval engine + audit log (P7) | ✅ (local) |
| O1 | Orchestration core: goal -> plan (steps across departments) -> run -> synthesize; `orchestration_runs/steps` tables, `/api/orchestrator`, tests | ✅ (local) |
| O2 | Command Center UI: multi-dimension input (goal, departments, priority, deadline, research on/off), live run view, per-step decision gates (approve/edit/skip/stop) | ✅ (local) |
| O3 | Department collaboration (diagram 03 edges), shared-memory write-back policy, plan templates (UPSC week, F9 launch, NGO event) | ✅ (local) |
| O4 | Autonomous loop: scheduled runs (GitHub Actions), daily brief, follow-up proposals; every external step still approval-gated | ✅ (local; scheduling wired in M10) |
| M8 | Connectors behind approval (email, calendar, social, documents) | 🟨 email (SMTP), calendar .ics and documents done (local); Google OAuth + social posting need owner accounts |
| M9 | Specialist departments (P9) | ✅ foundations for all 12 + M9b P1 professional features (local) |
| M10 | Deploy, backups, monitoring (P10) | 🟨 prep done (preflight, backup+verify, Vercel/headers/workflow config, runbook); deploy needs owner's Neon + Vercel accounts |

## Open items
- Phone data imported into local `mysoul_dev` only (copy kept at `~/Downloads/my-soul-ai-main/mysoul_transfer.db`, outside git). It reaches Neon only when we deploy (M10), by re-running `make import-legacy` against Neon.
- The prototype's `/notes` endpoints are merged into `/api/memories` (same table in the prototype).
- Real AI on the Mac: owner copies the Gemini key into `apps/api/.env` as `MYSOUL_AI_PROVIDER=gemini` + `MYSOUL_AI_API_KEY=...` (Claude cannot read .env). Tests force mock mode regardless.
- Not ported (unused in the prototype's chat): brain.py v1 keyword list, central_brain_v4 unified-memory result, conversation_memory search. Revisit conversation search in M5 as an opt-in feature.
- Memories reach the AI only when the owner turns on "Share memories with the AI" on the Memory screen (per-user DB setting since M5; off by default).
- When deploying (M10): set `MYSOUL_ENV=production`, `MYSOUL_TRUST_PROXY_HEADERS=true`, and `MYSOUL_ALLOWED_ORIGINS` if the web app is on another origin.
- Owner password set on local `mysoul_dev` (2026-11-19).
- Possible improvement (M6): OpenAlex often returns works without abstracts, which are skipped; request extra results and keep those with abstracts.
- The 3 imported notes are type `general`; the owner can now reclassify them on the Memory screen.
- Tests show a harmless deprecation warning (Starlette prefers `httpx2` over `httpx`); swapping packages was blocked by the auto-mode safety check, so the owner decides later.
- PostgreSQL 17 is keg-only in Homebrew: binaries at `/opt/homebrew/opt/postgresql@17/bin` (not on PATH by default).

## Dev environment (Mac)
Node 26.13.1 · npm 11.20 · Python 3.12.16 (`python3.12`) · PostgreSQL 17.12 running as a Homebrew service on localhost:5432 · pgvector 0.8.7 · gh 2.105.0 (logged in as Pandu-1431; repo is private)

## Current step
2026-12-02: PRs #14–#16 (O1–O4, M8, M10 prep) merged to main. PR #17 (UPSC P2: Sociology, GS4 cases, essays) had conflicts; main merged into `m9e-upsc-p2` locally, awaiting owner push. Next: owner creates Neon + Vercel accounts and follows `docs/deploy.md`; remaining UPSC P2: fact & data bank, scheme registry.

## Session log
- 2026-12-17: M9 UPSC P2 fact & data bank (worktree branch from `m9e-upsc-p2`): kind `fact` (indicator, value, unit, period, geo, source required, `verified` needs a source URL, nothing seeded), `GET /api/d/upsc/facts/changes` (delta and %delta per spec, None % from a zero base), `POST /api/d/upsc/facts/refresh` (World Bank GDP growth/inflation/unemployment for India, once a day, no duplicate periods, failures reported; MoSPI not pulled because its response shape is unverified), page `/upsc/facts`; no migration; 14 API + 8 web tests; not yet checked visually at 390/1280px.
- 2026-12-02: M9 UPSC P2 #3 on `m9e-upsc-p2`: Essay planner: kind `essay_plan` (thesis, dimensions with kind/point/example, counter-view, hook, quotes, conclusion), `/api/d/upsc/essays/{weekly, {id}/budget, {id}/review}`: 8 rule checks (thesis, >= 4 points, >= 3 kinds, examples, counter-view, hook, way-forward conclusion, quotes verified), unused PESTLE+SEPIA angles with a question each, word/time budget (10% intro, 10% conclusion, body split; 10 min planning + 10 review), weekly target of 1 only in the Mains sprint (IST Monday boundary; suggests unplanned PYQ essay topics), AI examiner that is told never to supply quotes/statistics. Spec rule kept: quotes are owner-verified only (a quote counts only with verified + author + source). `/upsc/essays` checked at 390px/1280px with real Gemini. Renamed case/essay review schemas (`CaseReview`, `EssayReview`) because two `ReviewOut` classes made OpenAPI namespace them. Remaining UPSC P2: fact & data bank, scheme registry.
- 2026-12-02: M9 UPSC P2 #2 on `m9e-upsc-p2`: GS4 case-study lab: kind `case_study` (dilemma, facts, stakeholders, values, laws, options with who-each-helps, chosen, justification), `GET /api/d/upsc/cases/framework` (6 steps; Nolan principles, Gandhi's talisman, 2nd ARC prompts), `POST /api/d/upsc/cases/{id}/review` = 6 rule checks (dilemma, every stakeholder addressed by an option, >= 2 values, a law named, >= 2 options with one chosen, justification covers law/conscience/public interest by keywords) + AI examiner critique when connected (case sent as data), result saved on the case; `/upsc/cases` guided form checked at 390px/1280px with real Gemini. Honest limit shown in the UI: the checks see structure and keywords, not whether the ethics is sound (the AI critique found a too-binary dilemma in a case that scored 100%). Remaining UPSC P2: fact & data bank, scheme registry, essay planner.
- 2026-12-01: M9 UPSC P2 #1 on branch `m9e-upsc-p2` (from main): Sociology optional studio: kind `thinker` + 11 seeded thinkers (textbook starter notes, never overwrite owner edits), `/api/d/upsc/sociology/{seed,overlap,drill,check}`: least-practised concept-to-Indian-example drill (AI question when connected, built-in otherwise), 4 deterministic answer checks (concept, thinker credit accent-insensitive, Indian example, detail) + examiner view with a real AI (answer sent as data), thinker -> Sociology Paper I/II and GS1 syllabus links; `/upsc/sociology` page checked at 390px/1280px with real Gemini. Remaining UPSC P2: fact & data bank, scheme registry, GS4 case lab, essay planner.
- 2026-12-01: M10 prep on branch `m10-deploy-prep` (stacked on `m8-connectors`): `make preflight` (production settings, no secrets printed), `make backup` / `make backup-verify` (pg_dump to ~/MySoulBackups 0600, restore into scratch DB, row counts must match; verified on mysoul_dev: 22 tables / 470 rows), API `no-store` + nosniff and web security headers, `MYSOUL_API_ORIGIN` production rewrite (verified in routes-manifest), Vercel entry files (unverified until deploy), gated `daily-brief.yml`, `docs/deploy.md`. Owner still to do: push branches, Neon + Vercel accounts, then follow the runbook.
- 2026-12-01: M8 first slice on branch `m8-connectors` (stacked on `o1-orchestrator`): `app/connectors/` (SMTP/fake email, .ics and document files in `MYSOUL_EXPORT_DIR`), approval actions `email.send`, `calendar.event.create`, `document.save` (spec `docs/connectors.md`), engine refuses unconfigured connectors at proposal time (`Action.ready`), Approvals page "Propose an action" form. 40 new tests incl. tamper/expiry/reuse/parallel-race/header-injection/path-escape. Push of `o1-orchestrator` is blocked for Claude by the deny rule: owner runs `! git push -u origin o1-orchestrator`.
- 2026-12-01: O4 autonomy: runs can pause after each step for the owner's decision (continue / stop, edit or skip remaining steps; migration 0010), daily brief (`POST /api/orchestrator/brief`, `make daily-brief EMAIL=...`, one per day, idempotent) built from due revisions + pending approvals. Verified in headless Chrome at 390px with real Gemini and the CLI against mysoul_dev (run removed afterwards). Scheduling via GitHub Actions waits for M10 (needs deployed DB + secrets). Fixed: finished steps no longer show edit/skip controls. Lesson: Alembic drop_constraint takes the short name too (naming convention adds the prefix).
- 2026-12-01: O3 collaboration: diagram 03 links (`orchestrator/links.py`), 4 plan templates (UPSC week, F9 launch, NGO event, career sprint), steps show what they receive from linked departments (linked outputs sent first and labelled), suggested partner departments can be added to a plan, and a finished run can propose saving its outcome as a memory through the approval engine (nothing saved until approved). 10 new tests; UI checked at 390px and 1280px. Test session/runs removed from mysoul_dev.
- 2026-12-01: O2 Command Center (`/command`): goal form (departments, priority, deadline, research), plan review with edit/skip per step, Run with live step polling, final answer, recent runs; Command added to nav. Verified in headless Chrome at 390px and 1280px with real Gemini (found and fixed a phone grid overflow). Gates are before the run (edit/skip/cancel); pausing between steps comes with O4. Temp test session and test runs removed from mysoul_dev.
- 2026-12-01: O1 orchestrator (spec `docs/orchestrator.md`): migration 0009, planner (owner-picked / AI / keyword), runner (once-only claim, no transaction across AI calls, prior outputs as untrusted data), `/api/orchestrator/runs` (plan, list, get, patch step, execute, cancel), added to export + delete-everything. 15 new tests; `make check` rc=0. Next: O2 Command Center UI.
- 2026-11-19: Studied prototype and blueprint. Agreed stack, hosting and working agreement. Created this tracker.
- 2026-11-19: M0 step 1 done — installed Node, Python 3.12, PostgreSQL 17 + pgvector, GitHub CLI; Postgres service started and pgvector verified.
- 2026-11-19: M0 step 2 done — prototype moved to `legacy/`, blueprint into `docs/blueprint/`, FastAPI skeleton (`/api/health` + test, Alembic, mypy strict, ruff), Next.js 16 skeleton, Makefile (`make dev`/`check`/`check-fast`), CLAUDE.md, `.claude/settings.json` (deny .env/database reads and git push; Stop hook runs `make check-fast`). Local DBs `mysoul_dev`/`mysoul_test` created. `make check` passes; live `/api/health` returns ok.
- 2026-11-19: M0 step 3 done — GitHub login, CI workflow (`.github/workflows/check.yml`, ~1.5 min/run), PR #1 passed CI and was squash-merged to `main` (347eccd). Push policy: Claude cannot push; owner runs `! git push`.
- 2026-11-19: M1 — schema (14 tables, CHECK rules, 14 departments seeded, append-only audit_log) as Alembic migration 0001; importer with verified counts; 21 tests pass. Phone data imported into `mysoul_dev`: 18 conversations (incl. 1 for 2 orphan messages), 110 messages, 3 memories; per-department counts match the phone.
- 2026-11-19: PR #2 merged (c20d059). M2a — `/api/departments`, `/api/memories` (create/search/get/delete, prototype keyword search), `/api/conversations` (list/create/messages); 38 tests; verified on imported data (14/18/3).
- 2026-11-19: M2b — AI gateway ported to `app/ai/gateway.py` (mock / Gemini with 1s,2s retries / OpenAI-compatible / free OpenRouter fallback), httpx with simulated providers in tests; settings renamed MY_SOUL_AI_* → MYSOUL_AI_*; 70 tests.
- 2026-11-19: M2c — one central brain (`app/brain/`): routing_v2 phrases, weighted memory recall, context builder, UPSC prompts (verified identical), CSAT exact maths, `POST /api/chat` with the prototype's fallback reply; 99 tests; live mock chat verified on the test database.
- 2026-11-19: M2d — research ported to `app/research/` (Wikipedia + OpenAlex discovery, source-grounded research, evidence comparison, auto and multi-source verification); 5 endpoints under `/api/research`; prompts verified identical; 123 tests; live Wikipedia/OpenAlex call verified.
- 2026-11-19: M2e — UPSC records, progress, analytics, study plan, daily schedule in `app/upsc/` with 8 endpoints under `/api/upsc`; "today" uses `MYSOUL_TIMEZONE` (Asia/Kolkata); hand-computed parity tests; 159 tests. **M2 complete.** UPSC dashboard page moves to M4.
- 2026-11-19: M3 — login with argon2 password hashes, hashed session tokens in an HttpOnly SameSite=Lax cookie (30 days), DB-backed rate limit (5/email, 20/IP per 15 min), all feature routes require login (route-walking test), cross-site write blocking, API docs hidden outside development, `make set-password`; migration 0002 (applied to local `mysoul_dev`); 176 tests; live login/logout verified.
- 2026-11-19: Independent code review of M2+M3 (10 findings, all fixed with regression tests): login timing leak, rate-limit race, owner lockout, spoofable client IP, unpruned login attempts, per-request session write, expired memories recalled, AI call inside a DB transaction, oversized-score 500, undocumented settings. M2 alone: 162 tests; M3: 184 tests.
- 2026-11-19: PRs #3 (M2) and #5 (M3) merged (#4 auto-closed when its base branch was deleted; replaced by #5). Owner set local password.
- 2026-11-19: M4 — Next.js app: login, signed-in shell (sidebar / phone tab bar), home dashboard, chat (Markdown + KaTeX, department picker), memories, UPSC (stats, plan, timetable, revisions, logging forms), approvals inbox placeholder; installable PWA (manifest + icons); typed API client from OpenAPI with a stale-types check; Vitest. Verified live through the dev proxy and by phone/desktop screenshots via headless Chrome; fixed page-scroll and Chrome scrollIntoView issues found that way.
- 2026-11-19: PR #6 (M4) merged. M5 — edit memories (`PATCH /api/memories/{id}`, null only allowed for expiry), retention rule (temporary → 7 days), per-user "share memories with AI" switch (`/api/settings`, migration 0003, replaces the env var), chat shows matched memories and whether they were shared; 195 API tests; verified by phone screenshots incl. edit and switch states.
- 2026-11-19: PR #7 (M5) merged. M6 —
  M6a: `evals/routing_cases.json` (94 labelled questions, all 14 departments), `make eval-routing`, plural-aware keywords (74→79/94), regression floor test.
  M6b: AI routing fallback when no keyword matches (strict department-id answer, never with mock), per-user `ai_routing` setting (migration 0004), Settings screen; `/api/settings` is PATCH.
  M6c: research saved as reports (migration 0005) with claims labelled by a fixed rule (disputed / confirmed on 2+ hosts / developing / unverified); Research screen.
  M6d: "Research this" in chat (diagram 02): sources gathered, answer cites [S1]…, report saved and linked from the reply (migration 0006).
  233 API tests. Commit-gating lesson recorded (one failing commit amended before push).
- 2026-11-19: PR #8 (M6) merged. M7 — approval engine (`app/approvals/`): propose (validate, SHA-256 fingerprint of canonical action, 30-min expiry), approve-and-execute (ownership, status, expiry, shown-fingerprint and stored-payload checks; conditional single-use claim; execute once; verify; audit every step incl. blocked/failed/expired), reject; actions `memory.create`, `upsc.revision.schedule`; `/api/approvals`, `/api/audit`; Approvals inbox + Audit log screens. Race test made to truly collide (barrier) and proven to fail without the single-use guard. Walk-through found and fixed: approved temporary memories skipped the 7-day retention rule. 250 API tests.
- 2026-11-20: M9 — department kit (department_items table, migration 0007, auto-discovered routers, AI helpers, propose_action) + 12 workspaces built by parallel agents in worktrees (round 1 wasted: agents misread "dont again bash" as "no Bash"; round 2 succeeded), reviewed, merged, post-merge fixes (kit 422s, archived cards, HTTPS redirect hops, Markdown escaping, deletion erases approval contents, PIB English feed). 655 API + 145 web tests. Live: 80 real PIB/The Hindu articles fetched.
- 2026-11-20: Owner added a free Gemini key locally; real AI verified. Routing with AI fallback: 91/94 = 97% (keywords alone 79/94 = 84%).
- 2026-11-20: Professional specs committed (0099266) on `m9b-professional`; 7 build agents started for the P1 features.
- 2026-11-21: M9b P1 built by 7 parallel agents (paused twice by usage limits, resumed). UPSC: official syllabus (173 lines) + PYQ heat-map, answer-writing lab, mock analyser + mistake register, countdown/phase + 1-3-7-21-45-90 revision mirrored into upsc_revisions. Newspaper: 6 more feeds, CA notes tagged to syllabus nodes, monthly compilation. F9: pipeline/proposals, GST invoices + receivables aging, compliance calendar, 13-week cash flow, KPI scorecard + weekly review. Finance: FIFO ledger, free EOD prices (AMFI/NSE), XIRR, decision journal with Brier calibration, venture evaluator, market tile. NGO: setup navigator, compliance calendar, volunteer consent/attendance, event outputs + weather go/no-go, Theory of Change/logframe. Creative: brand kit + WCAG contrast, brief→variants, browser-rendered posters (PNG/PDF), content calendar. Growth: OKRs + Sunday review, time-blocking/audit, vocabulary + drills, tech radar/signals/forecasts. Spec worked examples are exact test assertions (creative spec's 8.42 contrast corrected to 8.44 by exact WCAG maths). Visual check found and fixed one phone overflow (syllabus page). Lesson: Next/Turbopack build fails through a symlinked node_modules in worktrees; use an APFS clone (`cp -Rc`).
- 2026-11-21: M9c — UPSC expert mentor (spec `docs/professional/upsc-mentor.md`): `knowledge_chunks` table (migration 0008, pgvector 768 + HNSW, full-text fallback, per-user, idempotent ingest of syllabus/PYQs/CA notes/answers/study notes/mistakes, memories only when sharing is on), `gateway.embed()` (Gemini `gemini-embedding-001` free; mock hashed bag-of-words), learner model (mastery m ← m + 0.3(score − m), levels at 0.4/0.75, promotion), endpoints `/api/d/upsc/mentor/*` (placement, lesson with examiner lens + citations, practice + grading, daily next step, ask), UPSC chat answers cite retrieved knowledge, `/upsc/mentor` page. Honest framing: retrieval + expert instructions + learner model, not fine-tuning. Stray empty `core/` folder deleted.
- 2026-11-21: Owner pushed m7-approvals, m9-departments, m9b-professional, m9c-mentor; stacked PRs #9–#12 opened.
