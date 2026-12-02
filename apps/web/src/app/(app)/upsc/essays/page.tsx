"use client";

import { useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Markdown } from "@/components/markdown";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner } from "@/components/ui";
import { api, apiFetch, ApiError, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import {
  blankDimension,
  blankQuote,
  budgetLine,
  DIMENSION_KINDS,
  type DimensionKind,
  EMPTY_PLAN,
  fromPlanData,
  type PlanData,
  toPlanData,
} from "./essays-lib";

type Item = { id: number; title: string; data: PlanData };
type Review = Schemas["EssayReview"];
type Budget = Schemas["Budget"];

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function Area({ label, value, onChange, rows = 3 }: { label: string; value: string; onChange: (v: string) => void; rows?: number }) {
  return (
    <Field label={label}>
      <textarea className={cx(inputClass, "min-h-16")} rows={rows} value={value} onChange={(e) => onChange(e.target.value)} />
    </Field>
  );
}

export default function EssaysPage() {
  const plans = useApi(() => apiFetch<Item[]>("GET", "/api/d/upsc/items?kind=essay_plan&limit=100"));
  const weekly = useApi(() => unwrap(api.GET("/api/d/upsc/essays/weekly")));
  const [id, setId] = useState<number | null>(null);
  const [plan, setPlan] = useState<PlanData>(EMPTY_PLAN);
  const [review, setReview] = useState<Review | null>(null);
  const [budget, setBudget] = useState<Budget | null>(null);
  const [words, setWords] = useState(1100);
  const [minutes, setMinutes] = useState(90);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const set = <K extends keyof PlanData>(key: K, value: PlanData[K]) => setPlan((p) => ({ ...p, [key]: value }));

  function open(item: Item | null, seed?: Partial<PlanData>) {
    setId(item?.id ?? null);
    setPlan(item ? fromPlanData(item.data) : fromPlanData(seed ?? {}));
    setReview(null);
    setBudget(null);
    setError("");
  }

  async function save(): Promise<number | null> {
    if (!plan.topic.trim() && !plan.thesis.trim()) {
      setError("Write the topic or the thesis first");
      return null;
    }
    const data = toPlanData(plan);
    const title = (data.topic || data.thesis).slice(0, 80);
    const saved = id
      ? await apiFetch<Item>("PATCH", `/api/d/upsc/items/${id}`, { title, data })
      : await apiFetch<Item>("POST", "/api/d/upsc/items", { kind: "essay_plan", title, data });
    setId(saved.id);
    plans.reload();
    weekly.reload();
    return saved.id;
  }

  async function run(action: "save" | "review") {
    setBusy(true);
    setError("");
    try {
      const savedId = await save();
      if (savedId && action === "review") {
        setReview(await unwrap(api.POST("/api/d/upsc/essays/{item_id}/review", { params: { path: { item_id: savedId } } })));
        plans.reload();
      }
    } catch (e) {
      setError(message(e, action === "save" ? "Could not save" : "Could not review"));
    } finally {
      setBusy(false);
    }
  }

  async function showBudget() {
    if (!id) return;
    setError("");
    try {
      setBudget(await unwrap(api.GET("/api/d/upsc/essays/{item_id}/budget", { params: { path: { item_id: id }, query: { words, minutes } } })));
    } catch (e) {
      setError(message(e, "Could not work out the budget"));
    }
  }

  const setDimension = (i: number, patch: Partial<PlanData["dimensions"][number]>) =>
    set("dimensions", plan.dimensions.map((d, j) => (j === i ? { ...d, ...patch } : d)));
  const setQuote = (i: number, patch: Partial<PlanData["quotes"][number]>) =>
    set("quotes", plan.quotes.map((q, j) => (j === i ? { ...q, ...patch } : q)));

  return (
    <>
      <PageHeader title="Essay planner" subtitle="Plan the thesis, dimensions and ending before you write." />
      <div className="grid grid-cols-[minmax(0,1fr)] gap-4 px-4 pb-8 md:px-8 lg:grid-cols-[18rem_minmax(0,1fr)]">
        <div className="flex flex-col gap-4 self-start">
          <Card title="This week">
            {weekly.data && (
              <>
                <p className="text-sm">
                  {weekly.data.target_per_week > 0
                    ? `${weekly.data.planned_this_week} of ${weekly.data.target_per_week} planned`
                    : `${weekly.data.planned_this_week} planned`}
                  {weekly.data.due && <span className="ml-2 rounded bg-accent-soft px-1.5 py-0.5 text-xs text-accent">due</span>}
                </p>
                <p className="mt-1 text-xs text-muted">{weekly.data.note}</p>
                {weekly.data.suggested_topics.length > 0 && (
                  <div className="mt-3">
                    <div className="text-xs font-medium text-muted">Past essay topics you haven&apos;t planned</div>
                    <ul className="mt-1 flex flex-col gap-1">
                      {weekly.data.suggested_topics.map((t) => (
                        <li key={t.pyq_id}>
                          <button className="text-left text-sm text-accent" onClick={() => open(null, { topic: t.topic, pyq_id: t.pyq_id, source: t.year ? `Mains ${t.year}` : "" })}>
                            {t.topic}
                            {t.year ? ` (${t.year})` : ""}
                          </button>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </>
            )}
          </Card>
          <Card title="Your plans" action={<Button variant="ghost" onClick={() => open(null)}>New</Button>}>
            {plans.loading && !plans.data && <Spinner />}
            {plans.data?.length === 0 && <Empty>No plans yet.</Empty>}
            <ul className="flex flex-col divide-y divide-border">
              {plans.data?.map((p) => (
                <li key={p.id}>
                  <button className={cx("flex w-full items-center justify-between gap-2 py-2 text-left text-sm hover:text-accent", p.id === id && "text-accent")} onClick={() => open(p)}>
                    <span className="min-w-0 flex-1 truncate">{p.title}</span>
                    {p.data.score != null && <span className="shrink-0 text-xs text-muted">{Math.round(p.data.score * 100)}%</span>}
                  </button>
                </li>
              ))}
            </ul>
          </Card>
        </div>
        <div className="flex flex-col gap-3">
          <Card>
            <div className="flex flex-col gap-3">
              <Field label="Essay topic">
                <Input value={plan.topic} maxLength={500} onChange={(e) => set("topic", e.target.value)} />
              </Field>
              <Area label="Thesis: your position in one or two sentences" value={plan.thesis} onChange={(v) => set("thesis", v)} rows={2} />
              <Area label="Opening hook: an anecdote, image or fact" value={plan.anecdote_intro} onChange={(v) => set("anecdote_intro", v)} rows={2} />
            </div>
          </Card>
          <Card title="Dimensions">
            <div className="flex flex-col gap-3">
              {plan.dimensions.map((d, i) => (
                <div key={i} className="rounded-lg bg-background p-3">
                  <div className="grid gap-2 sm:grid-cols-[10rem_minmax(0,1fr)]">
                    <Field label="Kind">
                      <select className={inputClass} value={d.kind} onChange={(e) => setDimension(i, { kind: e.target.value as DimensionKind })}>
                        {DIMENSION_KINDS.map((k) => (
                          <option key={k}>{k}</option>
                        ))}
                      </select>
                    </Field>
                    <Field label="Point">
                      <textarea className={cx(inputClass, "min-h-12")} value={d.point} onChange={(e) => setDimension(i, { point: e.target.value })} />
                    </Field>
                  </div>
                  <Field label="Example or evidence">
                    <Input value={d.example} maxLength={400} onChange={(e) => setDimension(i, { example: e.target.value })} />
                  </Field>
                  <Button variant="danger" className="mt-1" onClick={() => set("dimensions", plan.dimensions.filter((_, j) => j !== i))}>
                    Remove
                  </Button>
                </div>
              ))}
              {plan.dimensions.length < 12 && (
                <Button variant="ghost" onClick={() => set("dimensions", [...plan.dimensions, blankDimension()])}>
                  Add a dimension
                </Button>
              )}
            </div>
          </Card>
          <Card>
            <Area label="Counter-view: what a critic would say, and your answer" value={plan.counterview} onChange={(v) => set("counterview", v)} rows={3} />
          </Card>
          <Card title="Quotes">
            <p className="mb-2 text-xs text-muted">Add only quotes you have checked yourself. The planner never suggests a quote, and one counts only when verified with an author and a source.</p>
            <div className="flex flex-col gap-3">
              {plan.quotes.map((q, i) => (
                <div key={i} className="rounded-lg bg-background p-3">
                  <Field label="Quote">
                    <textarea className={cx(inputClass, "min-h-12")} value={q.text} maxLength={400} onChange={(e) => setQuote(i, { text: e.target.value })} />
                  </Field>
                  <div className="mt-2 grid gap-2 sm:grid-cols-2">
                    <Field label="Author">
                      <Input value={q.author} maxLength={120} onChange={(e) => setQuote(i, { author: e.target.value })} />
                    </Field>
                    <Field label="Where you checked it">
                      <Input value={q.source} maxLength={300} onChange={(e) => setQuote(i, { source: e.target.value })} />
                    </Field>
                  </div>
                  <label className="mt-2 flex items-center gap-2 text-sm">
                    <input type="checkbox" checked={q.verified} onChange={(e) => setQuote(i, { verified: e.target.checked })} />I have verified this quote
                  </label>
                  <Button variant="danger" className="mt-1" onClick={() => set("quotes", plan.quotes.filter((_, j) => j !== i))}>
                    Remove
                  </Button>
                </div>
              ))}
              {plan.quotes.length < 8 && (
                <Button variant="ghost" onClick={() => set("quotes", [...plan.quotes, blankQuote()])}>
                  Add a quote
                </Button>
              )}
            </div>
          </Card>
          <Card>
            <Area label="Conclusion with a way forward" value={plan.conclusion} onChange={(v) => set("conclusion", v)} rows={3} />
          </Card>
          <ErrorText>{error}</ErrorText>
          <div className="flex flex-wrap gap-2">
            <Button onClick={() => void run("review")} disabled={busy}>
              {busy ? "Working…" : "Save and review"}
            </Button>
            <Button variant="ghost" onClick={() => void run("save")} disabled={busy}>
              Save only
            </Button>
          </div>
          {review && (
            <Card title={`Review: ${Math.round(review.score * 100)}% of the structure checks`}>
              <ul className="flex flex-col gap-1 text-sm">
                {review.checks.map((c) => (
                  <li key={c.name} className="flex gap-2">
                    <span aria-hidden className={c.passed ? "text-success" : "text-danger"}>
                      {c.passed ? "✓" : "✗"}
                    </span>
                    <span>
                      {c.name}
                      {!c.passed && <span className="text-muted"> — {c.tip}</span>}
                    </span>
                  </li>
                ))}
              </ul>
              {review.unused_dimensions.length > 0 && (
                <div className="mt-3">
                  <div className="text-xs font-medium text-muted">Angles you haven&apos;t used (tap to add)</div>
                  <div className="mt-1 flex flex-wrap gap-1.5">
                    {review.unused_dimensions.map((u) => (
                      <button key={u.kind} title={u.prompt} onClick={() => set("dimensions", [...plan.dimensions, blankDimension(u.kind as DimensionKind)])} className="rounded-full border border-border px-2.5 py-1 text-xs text-muted hover:bg-background">
                        + {u.kind}
                      </button>
                    ))}
                  </div>
                </div>
              )}
              {review.ai_feedback && (
                <div className="mt-3 rounded-lg bg-background p-3">
                  <div className="mb-1 text-xs text-muted">Examiner view (AI; it does not supply quotes. Verify facts yourself)</div>
                  <Markdown>{review.ai_feedback}</Markdown>
                </div>
              )}
            </Card>
          )}
          {id && (
            <Card title="Word and time budget">
              <div className="grid grid-cols-2 gap-3">
                <Field label="Word limit">
                  <input type="number" min={800} max={1500} className={inputClass} value={words} onChange={(e) => setWords(Number(e.target.value))} />
                </Field>
                <Field label="Minutes for this essay">
                  <input type="number" min={60} max={120} className={inputClass} value={minutes} onChange={(e) => setMinutes(Number(e.target.value))} />
                </Field>
              </div>
              <Button variant="ghost" className="mt-3" onClick={() => void showBudget()}>
                Work it out
              </Button>
              {budget && (
                <p className="mt-3 text-sm">
                  {budget.planning_minutes} min planning, {budget.writing_minutes} min writing (about {budget.words_per_minute} words a minute), {budget.review_minutes} min review.
                  <span className="mt-1 block text-muted">{budgetLine(budget.sections)}</span>
                </p>
              )}
            </Card>
          )}
        </div>
      </div>
    </>
  );
}
