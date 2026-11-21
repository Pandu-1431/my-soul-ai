"use client";

import { type FormEvent, useState } from "react";

import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { direction, lines, quarterOf, statusLabel, statusTone } from "./okrs";

const ITEMS = "/api/d/progress/items";
const AREAS = ["upsc", "f9", "ngo", "health", "language", "money", "creative"] as const;

function errorText(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function indiaToday(): string {
  return new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
}

function pct(value: number | null | undefined): string {
  return value === null || value === undefined ? "—" : `${Math.round(value * 100)}%`;
}

function KrRow({ kr, onChanged }: { kr: Schemas["KrSummary"]; onChanged: () => void }) {
  const [value, setValue] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function update(event: FormEvent) {
    event.preventDefault();
    const current = Number(value);
    if (value.trim() === "" || !Number.isFinite(current)) return setError("Enter a number");
    setBusy(true);
    setError("");
    try {
      await unwrap(api.POST("/api/d/progress/krs/{kr_id}/update", { params: { path: { kr_id: kr.id } }, body: { current } }));
      setValue("");
      onChanged();
    } catch (err) {
      setError(errorText(err, "Could not update"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="py-2">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <span className="min-w-0 flex-1 break-words">{kr.title}</span>
        <span className={cx("rounded-full px-2 py-0.5 text-[11px]", statusTone(kr.status))}>{statusLabel(kr.status)}</span>
        <span className="text-xs text-muted" title="Confidence 1–10">
          conf {kr.confidence}/10
        </span>
      </div>
      <div className="mt-1 h-2 overflow-hidden rounded-full bg-border" role="progressbar" aria-label={kr.title} aria-valuenow={Math.round(kr.score * 100)}>
        <div className="h-full rounded-full bg-accent" style={{ width: `${kr.score * 100}%` }} />
      </div>
      <form onSubmit={update} className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted">
        <span className="tabular-nums">
          {kr.baseline} → {kr.current} → {kr.target} {kr.metric} ({kr.direction}) · {pct(kr.score)} · weight {kr.weight}
        </span>
        <Input aria-label={`New value for ${kr.title}`} className="w-24 py-1" inputMode="decimal" value={value} onChange={(e) => setValue(e.target.value)} />
        <Button type="submit" variant="ghost" className="py-1" disabled={busy}>
          Update
        </Button>
      </form>
      <ErrorText>{error}</ErrorText>
    </li>
  );
}

function KrForm({ objectives, onAdded }: { objectives: Schemas["ObjectiveSummary"][]; onAdded: () => void }) {
  const [objective, setObjective] = useState("");
  const [title, setTitle] = useState("");
  const [metric, setMetric] = useState("");
  const [baseline, setBaseline] = useState("0");
  const [target, setTarget] = useState("");
  const [weight, setWeight] = useState("1");
  const [error, setError] = useState("");

  async function add(event: FormEvent) {
    event.preventDefault();
    const b = Number(baseline);
    const t = Number(target);
    if (!objective) return setError("Choose an objective");
    if (!Number.isFinite(b) || !Number.isFinite(t) || target.trim() === "") return setError("Baseline and target must be numbers");
    if (b === t) return setError("Target must differ from baseline");
    setError("");
    try {
      await unwrap(
        api.POST(ITEMS, {
          body: {
            kind: "key_result",
            title: title.trim(),
            data: { objective_id: Number(objective), metric: metric.trim(), baseline: b, target: t, current: b, direction: direction(b, t), weight: Number(weight) },
          },
        }),
      );
      setTitle("");
      setTarget("");
      onAdded();
    } catch (err) {
      setError(errorText(err, "Could not add the key result"));
    }
  }

  return (
    <form onSubmit={add} className="flex flex-col gap-2 border-t border-border pt-3">
      <div className="grid gap-2 sm:grid-cols-2">
        <select aria-label="Objective" className={inputClass} value={objective} onChange={(e) => setObjective(e.target.value)}>
          <option value="">Objective…</option>
          {objectives.map((o) => (
            <option key={o.id} value={o.id}>
              {o.title}
            </option>
          ))}
        </select>
        <Input required aria-label="Key result" maxLength={300} placeholder="40 timed answers" value={title} onChange={(e) => setTitle(e.target.value)} />
      </div>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <Field label="Metric">
          <Input maxLength={100} value={metric} onChange={(e) => setMetric(e.target.value)} placeholder="answers" />
        </Field>
        <Field label="Baseline">
          <Input inputMode="decimal" value={baseline} onChange={(e) => setBaseline(e.target.value)} />
        </Field>
        <Field label="Target">
          <Input inputMode="decimal" value={target} onChange={(e) => setTarget(e.target.value)} placeholder="40" />
        </Field>
        <Field label="Weight 1–5">
          <Input type="number" min={1} max={5} value={weight} onChange={(e) => setWeight(e.target.value)} />
        </Field>
      </div>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" variant="ghost">
        Add key result
      </Button>
    </form>
  );
}

export function OkrCard() {
  const [quarter, setQuarter] = useState("");
  const [typed, setTyped] = useState("");
  const summary = useApi(
    () => unwrap(api.GET("/api/d/progress/okrs/summary", { params: { query: quarter ? { quarter } : {} } })),
    quarter,
  );
  const [title, setTitle] = useState("");
  const [area, setArea] = useState<(typeof AREAS)[number]>("upsc");
  const [error, setError] = useState("");
  const s = summary.data;

  async function addObjective(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await unwrap(api.POST(ITEMS, { body: { kind: "objective", title: title.trim(), data: { quarter: s?.quarter ?? quarterOf(indiaToday()), area } } }));
      setTitle("");
      summary.reload();
    } catch (err) {
      setError(errorText(err, "Could not add the objective"));
    }
  }

  return (
    <Card
      title={s ? `OKRs · ${s.quarter}` : "OKRs"}
      action={
        <Input
          aria-label="Quarter (YYYY-Qn)"
          className="w-28 py-1"
          placeholder={s?.quarter ?? "2026-Q4"}
          value={typed}
          onChange={(e) => {
            const v = e.target.value.trim().toUpperCase();
            setTyped(v);
            if (v === "" || /^\d{4}-Q[1-4]$/.test(v)) setQuarter(v);
          }}
        />
      }
    >
      <ErrorText>{summary.error}</ErrorText>
      {summary.loading && !s && <Spinner />}
      {s && (
        <div className="flex flex-col gap-3">
          <div className="grid grid-cols-3 gap-2">
            <Stat label="Quarter score" value={pct(s.score)} hint="0.6–0.7 is good for stretch goals" />
            <Stat label="Elapsed" value={pct(s.elapsed)} />
            <Stat label="Days left" value={s.days_left} hint={`${s.start} to ${s.end}`} />
          </div>
          {s.objectives.length === 0 && <Empty>No objectives for this quarter yet.</Empty>}
          {s.objectives.map((o) => (
            <section key={o.id} className="rounded-lg border border-border p-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="min-w-0 flex-1 font-medium break-words">{o.title}</span>
                <span className="text-xs text-muted">{o.area}</span>
                <span className={cx("rounded-full px-2 py-0.5 text-[11px]", statusTone(o.status))}>
                  {pct(o.score)} · {statusLabel(o.status)}
                </span>
              </div>
              <ul className="divide-y divide-border">
                {o.key_results.map((k) => (
                  <KrRow key={k.id} kr={k} onChanged={summary.reload} />
                ))}
              </ul>
            </section>
          ))}
          <form onSubmit={addObjective} className="flex flex-col gap-2 sm:flex-row">
            <Input required aria-label="New objective" maxLength={300} placeholder="Be Mains-ready in GS2" value={title} onChange={(e) => setTitle(e.target.value)} />
            <select aria-label="Area" className={cx(inputClass, "sm:w-32")} value={area} onChange={(e) => setArea(e.target.value as (typeof AREAS)[number])}>
              {AREAS.map((a) => (
                <option key={a}>{a}</option>
              ))}
            </select>
            <Button type="submit">Add objective</Button>
          </form>
          <ErrorText>{error}</ErrorText>
          {s.objectives.length > 0 && <KrForm objectives={s.objectives} onAdded={summary.reload} />}
        </div>
      )}
    </Card>
  );
}

export function WeeklyReviewCard() {
  const [open, setOpen] = useState(false);
  const draft = useApi(() => (open ? unwrap(api.GET("/api/d/progress/reviews/weekly/draft")) : Promise.resolve(undefined)), String(open));
  const history = useApi(() => unwrap(api.GET(ITEMS, { params: { query: { kind: "weekly_review" } } })));
  const [wins, setWins] = useState("");
  const [misses, setMisses] = useState("");
  const [lessons, setLessons] = useState("");
  const [big3, setBig3] = useState("");
  const [energy, setEnergy] = useState("3");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const d = draft.data;

  async function save(event: FormEvent) {
    event.preventDefault();
    if (!d) return;
    setError("");
    try {
      const n = d.numbers;
      await unwrap(
        api.POST("/api/d/progress/reviews/weekly", {
          body: {
            week_start: d.week_start,
            wins: lines(wins),
            misses: lines(misses),
            lessons: lines(lessons),
            big3_next: lines(big3 || d.big3.join("\n"), 3),
            energy_avg: Number(energy),
            execution_pct: n.execution_pct,
            numbers: {
              study_minutes: n.study_minutes,
              deep_work_hours: n.deep_work_hours,
              habit_rate: n.habit_rate,
              card_retention: n.card_retention,
              tasks_done: n.tasks_done,
              tasks_planned: n.tasks_planned,
            },
          },
        }),
      );
      setMessage("Review saved.");
      setOpen(false);
      history.reload();
    } catch (err) {
      setError(errorText(err, "Could not save the review"));
    }
  }

  async function remember(text: string) {
    try {
      await unwrap(api.POST("/api/d/progress/lessons/remember", { body: { text } }));
      setMessage("Sent to Approvals: save lesson to memory.");
    } catch (err) {
      setError(errorText(err, "Could not send"));
    }
  }

  return (
    <Card title="Sunday review" action={!open && <Button onClick={() => setOpen(true)}>Start review</Button>}>
      {message && <p className="mb-2 text-sm text-success">{message}</p>}
      {open && draft.loading && !d && <Spinner />}
      <ErrorText>{draft.error}</ErrorText>
      {open && d && (
        <form onSubmit={save} className="flex flex-col gap-3">
          <p className="text-xs text-muted">
            Week {d.week_start} to {d.week_end}
          </p>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <Stat label="Execution" value={d.numbers.execution_pct === null ? "—" : `${d.numbers.execution_pct}%`} hint={`${d.numbers.tasks_done}/${d.numbers.tasks_planned} tasks · aim 85%`} />
            <Stat label="Habits" value={d.numbers.habit_rate === null ? "—" : `${d.numbers.habit_rate}%`} />
            <Stat label="Study" value={`${d.numbers.study_minutes}m`} hint={`${d.numbers.deep_work_hours} h deep work`} />
            <Stat label="Card retention" value={d.numbers.card_retention === null ? "—" : `${d.numbers.card_retention}%`} hint={`${d.numbers.card_reviews} reviews`} />
          </div>
          {d.notice && <p className="text-xs text-warning">{d.notice}</p>}
          <ul className="list-disc pl-5 text-sm">
            {d.questions.map((q) => (
              <li key={q}>{q}</li>
            ))}
          </ul>
          <Field label="Wins (one per line)">
            <textarea className={inputClass} rows={2} value={wins} onChange={(e) => setWins(e.target.value)} />
          </Field>
          <Field label="Misses">
            <textarea className={inputClass} rows={2} value={misses} onChange={(e) => setMisses(e.target.value)} />
          </Field>
          <Field label="Lessons">
            <textarea className={inputClass} rows={2} value={lessons} onChange={(e) => setLessons(e.target.value)} />
          </Field>
          <Field label={`Big 3 for next week (suggested: ${d.big3.join("; ") || "none"})`}>
            <textarea className={inputClass} rows={3} value={big3} placeholder={d.big3.join("\n")} onChange={(e) => setBig3(e.target.value)} />
          </Field>
          <Field label="Average energy (1–5)">
            <Input type="number" min={1} max={5} step={0.5} value={energy} onChange={(e) => setEnergy(e.target.value)} />
          </Field>
          <ErrorText>{error}</ErrorText>
          <div className="flex gap-2">
            <Button type="submit">Save review</Button>
            <Button type="button" variant="ghost" onClick={() => setOpen(false)}>
              Cancel
            </Button>
          </div>
        </form>
      )}
      <h3 className="mt-3 text-sm font-semibold">History</h3>
      {history.data?.length === 0 && <p className="text-sm text-muted">No reviews yet.</p>}
      <ul className="flex flex-col divide-y divide-border text-sm">
        {(history.data ?? []).slice(0, 8).map((r) => {
          const data = r.data as { execution_pct?: number | null; lessons?: string[]; big3_next?: string[] };
          return (
            <li key={r.id} className="py-2">
              <div className="font-medium">{r.title}</div>
              <div className="text-xs text-muted">
                Execution {data.execution_pct ?? "—"}% · Big 3: {(data.big3_next ?? []).join("; ") || "—"}
              </div>
              {(data.lessons ?? []).map((l) => (
                <div key={l} className="flex items-center justify-between gap-2 text-xs">
                  <span className="min-w-0 break-words">Lesson: {l}</span>
                  <button className="shrink-0 text-accent underline" onClick={() => void remember(l)}>
                    Save to memory
                  </button>
                </div>
              ))}
            </li>
          );
        })}
      </ul>
    </Card>
  );
}
