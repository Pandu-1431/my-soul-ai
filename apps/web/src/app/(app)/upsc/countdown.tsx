"use client";

import Link from "next/link";
import { useState } from "react";

import { Button, Card, cx, ErrorText, Input } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { deptApi } from "@/lib/dept";
import { useApi } from "@/lib/use-api";

import { daysLabel, type ExamEventData } from "./upsc-lib";

const upsc = deptApi("upsc");
const RECALL = [
  [1, "Forgot"],
  [3, "Hazy"],
  [4, "Good"],
  [5, "Easy"],
] as const;

export const SUB_PAGES = [
  ["/upsc/mentor", "Mentor: next steps & lessons"],
  ["/upsc/syllabus", "Syllabus map & PYQs"],
  ["/upsc/answers", "Answer-writing lab"],
  ["/upsc/mocks", "Mocks & mistakes"],
  ["/upsc/sociology", "Sociology optional studio"],
  ["/upsc/cases", "GS4 case-study lab"],
  ["/upsc/essays", "Essay planner"],
  ["/upsc/facts", "Fact & data bank"],
  ["/upsc/schemes", "Scheme registry"],
] as const;

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

/** Days left, current phase and mix, and the syllabus nodes due for revision today. */
export function CountdownStrip({ onChanged }: { onChanged: () => void }) {
  const data = useApi(() => unwrap(api.GET("/api/d/upsc/countdown")));
  const [editing, setEditing] = useState(false);
  const [error, setError] = useState("");
  const c = data.data;

  async function edit() {
    setError("");
    try {
      if (c && !c.saved) await unwrap(api.POST("/api/d/upsc/exam-events/seed"));
      setEditing(true);
      data.reload();
    } catch (err) {
      setError(message(err, "Could not load the dates"));
    }
  }

  async function changeDate(event: Schemas["CountdownEvent"], date: string) {
    if (event.id === null || !date) return;
    setError("");
    try {
      await upsc.update<Partial<ExamEventData>>(event.id, { data: { date } });
      data.reload();
    } catch (err) {
      setError(message(err, "Could not save the date"));
    }
  }

  async function revised(id: number, recall: number) {
    setError("");
    try {
      await unwrap(api.POST("/api/d/upsc/syllabus/{item_id}/revised", { params: { path: { item_id: id } }, body: { recall } }));
      data.reload();
      onChanged();
    } catch (err) {
      setError(message(err, "Could not log the revision"));
    }
  }

  return (
    <Card
      title={c ? `CSE 2027 · ${c.phase.name}` : "CSE 2027"}
      className="xl:col-span-3"
      action={
        <Button variant="ghost" className="py-1 text-xs" onClick={() => (editing ? setEditing(false) : void edit())}>
          {editing ? "Close" : "Edit dates"}
        </Button>
      }
    >
      <ErrorText>{data.error || error}</ErrorText>
      {c && (
        <div className="flex flex-col gap-3">
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {c.events.map((e) => (
              <div key={`${e.key}-${e.date}`} className="rounded-lg bg-background p-3">
                <div className="text-xs text-muted">{e.name}</div>
                <div className={cx("mt-1 text-xl font-semibold tabular-nums", e.status === "done" && "text-muted")}>
                  {daysLabel(e.days_left)}
                </div>
                {editing && e.id !== null ? (
                  <Input type="date" aria-label={`${e.name} date`} className="mt-1 py-1 text-xs" defaultValue={e.date} onBlur={(ev) => void changeDate(e, ev.target.value)} />
                ) : (
                  <div className="text-xs text-muted">{e.date}</div>
                )}
              </div>
            ))}
          </div>
          {editing && (
            <p className="text-xs text-muted">
              Dates from the UPSC 2027 calendar; UPSC may change them. Check the official notice and edit here.
            </p>
          )}
          {c.phase.mix && (
            <div className="flex flex-wrap gap-2 text-xs">
              {Object.entries(c.phase.mix).map(([k, v]) => (
                <span key={k} className="rounded bg-accent-soft px-2 py-0.5 text-accent">
                  {k === "ca" ? "Current affairs" : k[0].toUpperCase() + k.slice(1)} {v}%
                </span>
              ))}
              <span className="text-muted">{c.phase.note}</span>
            </div>
          )}
          <div>
            <div className="mb-1 text-xs font-medium text-muted">Revise today ({c.revise_today.length})</div>
            {c.revise_today.length === 0 ? (
              <p className="text-xs text-muted">Nothing due on the spaced-revision ladder.</p>
            ) : (
              <ul className="flex flex-col divide-y divide-border">
                {c.revise_today.map((n) => (
                  <li key={n.id} className="flex flex-col gap-1 py-2 text-sm sm:flex-row sm:items-center">
                    <div className="min-w-0 flex-1">
                      <div className="truncate">
                        <span className="mr-1 font-mono text-xs text-muted">{n.code}</span>
                        {n.text}
                      </div>
                      <div className={cx("text-xs", n.overdue ? "text-danger" : "text-muted")}>
                        {n.overdue ? "Overdue · " : "Due "}
                        {n.next_due}
                      </div>
                    </div>
                    <div className="flex gap-1">
                      {RECALL.map(([value, label]) => (
                        <button key={value} onClick={() => void revised(n.id, value)} className="rounded-md border border-border px-2 py-1 text-xs hover:bg-background">
                          {label}
                        </button>
                      ))}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
          <nav className="flex flex-wrap gap-2">
            {SUB_PAGES.map(([href, label]) => (
              <Link key={href} href={href} className="rounded-lg border border-border px-3 py-1.5 text-sm hover:bg-background">
                {label} →
              </Link>
            ))}
          </nav>
        </div>
      )}
    </Card>
  );
}

/** Top syllabus nodes by PYQ weight x gap x low confidence (study-plan priority 2). */
export function PriorityNodes() {
  const data = useApi(() => unwrap(api.GET("/api/d/upsc/syllabus/coverage")));
  const top = data.data?.top_priority ?? [];
  return (
    <Card title="Syllabus priorities">
      <ErrorText>{data.error}</ErrorText>
      {data.data && top.length === 0 ? (
        <p className="text-sm text-muted">
          Load the official syllabus on the <Link className="text-accent" href="/upsc/syllabus">syllabus map</Link> to see priorities.
        </p>
      ) : (
        <ol className="flex flex-col gap-2">
          {top.map((n) => (
            <li key={n.id} className="rounded-lg bg-background p-3 text-sm">
              <div className="font-medium">
                <span className="mr-2 rounded bg-accent-soft px-1.5 text-xs text-accent">P2</span>
                <span className="font-mono text-xs">{n.code}</span>
              </div>
              <div className="mt-0.5 line-clamp-2 text-xs text-muted">
                {n.text} · {n.pyq_n} PYQs · priority {n.priority}
              </div>
            </li>
          ))}
        </ol>
      )}
    </Card>
  );
}
