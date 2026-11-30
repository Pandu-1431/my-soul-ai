"use client";

import Link from "next/link";
import { type FormEvent, useEffect, useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Markdown } from "@/components/markdown";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { deptApi } from "@/lib/dept";
import { percent } from "@/lib/format";
import { useApi } from "@/lib/use-api";

import { ANSWER_MARKS, type AnswerData, formatClock, MAINS_PAPERS, PAPER_LABELS, timeBudget, wordCount } from "../upsc-lib";

const upsc = deptApi("upsc");
const WORD_LIMITS: Record<number, number> = { 10: 150, 15: 250, 20: 250, 125: 1100 };

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

/** Elapsed seconds since `startedAt` (ticks once a second while running). */
function useElapsed(startedAt: number | null) {
  const [now, setNow] = useState(0);
  useEffect(() => {
    if (startedAt === null) return;
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [startedAt]);
  return startedAt === null ? 0 : Math.max(0, (now - startedAt) / 1000);
}

function Writer({ onSaved }: { onSaved: (id: number) => void }) {
  const [question, setQuestion] = useState("");
  const [paper, setPaper] = useState<(typeof MAINS_PAPERS)[number]>("GS2");
  const [marks, setMarks] = useState(10);
  const [codes, setCodes] = useState("");
  const [text, setText] = useState("");
  const [startedAt, setStartedAt] = useState<number | null>(null);
  const [frozen, setFrozen] = useState<number | null>(null);
  const running = startedAt !== null;
  const elapsed = useElapsed(startedAt);
  const seconds = frozen ?? elapsed;
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const budget = timeBudget(marks);
  const limit = WORD_LIMITS[marks];
  const words = wordCount(text);

  function toggle() {
    if (running) {
      setFrozen(elapsed);
      setStartedAt(null);
    } else {
      setFrozen(null);
      setStartedAt(Date.now());
    }
  }

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const minutes = Math.round(((running ? elapsed : seconds) / 60) * 10) / 10;
    try {
      const item = await upsc.create<AnswerData>({
        kind: "answer",
        title: question.trim().slice(0, 300),
        data: {
          question,
          paper,
          marks,
          word_limit: limit,
          time_taken_min: minutes > 0 ? minutes : null,
          answer_text: text,
          node_codes: codes.split(/[\s,]+/).filter(Boolean),
        },
      });
      setStartedAt(null);
      setFrozen(null);
      setText("");
      setQuestion("");
      onSaved(item.id);
    } catch (err) {
      setError(message(err, "Could not save the answer"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="flex flex-col gap-3">
      <Field label="Question">
        <textarea required maxLength={2000} rows={2} className={inputClass} value={question} onChange={(e) => setQuestion(e.target.value)} />
      </Field>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <Field label="Paper">
          <select className={inputClass} value={paper} onChange={(e) => setPaper(e.target.value as typeof paper)}>
            {MAINS_PAPERS.map((p) => (
              <option key={p} value={p}>
                {PAPER_LABELS[p]}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Marks">
          <select className={inputClass} value={marks} onChange={(e) => setMarks(Number(e.target.value))}>
            {ANSWER_MARKS.map((m) => (
              <option key={m} value={m}>
                {m} ({WORD_LIMITS[m]} words)
              </option>
            ))}
          </select>
        </Field>
        <Field label="Syllabus codes (optional)">
          <Input placeholder="GS2.3.1" value={codes} onChange={(e) => setCodes(e.target.value)} />
        </Field>
      </div>
      <div className="flex items-center justify-between gap-2 rounded-lg bg-background px-3 py-2 text-sm">
        <span className={cx("font-mono text-lg tabular-nums", seconds / 60 > budget && "text-danger")}>{formatClock(seconds)}</span>
        <span className="text-xs text-muted">budget {budget} min</span>
        <Button type="button" variant="ghost" className="py-1 text-xs" onClick={toggle}>
          {running ? "Stop" : seconds > 0 ? "Restart" : "Start timer"}
        </Button>
      </div>
      <Field label="Answer">
        <textarea required maxLength={20000} rows={12} className={cx(inputClass, "font-serif leading-relaxed")} value={text} onChange={(e) => setText(e.target.value)} placeholder={"Introduction…\n\n- Point with data\n- Point with example\n\nConclusion / way forward…"} />
      </Field>
      <div className={cx("text-xs", words > limit * 1.2 || (words > 0 && words < limit * 0.8) ? "text-warning" : "text-muted")}>
        {words} / {limit} words
      </div>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" disabled={busy}>
        {busy ? "Saving…" : "Save answer"}
      </Button>
    </form>
  );
}

function Feedback({ id, version, onEvaluated }: { id: number; version: number; onEvaluated: () => void }) {
  const item = useApi(() => upsc.call<{ id: number; data: AnswerData & { checks?: Record<string, unknown> } }>("GET", `/items/${id}`), `${id}#${version}`);
  const [result, setResult] = useState<Schemas["Evaluation"] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const d = item.data?.data;

  async function evaluate() {
    setBusy(true);
    setError("");
    try {
      setResult(await unwrap(api.POST("/api/d/upsc/answers/{item_id}/evaluate", { params: { path: { item_id: id } } })));
      item.reload();
      onEvaluated();
    } catch (err) {
      setError(message(err, "Could not evaluate"));
    } finally {
      setBusy(false);
    }
  }

  if (!d) return item.error ? <ErrorText>{item.error}</ErrorText> : <Spinner />;
  return (
    <div className="flex flex-col gap-3">
      <p className="line-clamp-2 text-sm">{d.question}</p>
      <div className="grid grid-cols-3 gap-2">
        <Stat label="Estimate" value={`${d.score_est ?? "—"}/${d.marks}`} />
        <Stat label="Structure" value={`${d.structure_score ?? 0}/10`} />
        <Stat label="Words" value={d.word_count ?? 0} hint={`limit ${d.word_limit}`} />
      </div>
      {(d.flags ?? []).length > 0 && <p className="text-xs text-warning">Flags: {d.flags?.join(", ")}</p>}
      {result && <p className={cx("text-xs", result.ai_status === "ai" ? "text-success" : "text-muted")}>{result.notice}</p>}
      {d.feedback ? <Markdown>{d.feedback}</Markdown> : <p className="text-sm text-muted">Not evaluated yet.</p>}
      <ErrorText>{error}</ErrorText>
      <Button onClick={() => void evaluate()} disabled={busy}>
        {busy ? "Evaluating…" : "Evaluate"}
      </Button>
    </div>
  );
}

export default function AnswersPage() {
  const [selected, setSelected] = useState<number | null>(null);
  const [version, setVersion] = useState(0);
  const stats = useApi(() => unwrap(api.GET("/api/d/upsc/answers/stats")), String(version));
  const changed = () => setVersion((v) => v + 1);
  const s = stats.data;

  return (
    <>
      <PageHeader title="Answer-writing lab" subtitle="Timed Mains answers with rubric-based feedback." />
      <div className="grid gap-4 px-4 pb-8 md:px-8 xl:grid-cols-3">
        <Link href="/upsc" className="text-sm text-accent xl:col-span-3">
          ← UPSC
        </Link>
        <Card title="Write" className="xl:col-span-2">
          <Writer
            onSaved={(id) => {
              setSelected(id);
              changed();
            }}
          />
        </Card>
        <div className="flex flex-col gap-4">
          <Card title="Feedback">
            {selected === null ? <Empty>Save an answer or pick one from the trend to see feedback.</Empty> : <Feedback id={selected} version={version} onEvaluated={changed} />}
          </Card>
          <Card title="Trend · last 10">
            <ErrorText>{stats.error}</ErrorText>
            {s && s.total === 0 && <Empty>No answers yet.</Empty>}
            {s && s.total > 0 && (
              <>
                <div className="mb-3 grid grid-cols-2 gap-2">
                  <Stat label="Avg pace" value={s.avg_pace ?? "—"} hint="1.0 = on budget" />
                  <Stat label="Avg length" value={s.avg_length_ratio ?? "—"} hint="× word limit" />
                </div>
                <ul className="mb-3 flex flex-col gap-1 text-sm">
                  {s.papers.map((p) => (
                    <li key={p.paper} className="flex justify-between">
                      <span>{PAPER_LABELS[p.paper as keyof typeof PAPER_LABELS] ?? p.paper}</span>
                      <span className="tabular-nums text-muted">
                        {percent(p.avg_percent)} · {p.count}
                      </span>
                    </li>
                  ))}
                </ul>
                <div className="flex h-20 items-end gap-1" aria-label="Estimate per answer">
                  {s.trend.map((t) => (
                    <button key={t.id} title={`${t.paper} ${t.score_est}/${t.marks}`} onClick={() => setSelected(t.id)} className={cx("flex-1 rounded-t bg-accent/70 hover:bg-accent", selected === t.id && "bg-accent")} style={{ height: `${Math.max(4, (t.percent / 60) * 100)}%` }} />
                  ))}
                </div>
              </>
            )}
          </Card>
          <Card title="Rewrite queue">
            {(s?.rewrite_queue.length ?? 0) === 0 ? (
              <Empty>Nothing to rewrite.</Empty>
            ) : (
              <ul className="flex flex-col divide-y divide-border">
                {s?.rewrite_queue.map((r) => (
                  <li key={r.id}>
                    <button onClick={() => setSelected(r.id)} className="w-full py-2 text-left text-sm">
                      <div className="truncate">{r.question}</div>
                      <div className={cx("text-xs", r.overdue ? "text-danger" : "text-muted")}>
                        {r.paper} · rewrite by {r.rewrite_due}
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      </div>
    </>
  );
}
