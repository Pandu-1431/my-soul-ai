"use client";

import { type FormEvent, useState } from "react";

import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { deptApi, type DeptItem } from "@/lib/dept";
import { useApi } from "@/lib/use-api";

import { DISCLAIMER } from "./finance";
import { brierLabel, checkDecision, formatDay, GRID_CELLS, show } from "./invest";

const finance = deptApi("finance");

type Decision = {
  asset_ref: string;
  decision: string;
  thesis: string;
  pre_mortem: string;
  confidence_pct: number;
  prediction: string;
  emotion: string;
  outcome_true?: boolean | null;
  lesson?: string;
};

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

const EMPTY = {
  title: "",
  asset_ref: "",
  decision: "buy",
  amount: "",
  thesis: "",
  base_rate: "",
  pre_mortem: "",
  confidence_pct: "70",
  prediction: "",
  emotion: "calm",
  review_on: "",
};

function DevilsAdvocate({ thesis }: { thesis: string }) {
  const [answer, setAnswer] = useState<Schemas["DevilOut"] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function ask() {
    setBusy(true);
    setError("");
    try {
      setAnswer(await unwrap(api.POST("/api/d/finance/decisions/devils-advocate", { body: { thesis } })));
    } catch (err) {
      setError(message(err, "Could not get counter-arguments"));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="flex flex-col gap-2">
      <Button type="button" variant="ghost" onClick={() => void ask()} disabled={busy || !thesis.trim()}>
        {busy ? "Thinking…" : "Devil's advocate (AI)"}
      </Button>
      <ErrorText>{error}</ErrorText>
      {answer && (
        <div className={cx("rounded-lg p-3 text-sm", answer.connected ? "bg-background" : "bg-accent-soft")}>
          {!answer.connected && <div className="mb-1 text-xs font-semibold text-warning">Mock AI: a fixed checklist</div>}
          <div className="font-medium">Counter-arguments</div>
          <ul className="list-disc pl-5">
            {answer.counter_arguments.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ul>
          <div className="mt-2 font-medium">Base-rate questions</div>
          <ul className="list-disc pl-5">
            {answer.base_rate_questions.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function NewDecision({ onSaved }: { onSaved: () => void }) {
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (changes: Partial<typeof EMPTY>) => setForm({ ...form, ...changes });

  async function submit(event: FormEvent) {
    event.preventDefault();
    const problem = checkDecision(form);
    if (problem) {
      setError(problem);
      return;
    }
    setBusy(true);
    setError("");
    try {
      const data: Record<string, unknown> = {
        asset_ref: form.asset_ref.trim(),
        decision: form.decision,
        thesis: form.thesis,
        base_rate: form.base_rate,
        pre_mortem: form.pre_mortem,
        confidence_pct: Number(form.confidence_pct),
        prediction: form.prediction,
        emotion: form.emotion,
      };
      if (form.amount.trim()) data.amount = form.amount.trim();
      await finance.create({
        kind: "decision",
        title: form.title.trim() || `${form.decision} ${form.asset_ref.trim()}`,
        data,
        due_at: `${form.review_on}T09:00:00+05:30`,
      });
      setForm(EMPTY);
      onSaved();
    } catch (err) {
      setError(message(err, "Could not save"));
    } finally {
      setBusy(false);
    }
  }

  const area = (key: keyof typeof EMPTY, label: string, rows = 2) => (
    <Field label={label}>
      <textarea rows={rows} maxLength={5000} className={inputClass} value={form[key]} onChange={(e) => set({ [key]: e.target.value })} />
    </Field>
  );

  return (
    <form onSubmit={submit} className="flex flex-col gap-3">
      <div className="grid grid-cols-2 gap-3">
        <Field label="About (asset or venture)">
          <Input maxLength={200} value={form.asset_ref} onChange={(e) => set({ asset_ref: e.target.value })} placeholder="NSE:INFY" />
        </Field>
        <Field label="Decision">
          <select className={inputClass} value={form.decision} onChange={(e) => set({ decision: e.target.value })}>
            {["buy", "sell", "hold", "skip", "fund_venture", "stop_venture"].map((d) => (
              <option key={d} value={d}>
                {d.replace("_", " ")}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Amount (₹, optional)">
          <Input inputMode="decimal" value={form.amount} onChange={(e) => set({ amount: e.target.value })} />
        </Field>
        <Field label="Feeling right now">
          <select className={inputClass} value={form.emotion} onChange={(e) => set({ emotion: e.target.value })}>
            {["calm", "fomo", "fear", "greed", "bored"].map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
        </Field>
      </div>
      {area("thesis", "Thesis: why")}
      <DevilsAdvocate thesis={form.thesis} />
      {area("base_rate", "Base rate: how often do similar bets work? (optional)")}
      {area("pre_mortem", "Pre-mortem: it is a year later and this failed. Why?")}
      {area("prediction", "Falsifiable prediction (e.g. revenue CAGR ≥ 15% over FY26–28)", 1)}
      <div className="grid grid-cols-2 gap-3">
        <Field label="Confidence (50–99%)">
          <Input inputMode="numeric" value={form.confidence_pct} onChange={(e) => set({ confidence_pct: e.target.value })} />
        </Field>
        <Field label="Review on">
          <Input type="date" value={form.review_on} onChange={(e) => set({ review_on: e.target.value })} />
        </Field>
      </div>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" disabled={busy}>
        {busy ? "Saving…" : "Save decision"}
      </Button>
    </form>
  );
}

function Review({ item, onDone }: { item: DeptItem<Decision>; onDone: () => void }) {
  const [outcome, setOutcome] = useState<"" | "true" | "false">("");
  const [process, setProcess] = useState("3");
  const [result, setResult] = useState("3");
  const [lesson, setLesson] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!outcome) {
      setError("Did the prediction come true?");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await unwrap(
        api.POST("/api/d/finance/decisions/{item_id}/review", {
          params: { path: { item_id: item.id } },
          body: {
            outcome_true: outcome === "true",
            process_score: Number(process),
            outcome_score: Number(result),
            lesson,
          },
        }),
      );
      onDone();
    } catch (err) {
      setError(message(err, "Could not save the review"));
    } finally {
      setBusy(false);
    }
  }

  const scores = ["1", "2", "3", "4", "5"];
  return (
    <form onSubmit={submit} className="mt-2 flex flex-col gap-2 rounded-lg bg-background p-3">
      <p className="text-xs text-muted">Prediction: {item.data.prediction}</p>
      <div className="grid grid-cols-3 gap-2">
        <Field label="Came true?">
          <select className={inputClass} value={outcome} onChange={(e) => setOutcome(e.target.value as "" | "true" | "false")}>
            <option value="">—</option>
            <option value="true">Yes</option>
            <option value="false">No</option>
          </select>
        </Field>
        <Field label="Process 1–5">
          <select className={inputClass} value={process} onChange={(e) => setProcess(e.target.value)}>
            {scores.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </Field>
        <Field label="Outcome 1–5">
          <select className={inputClass} value={result} onChange={(e) => setResult(e.target.value)}>
            {scores.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </Field>
      </div>
      <Field label="Lesson">
        <textarea rows={2} maxLength={5000} className={inputClass} value={lesson} onChange={(e) => setLesson(e.target.value)} />
      </Field>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" disabled={busy}>
        {busy ? "Saving…" : "Save review"}
      </Button>
    </form>
  );
}

function Calibration({ version }: { version: number }) {
  const cal = useApi(() => unwrap(api.GET("/api/d/finance/decisions/calibration")), String(version));
  const c = cal.data;
  return (
    <div>
      <ErrorText>{cal.error}</ErrorText>
      {c && (
        <>
          <div className="grid grid-cols-2 gap-2">
            <Stat label="Brier score" value={show(c.brier)} hint={brierLabel(c.brier)} />
            <Stat label="Reviewed" value={c.n} />
          </div>
          <table className="mt-2 w-full text-sm">
            <thead className="text-left text-xs text-muted">
              <tr>
                <th>Confidence</th>
                <th>n</th>
                <th>Came true</th>
              </tr>
            </thead>
            <tbody>
              {c.buckets.map((b) => (
                <tr key={b.band}>
                  <td>{b.band}%</td>
                  <td>{b.n}</td>
                  <td>{show(b.hit_rate_percent, "%")}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mt-2 grid grid-cols-2 gap-2 text-xs">
            {GRID_CELLS.map((cell) => (
              <div key={cell.key} className="rounded-lg border border-border p-2">
                <div className="font-semibold">
                  {cell.label}: {c.grid[cell.key] ?? 0}
                </div>
                <div className="text-muted">{cell.hint}</div>
              </div>
            ))}
          </div>
          <p className="mt-2 text-xs text-muted">{c.formula}. Good = score ≥ 4.</p>
        </>
      )}
    </div>
  );
}

export function Decisions() {
  const [version, setVersion] = useState(0);
  const reload = () => setVersion((v) => v + 1);
  const due = useApi(() => unwrap(api.GET("/api/d/finance/decisions/due")), String(version));
  const all = useApi(() => finance.list<Decision>({ kind: "decision" }), String(version));
  const [reviewing, setReviewing] = useState<number | null>(null);
  const [note, setNote] = useState("");
  const [error, setError] = useState("");

  async function toMemory(id: number) {
    setError("");
    setNote("");
    try {
      await unwrap(api.POST("/api/d/finance/decisions/{item_id}/lesson-to-memory", { params: { path: { item_id: id } } }));
      setNote("Proposed: approve it in the Approvals inbox to save the lesson to memory.");
    } catch (err) {
      setError(message(err, "Could not propose"));
    }
  }

  const dueItems = (due.data ?? []) as unknown as DeptItem<Decision>[];
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <div className="flex flex-col gap-4">
        <Card title={`Decisions due for review (${dueItems.length})`}>
          <ErrorText>{due.error}</ErrorText>
          {due.loading && !due.data && <Spinner />}
          {due.data && dueItems.length === 0 && <Empty>Nothing to review today.</Empty>}
          <ul className="flex flex-col divide-y divide-border">
            {dueItems.map((d) => (
              <li key={d.id} className="py-2 text-sm">
                <div className="flex items-start justify-between gap-2">
                  <span className="min-w-0 break-words">
                    <span className="font-medium">{d.title}</span> · {d.data.confidence_pct}% · due {formatDay(d.due_at)}
                  </span>
                  <Button variant="ghost" onClick={() => setReviewing(reviewing === d.id ? null : d.id)}>
                    Review
                  </Button>
                </div>
                {reviewing === d.id && (
                  <Review
                    item={d}
                    onDone={() => {
                      setReviewing(null);
                      reload();
                    }}
                  />
                )}
              </li>
            ))}
          </ul>
        </Card>
        <Card title="New decision">
          <NewDecision onSaved={reload} />
          <p className="mt-3 text-xs text-warning">{DISCLAIMER} The journal judges your process; it never suggests what to buy.</p>
        </Card>
      </div>
      <div className="flex flex-col gap-4">
        <Card title="Calibration">
          <Calibration version={version} />
        </Card>
        <Card title="Journal">
          <ErrorText>{all.error || error}</ErrorText>
          {note && <p className="mb-2 text-xs text-success">{note}</p>}
          {all.data?.length === 0 && <Empty>No decisions yet.</Empty>}
          <ul className="flex flex-col divide-y divide-border">
            {all.data?.map((d) => (
              <li key={d.id} className="py-2 text-sm">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <span className="font-medium break-words">{d.title}</span>
                  <span className="text-xs text-muted">
                    {d.status === "done" ? (d.data.outcome_true ? "came true" : "did not come true") : `review ${formatDay(d.due_at)}`}
                  </span>
                </div>
                <p className="text-xs break-words text-muted">
                  {d.data.confidence_pct}% · {d.data.emotion} · {d.data.prediction}
                </p>
                {d.data.lesson && (
                  <div className="mt-1 flex items-start justify-between gap-2">
                    <p className="text-xs break-words">Lesson: {d.data.lesson}</p>
                    <Button variant="ghost" onClick={() => void toMemory(d.id)}>
                      Save to memory
                    </Button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
}
