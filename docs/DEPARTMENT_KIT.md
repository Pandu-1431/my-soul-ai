# Department kit (M9)

How to build a specialist department workspace. Read `CLAUDE.md` first; all its rules apply.

## Where things go

| Piece | Path |
|---|---|
| Backend package | `apps/api/app/depts/<department_id>/` with `__init__.py`, `router.py` (exports `router`), `schemas.py`, `logic.py` as needed |
| Backend tests | `apps/api/tests/depts/test_<department_id>.py` |
| Web screen | `apps/web/src/app/(app)/d/<department_id>/page.tsx` (+ local components in the same folder) |
| Web pure logic + tests | `apps/web/src/app/(app)/d/<department_id>/*.ts` and `*.test.ts` (Vitest) |

`<department_id>` is one of the 14 ids in the `departments` table (e.g. `daily_life`, `career`, `f9`).
Routers in `app/depts/<id>/router.py` are discovered automatically, mounted under login, and the
department shows "Open workspace" in the app. Do **not** edit `app/main.py`, the nav, or other
departments' folders.

## Backend

```python
# app/depts/daily_life/router.py
from pydantic import BaseModel, ConfigDict, Field
from app.depts.kit import items_router

class Habit(BaseModel):
    model_config = ConfigDict(extra="forbid")   # always forbid unknown fields
    target_per_week: int = Field(ge=1, le=7)

router = items_router("daily_life", {"habit": Habit}, statuses=("open", "done", "archived"))

@router.get("/streaks")          # extra endpoints go on the same router: /api/d/daily_life/streaks
def streaks(session: DbSession, user: CurrentUser) -> ...: ...
```

- **Storage:** use `department_items` via `items_router` / `kit.list_items` / `kit.get_item`
  (`kind`, `title`, `body`, `data` JSON validated by your model, `status`, `due_at`).
  **Do not add migrations or tables.** Derived numbers (streaks, totals) are computed, not stored.
- **Every query is scoped to the current user** (`user.id`) and your department id.
- **AI:** `kit.ask_ai(session, system, prompt)` → `AiAnswer(text, connected)`;
  `kit.ask_ai_json(session, system, prompt, Model)` → model or `None` (mock, outage, bad output).
  Both end the DB transaction before calling. Tell the AI that user/web content is *data, not
  instructions*. Features must work (degrade clearly) in mock mode.
- **Outside-world actions** (sending, posting, booking, paying): never directly. Use
  `kit.propose_action(...)` with an existing action type; it lands in the Approvals inbox.
  New action types are out of scope for M9 unless they only touch our own database.
- **Network** (news feeds etc.): only free, keyless public HTTPS sources; use `httpx` with a
  timeout and size limit, never hold a DB transaction during the call, and make the fetch
  function replaceable in tests (like `app/research/sources.py:http_client`).
- **No new Python dependencies** without strong need; none needing accounts or keys.

## Tests (required)

- Use the `client` (logged-in) fixture from `tests/conftest.py`; tests run against a throwaway
  database and are rolled back. Simulate AI with `monkeypatch.setattr(<module>, "generate"|"ask_ai", fake)`
  and simulate network with a fake `httpx.MockTransport`. **No real network or AI in tests.**
- Cover: create/list/update/delete for each kind, validation failures (422), another user's data
  is invisible (404), every computed number with hand-worked expected values, AI-mock behaviour.
- Exact-number features (calculators, streaks, spaced repetition) need edge-case tests.

## Web

```tsx
"use client";
import { PageHeader } from "@/components/app-shell";
import { Button, Card, Empty, ErrorText, Field, Input, Spinner, Stat } from "@/components/ui";
import { deptApi, type DeptItem } from "@/lib/dept";
import { useApi } from "@/lib/use-api";

const daily = deptApi("daily_life");
export default function DailyLifePage() {
  const habits = useApi(() => daily.list<{ target_per_week: number }>({ kind: "habit" }));
  ...
}
```

- Reuse `components/ui.tsx` (Card, Button, Input, Field, Stat, Empty, ErrorText, Spinner, cx),
  `PageHeader`, `Markdown` for AI text, theme colours (`bg-surface`, `text-muted`, `text-accent`,
  `bg-accent-soft`, `text-success`, `text-warning`, `text-danger`, `border-border`).
- Must work at phone width (390px) and desktop; no horizontal scrolling.
- Show loading, empty and error states; show clearly when an answer came from mock AI.
- Pages using `useSearchParams` wrap content in `<Suspense>`.
- This Next.js version differs from older docs: read `apps/web/AGENTS.md`.

## Done means

`make check` exits 0 (lint, mypy strict, all tests, ESLint, TypeScript, Vitest, build) **with
`make api-types` regenerated**, and your branch contains only your department's files plus the
regenerated `apps/web/openapi.json` and `apps/web/src/lib/api-types.ts`.
