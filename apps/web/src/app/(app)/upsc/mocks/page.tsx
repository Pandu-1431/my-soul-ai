"use client";

import Link from "next/link";
import { type FormEvent, useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Markdown } from "@/components/markdown";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { deptApi } from "@/lib/dept";
import { useApi } from "@/lib/use-api";

import { addDays, linePoints, type MistakeData, type MistakeType, MISTAKE_TYPES, type MockData, mockNet, shares, todayIndia } from "../upsc-lib";

const upsc = deptApi("upsc");
type MockPaper = "GS" | "CSAT";
const TYPE_COLOURS: Record<MistakeType, string> = {
  concept: "bg-danger",
  recall: "bg-warning",
  misread: "bg-accent",
  elimination: "bg-success",
  silly: "bg-muted",
  time: "bg-border",
};

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function num(value: string): number {
  return Number(value) || 0;
}

function MockForm({ paper, onSaved }: { paper: MockPaper; onSaved: () => void }) {
  const [date, setDate] = useState("");
  const [source, setSource] = useState("");
  const [total, setTotal] = useState(paper === "GS" ? "100" : "80");
  const [correct, setCorrect] = useState("");
  const [wrong, setWrong] = useState("");
  const [cutoff, setCutoff] = useState("");
  const [mistakes, setMistakes] = useState<Partial<Record<MistakeType, string>>>({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const attempted = num(correct) + num(wrong);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const day = date || todayIndia();
    try {
      await upsc.create<MockData>({
        kind: "mock",
        title: `${paper} mock ${day}${source ? ` · ${source}` : ""}`,
        data: {
          paper,
          source,
          date: day,
          total_q: num(total),
          attempted,
          correct: num(correct),
          wrong: num(wrong),
          cutoff_ref: cutoff ? Number(cutoff) : null,
          mistakes: Object.fromEntries(MISTAKE_TYPES.map((t) => [t, num(mistakes[t] ?? "")])),
        },
      });
      setCorrect("");
      setWrong("");
      setMistakes({});
      onSaved();
    } catch (err) {
      setError(message(err, "Could not save the mock"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="flex flex-col gap-3">
      <div className="grid grid-cols-2 gap-3">
        <Field label="Date (blank = today)">
          <Input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        </Field>
        <Field label="Source">
          <Input maxLength={300} placeholder="Self test 4" value={source} onChange={(e) => setSource(e.target.value)} />
        </Field>
        <Field label="Total questions">
          <Input type="number" required min={1} max={200} value={total} onChange={(e) => setTotal(e.target.value)} />
        </Field>
        <Field label="Cut-off reference">
          <Input type="number" step="0.01" min={0} placeholder="your estimate" value={cutoff} onChange={(e) => setCutoff(e.target.value)} />
        </Field>
        <Field label="Correct">
          <Input type="number" required min={0} max={200} value={correct} onChange={(e) => setCorrect(e.target.value)} />
        </Field>
        <Field label="Wrong">
          <Input type="number" required min={0} max={200} value={wrong} onChange={(e) => setWrong(e.target.value)} />
        </Field>
      </div>
      <p className="text-xs text-muted">
        Attempted {attempted} · net {mockNet(paper, num(correct), num(wrong))} (wrong answers lose ⅓ of the marks)
      </p>
      <details>
        <summary className="cursor-pointer text-sm text-muted">Mistake types (optional)</summary>
        <div className="mt-2 grid grid-cols-3 gap-2">
          {MISTAKE_TYPES.map((t) => (
            <Field key={t} label={t}>
              <Input type="number" min={0} max={200} value={mistakes[t] ?? ""} onChange={(e) => setMistakes((m) => ({ ...m, [t]: e.target.value }))} />
            </Field>
          ))}
        </div>
      </details>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" disabled={busy}>
        {busy ? "Saving…" : "Save mock"}
      </Button>
    </form>
  );
}

function NetChart({ trend }: { trend: Schemas["MockTrend"] }) {
  const nets = trend.points.map((p) => p.net);
  if (nets.length === 0) return <Empty>No mocks yet.</Empty>;
  const cutoff = trend.cutoff_ref;
  const values = cutoff === null ? nets : [...nets, cutoff];
  const min = Math.min(0, ...values);
  const max = Math.max(...values) * 1.1 || 1;
  const height = 120;
  const width = 300;
  const cutY = cutoff === null ? null : height - ((cutoff - min) / (max - min)) * height;
  return (
    <svg viewBox={`-6 -6 ${width + 12} ${height + 12}`} className="h-36 w-full" role="img" aria-label="Net score per mock against the cut-off reference">
      {cutY !== null && <line x1={0} x2={width} y1={cutY} y2={cutY} className="stroke-warning" strokeDasharray="4 4" />}
      <polyline points={linePoints(nets, width, height, min, max)} fill="none" className="stroke-accent" strokeWidth={2} />
      {linePoints(nets, width, height, min, max)
        .split(" ")
        .map((pt, i) => {
          const [x, y] = pt.split(",").map(Number);
          return <circle key={i} cx={x} cy={y} r={3} className="fill-accent" />;
        })}
    </svg>
  );
}

function MistakeBar({ trend }: { trend: Schemas["MockTrend"] }) {
  const counts = trend.mistake_types.map((m) => m.count);
  const pct = shares(counts);
  if (counts.every((c) => c === 0)) return <Empty>No mistake types logged.</Empty>;
  return (
    <div className="flex flex-col gap-2">
      <div className="flex h-4 w-full overflow-hidden rounded">
        {trend.mistake_types.map((m, i) => (pct[i] > 0 ? <div key={m.type} className={TYPE_COLOURS[m.type as MistakeType]} style={{ width: `${pct[i]}%` }} title={`${m.type}: ${m.count}`} /> : null))}
      </div>
      <ul className="flex flex-wrap gap-x-3 gap-y-1 text-xs text-muted">
        {trend.mistake_types.map((m) => (
          <li key={m.type} className="flex items-center gap-1">
            <span className={cx("inline-block h-2 w-2 rounded-sm", TYPE_COLOURS[m.type as MistakeType])} />
            {m.type} {m.count}
          </li>
        ))}
      </ul>
      {trend.tip && (
        <p className="text-sm">
          <span className="font-medium">Most frequent: {trend.top_mistake}.</span> {trend.tip}
        </p>
      )}
    </div>
  );
}

function Mistakes({ version, onChanged }: { version: number; onChanged: () => void }) {
  const list = useApi(async () => {
    const items = await upsc.list<MistakeData>({ kind: "mistake", status: "open" });
    const today = todayIndia();
    return items.filter((m) => m.data.revisit_on && m.data.revisit_on <= today);
  }, String(version));
  const [type, setType] = useState<MistakeType>("concept");
  const [code, setCode] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const due = list.data ?? [];

  async function add(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await upsc.create<MistakeData>({ kind: "mistake", title: note.trim().slice(0, 300) || type, data: { type, node_code: code.trim() || null, note, revisit_on: addDays(todayIndia(), 7) } });
      setNote("");
      setCode("");
      onChanged();
    } catch (err) {
      setError(message(err, "Could not save the mistake"));
    }
  }

  async function done(id: number) {
    try {
      await upsc.update(id, { status: "done" });
      onChanged();
    } catch (err) {
      setError(message(err, "Could not update"));
    }
  }

  return (
    <div className="flex flex-col gap-3">
      <form onSubmit={add} className="flex flex-col gap-2">
        <div className="grid grid-cols-2 gap-2">
          <select aria-label="Mistake type" className={inputClass} value={type} onChange={(e) => setType(e.target.value as MistakeType)}>
            {MISTAKE_TYPES.map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
          <Input aria-label="Syllabus code" placeholder="GS3.1.3 (optional)" value={code} onChange={(e) => setCode(e.target.value)} />
        </div>
        <Input aria-label="What went wrong" required maxLength={2000} placeholder="What went wrong and the fix" value={note} onChange={(e) => setNote(e.target.value)} />
        <Button type="submit" variant="ghost">
          Log mistake (revisit in 7 days)
        </Button>
      </form>
      <ErrorText>{list.error || error}</ErrorText>
      <div className="text-xs font-medium text-muted">Revisit today ({due.length})</div>
      {due.length === 0 ? (
        <p className="text-xs text-muted">Nothing to revisit today.</p>
      ) : (
        <ul className="flex flex-col divide-y divide-border">
          {due.map((m) => (
            <li key={m.id} className="flex items-center gap-2 py-2 text-sm">
              <div className="min-w-0 flex-1">
                <div className="truncate">{m.data.note || m.title}</div>
                <div className="text-xs text-muted">
                  {m.data.type}
                  {m.data.node_code ? ` · ${m.data.node_code}` : ""} · {m.data.revisit_on}
                </div>
              </div>
              <Button variant="ghost" className="py-1 text-xs" onClick={() => void done(m.id)}>
                Done
              </Button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function Insights() {
  const [out, setOut] = useState<Schemas["MistakeInsight"] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function run() {
    setBusy(true);
    setError("");
    try {
      setOut(await unwrap(api.POST("/api/d/upsc/mocks/insights")));
    } catch (err) {
      setError(message(err, "Could not summarise"));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="flex flex-col gap-2">
      {out && (
        <>
          {out.notice && <p className="text-xs text-muted">{out.notice}</p>}
          <Markdown>{out.summary}</Markdown>
        </>
      )}
      <ErrorText>{error}</ErrorText>
      <Button variant="ghost" onClick={() => void run()} disabled={busy}>
        {busy ? "Thinking…" : "This week's pattern"}
      </Button>
    </div>
  );
}

export default function MocksPage() {
  const [paper, setPaper] = useState<MockPaper>("GS");
  const [version, setVersion] = useState(0);
  const trend = useApi(() => unwrap(api.GET("/api/d/upsc/mocks/trend", { params: { query: { paper } } })), `${paper}#${version}`);
  const changed = () => setVersion((v) => v + 1);
  const t = trend.data;

  return (
    <>
      <PageHeader title="Mocks & mistakes" subtitle="Net scores, risk-taking and the mistake register." />
      <div className="grid gap-4 px-4 pb-8 md:px-8 xl:grid-cols-3">
        <div className="flex items-center justify-between gap-2 xl:col-span-3">
          <Link href="/upsc" className="text-sm text-accent">
            ← UPSC
          </Link>
          <div className="flex gap-1" role="tablist">
            {(["GS", "CSAT"] as const).map((p) => (
              <button key={p} role="tab" aria-selected={paper === p} onClick={() => setPaper(p)} className={cx("rounded-md px-3 py-1 text-sm", paper === p ? "bg-accent-soft text-accent" : "text-muted")}>
                {p}
              </button>
            ))}
          </div>
        </div>
        <Card title={`Quick entry · ${paper}`}>
          <MockForm key={paper} paper={paper} onSaved={changed} />
        </Card>
        <Card title="Net score vs cut-off" className="xl:col-span-2">
          {trend.loading && !t && <Spinner />}
          <ErrorText>{trend.error}</ErrorText>
          {t && (
            <div className="flex flex-col gap-3">
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                <Stat label="Rolling 5" value={t.rolling5 ?? "—"} />
                <Stat label="Cut-off ref" value={t.cutoff_ref ?? "—"} />
                <Stat label="Margin" value={t.margin === null ? "—" : `${t.margin > 0 ? "+" : ""}${t.margin}`} />
                <Stat label="Accuracy" value={t.latest_accuracy === null ? "—" : `${Math.round(t.latest_accuracy * 1000) / 10}%`} hint="latest" />
              </div>
              <p className={cx("text-sm", t.margin !== null && t.margin < 15 ? "text-warning" : "text-muted")}>{t.margin_note}</p>
              {t.risk_note && <p className="text-sm text-muted">{t.risk_note}</p>}
              {t.qualifies !== null && (
                <p className={cx("text-sm", t.qualifies ? "text-success" : "text-danger")}>
                  {t.qualifies ? "Latest CSAT clears the 33% qualifying mark." : "Latest CSAT is below the 33% qualifying mark."}
                </p>
              )}
              <NetChart trend={t} />
            </div>
          )}
        </Card>
        <Card title="Mistake types">{t && <MistakeBar trend={t} />}</Card>
        <Card title="Mistake register">
          <Mistakes version={version} onChanged={changed} />
        </Card>
        <Card title="Weekly pattern">
          <Insights />
        </Card>
      </div>
    </>
  );
}
