PG_BIN   := /opt/homebrew/opt/postgresql@17/bin
API      := apps/api
WEB      := apps/web
PY       := $(API)/.venv/bin

.PHONY: preflight backup backup-verify daily-brief setup db dev migrate import-legacy set-password api-types eval-routing check check-fast check-api check-web

## One-time setup: Python venv, npm packages, local databases.
setup:
	cd $(API) && python3.12 -m venv .venv && .venv/bin/pip install -q -r requirements-dev.txt
	cd $(WEB) && npm install --no-fund --no-audit
	$(MAKE) db

## Create local dev/test databases (safe to re-run).
db:
	@for db in mysoul_dev mysoul_test; do \
		$(PG_BIN)/psql -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$$db'" | grep -q 1 \
			|| $(PG_BIN)/createdb $$db; \
		$(PG_BIN)/psql -d $$db -qc "CREATE EXTENSION IF NOT EXISTS vector"; \
	done

## Run API (port 8000) and web (port 3000) together; Ctrl+C stops both.
dev:
	@trap 'kill 0' INT TERM; \
	(cd $(API) && .venv/bin/uvicorn app.main:app --reload --port 8000) & \
	(cd $(WEB) && npm run dev) & \
	wait

migrate:
	cd $(API) && .venv/bin/alembic upgrade head

## Copy the prototype's SQLite data into mysoul_dev (one time, verified counts).
## Usage: make import-legacy SQLITE=/path/to/mysoul.db OWNER=you@example.com
import-legacy:
	@test -n "$(SQLITE)" -a -n "$(OWNER)" || (echo "Usage: make import-legacy SQLITE=... OWNER=..."; exit 2)
	cd $(API) && .venv/bin/python -m app.importers.legacy_sqlite --sqlite "$(abspath $(SQLITE))" --owner-email "$(OWNER)"

## Set or reset a login password (prompts, nothing echoed). Usage: make set-password EMAIL=you@example.com
set-password:
	@test -n "$(EMAIL)" || (echo "Usage: make set-password EMAIL=..."; exit 2)
	cd $(API) && .venv/bin/python -m app.auth.set_password "$(EMAIL)"

## Check production settings in the environment before deploying (never prints secrets).
preflight:
	cd $(API) && .venv/bin/python -m app.ops.preflight

## Back up the database to ~/MySoulBackups (0600, keeps 14); backup-verify restores the latest
## into a scratch local database and compares row counts.
backup:
	cd $(API) && .venv/bin/python -m app.ops.backup backup
backup-verify:
	cd $(API) && .venv/bin/python -m app.ops.backup verify

## Create and run today's daily brief (idempotent). Usage: make daily-brief EMAIL=you@example.com
daily-brief:
	@test -n "$(EMAIL)" || (echo "Usage: make daily-brief EMAIL=..."; exit 2)
	cd $(API) && .venv/bin/python -m app.orchestrator.scheduled "$(EMAIL)"

## Regenerate the web app's TypeScript types from the API's OpenAPI schema.
## OUT=<dir> writes them elsewhere (used by check-web to detect stale types).
OUT ?= $(WEB)
api-types:
	@mkdir -p $(OUT)/src/lib
	cd $(API) && .venv/bin/python -c "import json; from app.main import app; print(json.dumps(app.openapi(), indent=1, sort_keys=True))" > $(abspath $(OUT))/openapi.json
	cd $(WEB) && npx openapi-typescript $(abspath $(OUT))/openapi.json -o $(abspath $(OUT))/src/lib/api-types.ts --alphabetize --default-non-nullable false > /dev/null

## Score routing on apps/api/evals/routing_cases.json (accuracy per department + mistakes).
## ARGS=--with-ai also scores the AI fallback (needs real AI in apps/api/.env).
eval-routing:
	cd $(API) && .venv/bin/python -m app.brain.routing_eval $(ARGS)

## Full gate: everything must pass before a commit or PR.
check: check-api check-web
	cd $(WEB) && npm run -s build

## Fast gate used by the Claude Code Stop hook (no production build).
check-fast: check-api check-web

check-api:
	cd $(API) && .venv/bin/ruff check . && .venv/bin/ruff format --check . \
		&& .venv/bin/mypy && .venv/bin/pytest -q

check-web:
	@# The web app's API types must match the current API (run `make api-types` after API changes).
	@tmp=$$(mktemp -d); $(MAKE) -s api-types OUT=$$tmp \
		&& cmp -s $$tmp/openapi.json $(WEB)/openapi.json \
		&& cmp -s $$tmp/src/lib/api-types.ts $(WEB)/src/lib/api-types.ts; \
		status=$$?; rm -rf $$tmp; \
		if [ $$status -ne 0 ]; then echo "API types are out of date: run 'make api-types'"; exit 1; fi
	cd $(WEB) && npm run -s lint && npm run -s typecheck && npx vitest run --passWithNoTests
