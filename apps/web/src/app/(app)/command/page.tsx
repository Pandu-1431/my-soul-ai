"use client";

import Link from "next/link";
import { useRef, useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Markdown } from "@/components/markdown";
import { Button, Card, cx, Empty, ErrorText, Field, inputClass, Spinner } from "@/components/ui";
import { api, type Schemas, unwrap } from "@/lib/api";
import { isFinal, PRIORITIES, type Priority, runProgress } from "@/lib/command";
import { shortTime } from "@/lib/format";
import { useApi } from "@/lib/use-api";

type Run = Schemas["RunOut"];
type Step = Schemas["StepOut"];

const STEP_STYLE: Record<string, string> = {
  pending: "bg-border text-muted",
  running: "bg-accent-soft text-accent",
  done: "bg-success/15 text-success",
  failed: "bg-danger/15 text-danger",
  skipped: "bg-border text-muted",
};

const POLL_MS = 1500;

function StepCard({
  run,
  step,
  editable,
  names,
  onChange,
}: {
  run: Run;
  step: Step;
  editable: boolean;
  names: Record<string, string>;
  onChange: () => void;
}) {
  const [text, setText] = useState(step.instruction);
  const [error, setError] = useState("");
  const skipped = step.status === "skipped";
  const canEdit = editable && (step.status === "pending" || skipped);

  async function patch(body: { instruction?: string; skip?: boolean }) {
    setError("");
    try {
      await unwrap(
        api.PATCH("/api/orchestrator/runs/{run_id}/steps/{step_id}", {
          params: { path: { run_id: run.id, step_id: step.id } },
          body,
        }),
      );
      onChange();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not change the step");
    }
  }

  return (
    <li className={cx("rounded-xl border border-border bg-surface p-4", skipped && "opacity-60")}>
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs text-muted">{step.position}.</span>
        <span className="text-sm font-medium">{step.title}</span>
        <span className="rounded bg-background px-1.5 py-0.5 text-[11px] text-muted">{step.department_id}</span>
        {step.needs_research && <span className="rounded bg-background px-1.5 py-0.5 text-[11px] text-muted">research</span>}
        <span className={cx("ml-auto rounded px-1.5 py-0.5 text-[11px]", STEP_STYLE[step.status])}>{step.status}</span>
      </div>
      {(step.receives_from?.length ?? 0) > 0 && (
        <p className="mt-1 text-xs text-muted">
          Receives from{" "}
          {step.receives_from?.map((l) => `${names[l.department_id] ?? l.department_id} (${l.label})`).join(", ")}
        </p>
      )}
      {canEdit && !skipped ? (
        <>
          <textarea
            className={cx(inputClass, "mt-3 min-h-20")}
            value={text}
            maxLength={2000}
            aria-label={`Instruction for step ${step.position}`}
            onChange={(e) => setText(e.target.value)}
          />
          <div className="mt-2 flex gap-2">
            <Button variant="ghost" disabled={!text.trim() || text === step.instruction} onClick={() => void patch({ instruction: text.trim() })}>
              Save edit
            </Button>
            <Button variant="danger" onClick={() => void patch({ skip: true })}>
              Skip this step
            </Button>
          </div>
        </>
      ) : (
        <p className="mt-2 text-sm text-muted">{step.instruction}</p>
      )}
      {canEdit && skipped && (
        <Button variant="ghost" className="mt-2" onClick={() => void patch({ skip: false })}>
          Include again
        </Button>
      )}
      <ErrorText>{error}</ErrorText>
      {step.output && (
        <div className="mt-3 border-t border-border pt-3">
          <Markdown>{step.output}</Markdown>
          {step.sources > 0 && <p className="mt-1 text-xs text-muted">{step.sources} research sources used</p>}
        </div>
      )}
    </li>
  );
}

function RunView({ run, names, onChange }: { run: Run; names: Record<string, string>; onChange: (run?: Run) => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [proposed, setProposed] = useState(false);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);
  const { finished, total } = runProgress(run.steps);
  const planned = run.status === "planned";
  const paused = run.status === "paused";

  async function execute() {
    setBusy(true);
    setError("");
    // The run executes inside one request; poll the run meanwhile so steps show live.
    timer.current = setInterval(() => {
      void unwrap(api.GET("/api/orchestrator/runs/{run_id}", { params: { path: { run_id: run.id } } }))
        .then((latest) => onChange(latest))
        .catch(() => undefined);
    }, POLL_MS);
    try {
      onChange(await unwrap(api.POST("/api/orchestrator/runs/{run_id}/execute", { params: { path: { run_id: run.id } } })));
    } catch (e) {
      setError(e instanceof Error ? e.message : "The run could not be started");
    } finally {
      if (timer.current) clearInterval(timer.current);
      setBusy(false);
    }
  }

  async function decide(stop: boolean) {
    setBusy(true);
    setError("");
    try {
      onChange(
        await unwrap(api.POST("/api/orchestrator/runs/{run_id}/continue", { params: { path: { run_id: run.id } }, body: { stop } })),
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not continue");
    } finally {
      setBusy(false);
    }
  }

  async function cancel() {
    setError("");
    try {
      onChange(await unwrap(api.POST("/api/orchestrator/runs/{run_id}/cancel", { params: { path: { run_id: run.id } } })));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not cancel");
    }
  }

  async function addStep(department_id: string) {
    setError("");
    try {
      await unwrap(
        api.POST("/api/orchestrator/runs/{run_id}/steps", { params: { path: { run_id: run.id } }, body: { department_id } }),
      );
      reload();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not add that step");
    }
  }

  async function remember() {
    setError("");
    try {
      await unwrap(api.POST("/api/orchestrator/runs/{run_id}/remember", { params: { path: { run_id: run.id } } }));
      setProposed(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not propose that");
    }
  }

  const reload = () =>
    void unwrap(api.GET("/api/orchestrator/runs/{run_id}", { params: { path: { run_id: run.id } } })).then(onChange);

  return (
    <div className="flex flex-col gap-4">
      <Card
        title={run.goal}
        action={<span className="shrink-0 text-xs text-muted">{run.status} · planned by {run.plan_method}</span>}
      >
        <p className="text-xs text-muted">
          {finished}/{total} steps finished
          {typeof run.options.priority === "string" && ` · ${run.options.priority} priority`}
          {typeof run.options.deadline === "string" && ` · due ${run.options.deadline}`}
          {!run.ai_connected && isFinal(run.status) && " · mock AI (no real AI connected)"}
        </p>
        {planned && (
          <div className="mt-3 flex flex-wrap gap-2">
            <Button onClick={() => void execute()} disabled={busy}>
              Run this plan
            </Button>
            <Button variant="ghost" onClick={() => void cancel()} disabled={busy}>
              Cancel
            </Button>
            <span className="self-center text-xs text-muted">Edit or skip steps first if you like. Nothing runs until you press Run.</span>
          </div>
        )}
        {paused && !busy && (
          <div className="mt-3 flex flex-wrap gap-2">
            <Button onClick={() => void decide(false)}>Continue with the next step</Button>
            <Button variant="ghost" onClick={() => void decide(true)}>
              Stop here and answer
            </Button>
            <span className="self-center text-xs text-muted">Paused for your decision. Edit or skip the remaining steps first if you like.</span>
          </div>
        )}
        {busy && <div className="mt-3"><Spinner label="Departments are working" /></div>}
        <ErrorText>{error}</ErrorText>
      </Card>
      <ol className="flex flex-col gap-3">
        {run.steps.map((s) => (
          <StepCard key={`${s.id}-${s.status}`} run={run} step={s} editable={(planned || paused) && !busy} names={names} onChange={reload} />
        ))}
      </ol>
      {planned && !busy && (run.suggested?.length ?? 0) > 0 && (
        <Card title="Departments that work well with this plan">
          <div className="flex flex-wrap gap-2">
            {run.suggested?.map((l) => (
              <button
                key={l.department_id}
                onClick={() => void addStep(l.department_id)}
                className="rounded-full border border-border px-2.5 py-1 text-xs text-muted hover:bg-background"
                title={`Linked to ${names[l.because ?? ""] ?? l.because}`}
              >
                + {names[l.department_id] ?? l.department_id} · {l.label}
              </button>
            ))}
          </div>
        </Card>
      )}
      {run.result && (
        <Card title="Final answer">
          <Markdown>{run.result}</Markdown>
          {run.status === "completed" && (
            <div className="mt-3 border-t border-border pt-3 text-sm">
              {proposed ? (
                <span className="text-muted">
                  Sent for your approval. Nothing is saved until you approve it in{" "}
                  <Link href="/approvals" className="text-accent">
                    Approvals
                  </Link>
                  .
                </span>
              ) : (
                <Button variant="ghost" onClick={() => void remember()}>
                  Propose saving this outcome to memory
                </Button>
              )}
            </div>
          )}
        </Card>
      )}
    </div>
  );
}

export default function CommandPage() {
  const departments = useApi(() => unwrap(api.GET("/api/departments")));
  const runs = useApi(() => unwrap(api.GET("/api/orchestrator/runs")));
  const templates = useApi(() => unwrap(api.GET("/api/orchestrator/templates")));
  const [template, setTemplate] = useState<string | null>(null);
  const [run, setRun] = useState<Run | null>(null);
  const [goal, setGoal] = useState("");
  const [chosen, setChosen] = useState<string[]>([]);
  const [research, setResearch] = useState(false);
  const [pause, setPause] = useState(false);
  const [priority, setPriority] = useState<Priority>("normal");
  const [deadline, setDeadline] = useState("");
  const [planning, setPlanning] = useState(false);
  const [error, setError] = useState("");

  async function plan(event: React.FormEvent) {
    event.preventDefault();
    setPlanning(true);
    setError("");
    try {
      setRun(
        await unwrap(
          api.POST("/api/orchestrator/runs", {
            body: { goal, departments: template ? [] : chosen, template, research, priority, deadline: deadline || null, pause_between_steps: pause },
          }),
        ),
      );
      runs.reload();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not plan that");
    } finally {
      setPlanning(false);
    }
  }

  async function openBrief() {
    setError("");
    try {
      setRun(await unwrap(api.POST("/api/orchestrator/brief")));
      runs.reload();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not prepare the brief");
    }
  }

  async function open(id: number) {
    setError("");
    try {
      setRun(await unwrap(api.GET("/api/orchestrator/runs/{run_id}", { params: { path: { run_id: id } } })));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not open that run");
    }
  }

  const names = Object.fromEntries((departments.data ?? []).map((d) => [d.id, d.name]));
  const toggle = (id: string) => setChosen((c) => (c.includes(id) ? c.filter((x) => x !== id) : [...c, id]));

  return (
    <>
      <PageHeader title="Command Center" subtitle="Give one goal. The brain plans it across departments, you review, then it runs." />
      <div className="grid grid-cols-[minmax(0,1fr)] gap-4 px-4 pb-8 md:px-8 lg:grid-cols-[22rem_minmax(0,1fr)]">
        <div className="flex flex-col gap-4 self-start">
          <Card title="Today" action={<Button variant="ghost" onClick={() => void openBrief()}>Daily brief</Button>}>
            <p className="text-sm text-muted">Priorities and a time-blocked day built from your due revisions and pending approvals.</p>
          </Card>
          <Card title="New goal">
            <form onSubmit={(e) => void plan(e)} className="flex flex-col gap-3">
              <Field label="What do you want done?">
                <textarea
                  className={cx(inputClass, "min-h-28")}
                  value={goal}
                  maxLength={2000}
                  required
                  placeholder="e.g. Prepare my week: UPSC revision plan, one F9 client follow-up, and a volunteer event poster"
                  onChange={(e) => setGoal(e.target.value)}
                />
              </Field>
              {templates.data && templates.data.length > 0 && (
                <fieldset>
                  <legend className="mb-1 text-sm text-muted">Ready-made plan (optional)</legend>
                  <div className="flex flex-wrap gap-1.5">
                    {templates.data.map((t) => (
                      <button
                        type="button"
                        key={t.id}
                        aria-pressed={template === t.id}
                        title={t.description}
                        onClick={() => setTemplate(template === t.id ? null : t.id)}
                        className={cx(
                          "rounded-full border px-2.5 py-1 text-xs",
                          template === t.id ? "border-accent bg-accent-soft text-accent" : "border-border text-muted hover:bg-background",
                        )}
                      >
                        {t.name}
                      </button>
                    ))}
                  </div>
                  {template && <p className="mt-1 text-xs text-muted">{templates.data.find((t) => t.id === template)?.description}</p>}
                </fieldset>
              )}
              <fieldset disabled={template !== null} className={cx(template !== null && "opacity-50")}>
                <legend className="mb-1 text-sm text-muted">Departments (leave empty to let the brain choose)</legend>
                <div className="flex flex-wrap gap-1.5">
                  {departments.data?.map((d) => (
                    <button
                      type="button"
                      key={d.id}
                      aria-pressed={chosen.includes(d.id)}
                      onClick={() => toggle(d.id)}
                      className={cx(
                        "rounded-full border px-2.5 py-1 text-xs",
                        chosen.includes(d.id) ? "border-accent bg-accent-soft text-accent" : "border-border text-muted hover:bg-background",
                      )}
                    >
                      {d.name}
                    </button>
                  ))}
                </div>
              </fieldset>
              <div className="grid grid-cols-2 gap-3">
                <Field label="Priority">
                  <select className={inputClass} value={priority} onChange={(e) => setPriority(e.target.value as Priority)}>
                    {PRIORITIES.map((p) => (
                      <option key={p}>{p}</option>
                    ))}
                  </select>
                </Field>
                <Field label="Deadline">
                  <input type="date" className={inputClass} value={deadline} onChange={(e) => setDeadline(e.target.value)} />
                </Field>
              </div>
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={research} onChange={(e) => setResearch(e.target.checked)} />
                Research each step from public sources
              </label>
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={pause} onChange={(e) => setPause(e.target.checked)} />
                Pause after each step so I can decide
              </label>
              <ErrorText>{error}</ErrorText>
              <Button type="submit" disabled={planning || !goal.trim()}>
                {planning ? "Planning…" : "Plan it"}
              </Button>
            </form>
          </Card>
          <Card title="Recent runs">
            {runs.data?.length === 0 && <Empty>No runs yet.</Empty>}
            <ul className="flex flex-col divide-y divide-border">
              {runs.data?.map((r) => (
                <li key={r.id}>
                  <button className="flex w-full items-start gap-2 py-2 text-left text-sm hover:text-accent" onClick={() => void open(r.id)}>
                    <span className="min-w-0 flex-1 truncate">{r.goal}</span>
                    <span className="shrink-0 text-xs text-muted">
                      {r.status} · {shortTime(r.created_at)}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </Card>
        </div>
        <div>
          {run ? (
            <RunView
              run={run}
              names={names}
              onChange={(next) => {
                if (next) setRun(next);
                runs.reload();
              }}
            />
          ) : (
            <Card>
              <Empty>Your plan appears here. Nothing runs until you press Run.</Empty>
            </Card>
          )}
        </div>
      </div>
    </>
  );
}
