# Deploy runbook (M10)

Free tiers, as decided in the tracker: **Neon** (Postgres + pgvector), **Vercel** (web and API as
two projects from this repo), **GitHub Actions** (daily brief). Everything below that is not marked
"you" is already in the repo and tested; the Vercel wiring is **unverified until the first deploy**
(it needs your account), so expect to adjust it once.

## What is ready
| Piece | Where |
|---|---|
| Production settings check (never prints secrets) | `make preflight` |
| Backup + restore proof | `make backup`, `make backup-verify` (to `~/MySoulBackups`, 0600) |
| API as a Vercel function | `apps/api/api/index.py`, `apps/api/vercel.json`, `requirements.txt` |
| One origin for the browser | `apps/web/next.config.ts` forwards `/api/*` to `MYSOUL_API_ORIGIN` |
| Security headers | web: nosniff, frame deny, referrer, permissions; API: nosniff + `no-store` |
| Scheduled brief | `.github/workflows/daily-brief.yml` (off until you enable it) |

## Steps (you)
1. **Neon:** create a free project, enable nothing special (pgvector is created by migration 0008).
   Copy the connection string; make it `postgresql+psycopg://USER:PASS@HOST/DB?sslmode=require`.
2. **Migrate Neon from this Mac** (the URL stays in your terminal, not in a file):
   `MYSOUL_DATABASE_URL='...' make migrate`
3. Optional, to bring your phone data: `MYSOUL_DATABASE_URL='...' make import-legacy SQLITE=... OWNER=...`
4. **Set your password on Neon:** `MYSOUL_DATABASE_URL='...' make set-password EMAIL=...`
5. **Vercel, API project:** import the repo, Root Directory `apps/api`. Environment variables:
   `MYSOUL_ENV=production`, `MYSOUL_DATABASE_URL`, `MYSOUL_AI_PROVIDER=gemini`, `MYSOUL_AI_API_KEY`,
   `MYSOUL_TRUST_PROXY_HEADERS=true`, `MYSOUL_ALLOWED_ORIGINS=["https://<your web domain>"]`.
6. **Vercel, web project:** Root Directory `apps/web`, env `MYSOUL_API_ORIGIN=https://<api project domain>`.
7. **Check before you trust it:** with the production values exported in your shell run
   `make preflight` (errors must be 0), then open the site, log in, and open `/api/health`.
8. **Backups:** `MYSOUL_DATABASE_URL='...' make backup && make backup-verify` (verify restores into a
   scratch database on this Mac, never onto Neon). Do it weekly; keep the folder off GitHub.
9. **Daily brief (optional):** in the GitHub repo add secrets `MYSOUL_DATABASE_URL`,
   `MYSOUL_AI_API_KEY`, `MYSOUL_OWNER_EMAIL` and the variable `SCHEDULED_BRIEF=true`.

## Learned on the first deploy (2026-12-17)
- Vercel installs Python dependencies from `apps/api/pyproject.toml`, not `requirements.txt`: keep both lists in sync.
- `apps/api/vercel.json` is `{}`: Vercel detects FastAPI itself, and a rewrite to `/api/index` made every route 404.
- Live: API `mysoul-api.vercel.app`, web `mysoul-web.vercel.app` (web proxies `/api/*` to the API).

## Known limits and risks
- **Request time limits.** An orchestrator run executes in one request; a long multi-step run may
  exceed a serverless time limit (check your plan's current limit). Mitigation: tick "Pause after
  each step" so each request runs one step.
- **No persistent disk on serverless.** Calendar `.ics` and document files need `MYSOUL_EXPORT_DIR`,
  so they work only when running on your Mac. Email (SMTP) works anywhere. Preflight warns.
- **Cold starts** make the first request after idle slower; `pool_pre_ping` already handles dropped
  database connections.
- **Cross-origin writes:** the API compares `Origin` with `MYSOUL_ALLOWED_ORIGINS`; the web origin
  must be listed there or POSTs return 403.
- Backups and the Neon URL are personal data/secrets: never commit them.
