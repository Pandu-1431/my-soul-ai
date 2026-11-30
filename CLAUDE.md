# MY SOUL AI

Personal AI ecosystem: a central brain that routes requests to 14 departments, with personal memory, verified research, UPSC learning, and approval-gated external actions.

## Start here every session
1. Read `docs/PROJECT_TRACKER.md` — current phase, current step, decisions, open items.
2. The product vision is in `docs/blueprint/*.mmd` (8 Mermaid diagrams, the owner's own design). New work must fit it.
3. After finishing a step, update the tracker (phase status, current step, session log).

## Working agreement
- The owner approves every step. Before asking, state **what**, **why it is needed**, and **cost** (prefer free; flag anything paid).
- One phase = one branch + one pull request. Never commit to `main` directly. Never push without explicit approval.
- `make check` must pass before any commit. A Stop hook runs `make check-fast` automatically when `apps/` has uncommitted changes.

## Layout
| Path | What |
|---|---|
| `apps/api/` | FastAPI backend (Python 3.12). `app/` code, `tests/` pytest, `migrations/` Alembic |
| `apps/web/` | Next.js 16 App Router + TypeScript + Tailwind 4. **Read `apps/web/AGENTS.md` first** — this Next.js version differs from older docs; consult `apps/web/node_modules/next/dist/docs/` |
| `legacy/` | The original prototype (SQLite + Starlette + HTML, built on Android/Termux). Read-only reference: port its logic into `apps/`, do not extend it. Deleted once the new app reaches parity. |
| `docs/blueprint/` | Product vision diagrams |
| `docs/PROJECT_TRACKER.md` | Progress and decisions |

## Commands
| Command | Does |
|---|---|
| `make setup` | venv + npm install + local databases |
| `make dev` | API on :8000 and web on :3000 (web proxies `/api/*` to the API in development) |
| `make migrate` | Apply Alembic migrations to `mysoul_dev` |
| `make set-password EMAIL=...` | Set or reset a login password (prompts; run in your own terminal) |
| `make import-legacy SQLITE=... OWNER=...` | One-time import of the prototype's SQLite data |
| `make check` | Lint, format check, mypy strict, pytest, ESLint, TypeScript, Next build |
| `make check-fast` | Same without the Next build |
| `make eval-routing` | Score routing on `apps/api/evals/routing_cases.json` (`ARGS=--with-ai` adds the AI fallback; needs real AI) |
| `make api-types` | Regenerate `apps/web/openapi.json` + `src/lib/api-types.ts` after any API change (`make check` fails if stale) |

PostgreSQL 17 runs as a Homebrew service; binaries are in `/opt/homebrew/opt/postgresql@17/bin` (not on PATH).

## Rules
- **Secrets:** never read or print `.env` files; config comes from `MYSOUL_*` env vars via `app/config.py`. Document new settings in `apps/api/.env.example`.
- **Personal data:** the owner's SQLite database (phone) and any `database/` folder never enter git or test fixtures.
- **Tests:** API tests run against `mysoul_test` only (see `tests/conftest.py`). Never call real AI providers or external services in tests; use fakes.
- **External actions** (email, calendar, posting, file services) only run through the approval engine (`app/approvals/`, blueprint diagram 06): register an `Action` in `app/approvals/actions.py` (validate, describe, execute, verify), create it with `engine.propose`, and let the owner run it via `approve_and_execute`. Never call a connector directly — no exceptions, including "just for testing". Approval tests must try to break the lock (tamper, expiry, reuse, races).
- **Database changes** go through Alembic migrations; never edit tables by hand.
- API routes live under `/api/` so the web app and API share one origin on Vercel.
- **Auth:** every feature router is mounted with `Depends(get_current_user)` in `app/main.py`; only `/api/health` and `/api/auth/*` are public. `tests/test_auth.py` walks every route to enforce this; update its count guard when adding routes. Tests use `client` (logged in) or `anon_client`.
- **Commit only when `make check` exits 0** (check its exit code, not its output).
- Never hold a DB transaction open across a network/AI call: `session.commit()` before calling the AI, a source provider or any external service.
- Match existing style: ruff (line length 100), mypy strict, typed function signatures.
- **Web app:** pages live in `apps/web/src/app/(app)/` (signed-in, wrapped by `AppShell`) and `src/app/login/`. Call the API only through `api` / `unwrap` in `src/lib/api.ts` (typed from OpenAPI); load data with `useApi`. Unit tests are Vitest (`*.test.ts`). Check UI changes visually at phone width (390px) as well as desktop.
