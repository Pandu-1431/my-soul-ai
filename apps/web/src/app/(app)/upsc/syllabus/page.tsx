"use client";

import Link from "next/link";
import { type FormEvent, useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { deptApi, type DeptItem } from "@/lib/dept";
import { percent } from "@/lib/format";
import { useApi } from "@/lib/use-api";

import { COVERAGE, COVERAGE_LABELS, type CoverageLevel, heatClass, type Paper, PAPER_LABELS, PAPERS, PYQ_MARKS, type PyqData, type SyllabusNodeData } from "../upsc-lib";

const upsc = deptApi("upsc");

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function Bar({ value }: { value: number | null }) {
  return (
    <div className="h-1.5 w-full overflow-hidden rounded bg-background" aria-hidden>
      <div className="h-full bg-accent" style={{ width: `${Math.min(100, value ?? 0)}%` }} />
    </div>
  );
}

function NodeRow({ node, onChanged }: { node: Schemas["NodeOut"]; onChanged: () => void }) {
  const [error, setError] = useState("");
  async function save(data: Partial<SyllabusNodeData>) {
    setError("");
    try {
      await upsc.update<Partial<SyllabusNodeData>>(node.id, { data });
      onChanged();
    } catch (err) {
      setError(message(err, "Could not save"));
    }
  }
  return (
    <li className="flex flex-col gap-2 py-2 text-sm">
      <div className="flex items-start gap-2">
        <span className={cx("shrink-0 rounded px-1.5 text-xs tabular-nums", heatClass(node.pyq_n))} title="PYQs in the last 10 years">
          {node.pyq_n}
        </span>
        <div className="min-w-0 flex-1">
          <span className="mr-1 font-mono text-xs text-muted">{node.code}</span>
          {node.text}
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-2 pl-7 text-xs">
        <select aria-label={`Coverage of ${node.code}`} className={cx(inputClass, "w-auto py-1 text-xs")} value={node.coverage} onChange={(e) => void save({ coverage: e.target.value as CoverageLevel })}>
          {COVERAGE.map((c) => (
            <option key={c} value={c}>
              {COVERAGE_LABELS[c]}
            </option>
          ))}
        </select>
        <select aria-label={`Confidence in ${node.code}`} className={cx(inputClass, "w-auto py-1 text-xs")} value={node.confidence} onChange={(e) => void save({ confidence: Number(e.target.value) })}>
          {[0, 1, 2, 3, 4, 5].map((c) => (
            <option key={c} value={c}>
              Confidence {c}/5
            </option>
          ))}
        </select>
        <span className="text-muted">Priority {node.priority}</span>
        {node.next_due && <span className="text-muted">Revise {node.next_due}</span>}
      </div>
      <ErrorText>{error}</ErrorText>
    </li>
  );
}

function AddPyq({ paper, onAdded }: { paper: Paper; onAdded: () => void }) {
  const [year, setYear] = useState("2025");
  const [marks, setMarks] = useState(paper === "Prelims_GS" ? "2" : paper === "CSAT" ? "2.5" : "10");
  const [text, setText] = useState("");
  const [url, setUrl] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await upsc.create<PyqData>({
        kind: "pyq",
        title: text.trim().slice(0, 300),
        body: text.trim(),
        data: { year: Number(year), paper, marks: Number(marks), node_codes: [], official_pdf_url: url.trim() || null },
      });
      setText("");
      onAdded();
    } catch (err) {
      setError(message(err, "Could not save the question"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="flex flex-col gap-3">
      <div className="grid grid-cols-2 gap-3">
        <Field label="Year">
          <Input type="number" required min={1979} max={2100} value={year} onChange={(e) => setYear(e.target.value)} />
        </Field>
        <Field label="Marks">
          <select className={inputClass} value={marks} onChange={(e) => setMarks(e.target.value)}>
            {PYQ_MARKS.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
          </select>
        </Field>
      </div>
      <Field label={`Question (${PAPER_LABELS[paper]})`}>
        <textarea required maxLength={5000} rows={3} className={inputClass} value={text} onChange={(e) => setText(e.target.value)} />
      </Field>
      <Field label="Official paper link (optional, https)">
        <Input type="url" maxLength={500} placeholder="https://upsc.gov.in/…" value={url} onChange={(e) => setUrl(e.target.value)} />
      </Field>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" disabled={busy}>
        {busy ? "Saving…" : "Add PYQ"}
      </Button>
    </form>
  );
}

function PyqList({ paper, version, onChanged }: { paper: Paper; version: number; onChanged: () => void }) {
  const pyqs = useApi(() => upsc.list<PyqData>({ kind: "pyq" }), String(version));
  const [hints, setHints] = useState<Record<number, Schemas["SuggestedNodes"]>>({});
  const [error, setError] = useState("");
  const mine = (pyqs.data ?? []).filter((q) => q.data.paper === paper);

  async function suggest(q: DeptItem<PyqData>) {
    setError("");
    try {
      const out = await unwrap(api.POST("/api/d/upsc/pyq/{item_id}/suggest-nodes", { params: { path: { item_id: q.id } } }));
      setHints((h) => ({ ...h, [q.id]: out }));
    } catch (err) {
      setError(message(err, "Could not suggest nodes"));
    }
  }

  async function apply(q: DeptItem<PyqData>, codes: string[]) {
    setError("");
    try {
      await upsc.update<Partial<PyqData>>(q.id, { data: { node_codes: codes } });
      setHints((h) => {
        const next = { ...h };
        delete next[q.id];
        return next;
      });
      onChanged();
    } catch (err) {
      setError(message(err, "Could not tag the question"));
    }
  }

  if (pyqs.loading && !pyqs.data) return <Spinner />;
  return (
    <>
      <ErrorText>{pyqs.error || error}</ErrorText>
      {mine.length === 0 ? (
        <Empty>No PYQs for this paper yet. Paste questions from the official papers.</Empty>
      ) : (
        <ul className="flex flex-col divide-y divide-border">
          {mine.map((q) => {
            const hint = hints[q.id];
            return (
              <li key={q.id} className="flex flex-col gap-1 py-2 text-sm">
                <div>
                  <span className="mr-1 text-xs text-muted">
                    {q.data.year} · {q.data.marks}m
                  </span>
                  {q.title}
                </div>
                <div className="flex flex-wrap items-center gap-1 text-xs">
                  {q.data.node_codes.map((c) => (
                    <span key={c} className="rounded bg-accent-soft px-1.5 font-mono text-accent">
                      {c}
                    </span>
                  ))}
                  <button className="text-accent underline-offset-2 hover:underline" onClick={() => void suggest(q)}>
                    Suggest nodes
                  </button>
                </div>
                {hint && (
                  <div className="rounded-lg bg-background p-2 text-xs">
                    {hint.notice && <p className="text-muted">{hint.notice}</p>}
                    {hint.codes.length > 0 && (
                      <div className="mt-1 flex flex-wrap items-center gap-2">
                        <span className="font-mono">{hint.codes.join(", ")}</span>
                        <Button variant="ghost" className="py-0.5 text-xs" onClick={() => void apply(q, hint.codes)}>
                          Apply
                        </Button>
                      </div>
                    )}
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </>
  );
}

function Heatmap({ paper, version }: { paper: Paper; version: number }) {
  const heat = useApi(() => unwrap(api.GET("/api/d/upsc/pyq/heatmap", { params: { query: { paper } } })), `${paper}#${version}`);
  const rows = (heat.data?.rows ?? []).filter((r) => r.total > 0).slice(0, 15);
  return (
    <>
      <ErrorText>{heat.error}</ErrorText>
      {heat.data && rows.length === 0 ? (
        <Empty>No tagged PYQs in the last 10 years for this paper.</Empty>
      ) : (
        <ul className="flex flex-col gap-1 text-sm">
          {rows.map((r) => (
            <li key={r.code} className="flex items-start gap-2">
              <span className={cx("shrink-0 rounded px-1.5 text-xs tabular-nums", heatClass(r.total))}>{r.total}</span>
              <div className="min-w-0 flex-1">
                <div className="truncate">
                  <span className="mr-1 font-mono text-xs text-muted">{r.code}</span>
                  {r.text}
                </div>
                <div className="text-xs text-muted">
                  {Object.entries(r.by_year)
                    .map(([y, n]) => `${y}×${n}`)
                    .join(" · ")}
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
      {heat.data && heat.data.untagged > 0 && <p className="mt-2 text-xs text-warning">{heat.data.untagged} PYQs not tagged yet.</p>}
    </>
  );
}

export default function SyllabusPage() {
  const [paper, setPaper] = useState<Paper>("GS2");
  const [version, setVersion] = useState(0);
  const coverage = useApi(() => unwrap(api.GET("/api/d/upsc/syllabus/coverage")), String(version));
  const [seedError, setSeedError] = useState("");
  const [seeding, setSeeding] = useState(false);
  const changed = () => setVersion((v) => v + 1);
  const current = coverage.data?.papers.find((p) => p.paper === paper);

  async function seed() {
    setSeeding(true);
    setSeedError("");
    try {
      await unwrap(api.POST("/api/d/upsc/syllabus/seed"));
      changed();
    } catch (err) {
      setSeedError(message(err, "Could not load the syllabus"));
    } finally {
      setSeeding(false);
    }
  }

  return (
    <>
      <PageHeader title="Syllabus map" subtitle="Official CSE syllabus, coverage and PYQ heat-map." />
      <div className="flex flex-col gap-4 px-4 pb-8 md:px-8">
        <Link href="/upsc" className="text-sm text-accent">
          ← UPSC
        </Link>
        <div className="flex flex-wrap gap-1" role="tablist">
          {PAPERS.map((p) => (
            <button key={p} role="tab" aria-selected={paper === p} onClick={() => setPaper(p)} className={cx("rounded-md px-2.5 py-1 text-sm", paper === p ? "bg-accent-soft text-accent" : "text-muted hover:bg-surface")}>
              {PAPER_LABELS[p]}
            </button>
          ))}
        </div>
        {coverage.loading && !coverage.data && <Spinner />}
        <ErrorText>{coverage.error || seedError}</ErrorText>
        {coverage.data && coverage.data.papers.length === 0 && (
          <Card title="Load the official syllabus">
            <p className="mb-3 text-sm text-muted">
              Adds every line of the CSE syllabus (Prelims GS, CSAT, Essay, GS 1–4, Sociology I and II) so coverage can be measured. Safe to run again; your progress is kept.
            </p>
            <Button onClick={() => void seed()} disabled={seeding}>
              {seeding ? "Loading…" : "Load syllabus"}
            </Button>
          </Card>
        )}
        <div className="grid grid-cols-[minmax(0,1fr)] gap-4 xl:grid-cols-[repeat(3,minmax(0,1fr))]">
          {current && (
            <Card
              title={`${PAPER_LABELS[paper]} · ${current.node_count} lines`}
              className="xl:col-span-2"
              action={
                <Button variant="ghost" className="py-1 text-xs" onClick={() => void seed()} disabled={seeding}>
                  Re-sync syllabus
                </Button>
              }
            >
              <div className="mb-3 grid grid-cols-2 gap-2">
                <Stat label="PYQ-weighted coverage" value={percent(current.coverage_pct)} />
                <Stat label="Tested / revised" value={`${current.by_status.tested ?? 0} / ${current.by_status.revised ?? 0}`} />
              </div>
              <div className="flex flex-col gap-2">
                {current.units.map((u) => (
                  <details key={`${u.section}-${u.unit}`} className="rounded-lg border border-border px-3 py-2">
                    <summary className="flex cursor-pointer list-none flex-col gap-1">
                      <div className="flex items-center justify-between gap-2 text-sm font-medium">
                        <span className="min-w-0 truncate">{u.unit}</span>
                        <span className="flex shrink-0 items-center gap-2 text-xs">
                          <span className={cx("rounded px-1.5 tabular-nums", heatClass(u.pyq_n))}>{u.pyq_n} PYQ</span>
                          <span className="tabular-nums text-muted">{percent(u.coverage_pct)}</span>
                        </span>
                      </div>
                      <Bar value={u.coverage_pct} />
                    </summary>
                    <ul className="mt-2 flex flex-col divide-y divide-border">
                      {u.nodes.map((n) => (
                        <NodeRow key={n.id} node={n} onChanged={changed} />
                      ))}
                    </ul>
                  </details>
                ))}
              </div>
            </Card>
          )}
          {coverage.data && coverage.data.papers.length > 0 && !current && (
            <Card title={PAPER_LABELS[paper]} className="xl:col-span-2">
              <Empty>No syllabus lines for this paper.</Empty>
            </Card>
          )}
          <div className="flex flex-col gap-4">
            <Card title="Top 10 priority nodes">
              {(coverage.data?.top_priority.length ?? 0) === 0 ? (
                <Empty>Nothing yet.</Empty>
              ) : (
                <ol className="flex flex-col gap-1 text-sm">
                  {coverage.data?.top_priority.map((n) => (
                    <li key={n.id} className="flex gap-2">
                      <span className="w-12 shrink-0 text-right tabular-nums text-muted">{n.priority}</span>
                      <span className="min-w-0 truncate">
                        <span className="mr-1 font-mono text-xs">{n.code}</span>
                        {n.text}
                      </span>
                    </li>
                  ))}
                </ol>
              )}
              <p className="mt-2 text-xs text-muted">Priority = (PYQs + 1) × gap in coverage × (6 − confidence) / 5.</p>
            </Card>
            <Card title={`PYQ heat-map · ${PAPER_LABELS[paper]}`}>
              <Heatmap paper={paper} version={version} />
            </Card>
          </div>
          <Card title="Add a previous-year question">
            <AddPyq key={paper} paper={paper} onAdded={changed} />
          </Card>
          <Card title={`PYQ register · ${PAPER_LABELS[paper]}`} className="xl:col-span-2">
            <PyqList paper={paper} version={version} onChanged={changed} />
          </Card>
        </div>
      </div>
    </>
  );
}
