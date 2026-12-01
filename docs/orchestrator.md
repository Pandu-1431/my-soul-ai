# Orchestrator (O1)

Turns one goal into a plan of department steps, runs them in order, and combines the results
(blueprint diagrams 02 and 03). Code: `apps/api/app/orchestrator/`, routes `/api/orchestrator/*`.

## Flow
1. `POST /runs` plans the goal. Nothing runs yet. Inputs: `goal`, optional `departments` (owner's
   choice wins), `research`, `priority`, `deadline`. Planner order: owner-picked -> AI plan
   (strictly validated JSON, max 6 steps, unknown department rejects the whole plan) -> keyword
   ranking (top 3, else central_brain).
2. The owner may `PATCH` a step (edit instruction, skip) or `cancel` while the run is `planned`.
3. `POST /runs/{id}/execute` claims the run (conditional UPDATE, so it runs once), runs pending
   steps in order, then synthesizes one answer. Earlier outputs and research sources reach the
   AI as untrusted data. A failed step is recorded and the run goes on; if no step succeeded the
   run is `failed`.

## Guarantees (tested)
- Runs are private to their owner (404 for others). Included in export and delete-everything.
- No DB transaction is held across an AI or research call.
- Steps never perform external actions. When connectors arrive (M8) a step may only
  `engine.propose` an action; the owner approves it in the Approvals inbox.
- Mock AI mode works end to end (outputs are labelled mock).

## Next
O2 Command Center UI with per-step decision gates, O3 department hand-offs and plan templates,
O4 scheduled runs.

## O3 additions
- `GET /templates`; `POST /runs` accepts `template` (not combined with `departments`).
- Runs report `receives_from` per step and `suggested` partner departments (diagram 03 links);
  `POST /runs/{id}/steps` adds one before the run starts (max 6 steps).
- `POST /runs/{id}/remember` proposes a `memory.create` approval for a completed run's outcome.
