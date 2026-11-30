"use client";

import Link from "next/link";
import { useRef, useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Button, Card, cx, Empty, ErrorText, Spinner } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { PAPER_LABELS, type Paper } from "../upsc-lib";
import { AskMentor, KnowledgeCard } from "./knowledge";
import { ACTION_LABELS, LEVEL_LABELS, masteryLabel, progressToNext } from "./mentor-lib";
import { LessonView, LevelChip, SessionView } from "./study";

type View = { kind: "lesson"; code: string } | { kind: "session"; session: Schemas["SessionOut"] } | null;

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function Bar({ value }: { value: number }) {
  return (
    <div className="h-1.5 w-full overflow-hidden rounded bg-background" aria-hidden>
      <div className="h-full bg-accent" style={{ width: `${Math.min(100, Math.max(0, value))}%` }} />
    </div>
  );
}

export default function MentorPage() {
  const next = useApi(() => unwrap(api.GET("/api/d/upsc/mentor/next")));
  const levels = useApi(() => unwrap(api.GET("/api/d/upsc/mentor/levels")));
  const [view, setView] = useState<View>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const workspace = useRef<HTMLDivElement>(null);

  function show(v: View) {
    setView(v);
    setTimeout(() => workspace.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
  }

  async function start(call: () => Promise<Schemas["SessionOut"]>) {
    setBusy(true);
    setError("");
    try {
      show({ kind: "session", session: await call() });
    } catch (err) {
      setError(message(err, "Could not start"));
    } finally {
      setBusy(false);
    }
  }
  const placement = (paper: string, unit: string) =>
    void start(() => unwrap(api.POST("/api/d/upsc/mentor/placement", { body: { paper: paper as Paper, unit } })));
  const practice = (code: string) => void start(() => unwrap(api.POST("/api/d/upsc/mentor/practice", { body: { node_code: code } })));
  const refresh = () => {
    next.reload();
    levels.reload();
  };

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="UPSC mentor" subtitle="Examiner-minded lessons, levelled practice and today's next steps" />
      <p className="text-xs text-muted">
        <Link href="/upsc" className="text-accent">
          ← UPSC
        </Link>{" "}
        · Retrieval from your own knowledge base + expert examiner instructions + a learner model from your practice. Not a fine-tuned model; AI questions are practice, never PYQs.
      </p>
      <ErrorText>{error}</ErrorText>

      <Card title="Today's next steps">
        {next.loading && !next.data && <Spinner />}
        <ErrorText>{next.error}</ErrorText>
        {next.data && (
          <div className="flex flex-col gap-3">
            <p className="text-xs text-muted">
              {next.data.phase_name}
              {next.data.days_to_prelims !== null && ` · ${next.data.days_to_prelims} days to Prelims`} · {next.data.daily_habit}
            </p>
            <ol className="flex flex-col divide-y divide-border">
              {next.data.actions.map((a) => (
                <li key={`${a.action}-${a.code}`} className="flex min-w-0 flex-col gap-1.5 py-2.5 text-sm">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded bg-accent-soft px-1.5 py-0.5 text-xs font-medium text-accent">{ACTION_LABELS[a.action]}</span>
                    <span className="font-mono text-xs text-muted">{a.code}</span>
                    <span className="text-xs text-muted">score {a.score}</span>
                  </div>
                  <p className="line-clamp-2 break-words">{a.action === "placement" ? `${PAPER_LABELS[a.paper as Paper] ?? a.paper}: ${a.unit}` : a.text}</p>
                  <p className="break-words text-xs text-muted">{a.reasons.join(" · ")}</p>
                  <div className="flex flex-wrap gap-2">
                    {a.action === "placement" ? (
                      <Button disabled={busy} onClick={() => placement(a.paper, a.unit)}>
                        Start placement check
                      </Button>
                    ) : (
                      <>
                        {a.action === "revise" && (
                          <Link href="/upsc" className="inline-flex items-center rounded-lg border border-border px-3 py-2 text-sm hover:bg-background">
                            Revise on UPSC page
                          </Link>
                        )}
                        <Button variant={a.action === "practice" ? "ghost" : "primary"} onClick={() => show({ kind: "lesson", code: a.code })}>
                          Lesson
                        </Button>
                        <Button variant={a.action === "practice" ? "primary" : "ghost"} disabled={busy} onClick={() => practice(a.code)}>
                          Practise
                        </Button>
                      </>
                    )}
                  </div>
                </li>
              ))}
            </ol>
          </div>
        )}
      </Card>

      <div ref={workspace} className="scroll-mt-4">
        {view?.kind === "lesson" && <LessonView key={view.code} code={view.code} onPractice={practice} onClose={() => setView(null)} />}
        {view?.kind === "session" && <SessionView key={view.session.id} session={view.session} onDone={refresh} onClose={() => setView(null)} />}
        {busy && <Spinner label="Preparing questions" />}
      </div>

      <Card title="Your level by paper">
        {levels.loading && !levels.data && <Spinner />}
        <ErrorText>{levels.error}</ErrorText>
        {levels.data && levels.data.evidence_count === 0 && <p className="mb-2 text-xs text-muted">No evidence yet: start with a placement check in any unit.</p>}
        {levels.data && (
          <ul className="flex flex-col divide-y divide-border">
            {levels.data.papers
              .filter((p) => p.node_count > 0)
              .map((p) => {
                const progress = progressToNext(p.mean);
                return (
                  <li key={p.paper} className="py-2">
                    <button className="flex w-full min-w-0 items-center gap-2 text-left text-sm" onClick={() => setOpen(open === p.paper ? null : p.paper)} aria-expanded={open === p.paper}>
                      <span className="w-24 shrink-0 font-medium">{PAPER_LABELS[p.paper as Paper] ?? p.paper}</span>
                      <LevelChip level={p.level} />
                      <span className="ml-auto shrink-0 text-xs text-muted">
                        {masteryLabel(p.mean)} · {p.assessed}/{p.node_count}
                      </span>
                    </button>
                    <div className="mt-1.5">
                      <Bar value={progress.pct} />
                      <p className="mt-0.5 text-xs text-muted">{progress.next ? `${progress.pct}% of the way to ${LEVEL_LABELS[progress.next]}` : "Advanced: keep it with spaced revision"}</p>
                    </div>
                    {open === p.paper && (
                      <ul className="mt-2 flex flex-col gap-3">
                        {p.units.map((u) => (
                          <li key={u.key} className="rounded-lg border border-border p-2">
                            <div className="flex flex-wrap items-center gap-2 text-sm">
                              <span className="min-w-0 flex-1 break-words font-medium">{u.unit}</span>
                              <LevelChip level={u.level} />
                              <span className="text-xs text-muted">
                                {masteryLabel(u.mean)} · {u.assessed}/{u.node_count}
                              </span>
                            </div>
                            <Button variant="ghost" className="mt-2" disabled={busy} onClick={() => placement(p.paper, u.unit)}>
                              Placement check
                            </Button>
                            <ul className="mt-2 flex flex-col divide-y divide-border">
                              {u.nodes.map((n) => (
                                <li key={n.code} className="flex min-w-0 flex-col gap-1 py-1.5 text-xs">
                                  <p className="break-words">
                                    <span className="font-mono text-muted">{n.code}</span> {n.text}
                                  </p>
                                  <div className="flex flex-wrap items-center gap-3">
                                    <span className={cx(n.mastery === null ? "text-muted" : "font-medium")}>Mastery {masteryLabel(n.mastery)}</span>
                                    <button className="text-accent" onClick={() => show({ kind: "lesson", code: n.code })}>
                                      Lesson
                                    </button>
                                    <button className="text-accent" disabled={busy} onClick={() => practice(n.code)}>
                                      Practise
                                    </button>
                                  </div>
                                </li>
                              ))}
                            </ul>
                          </li>
                        ))}
                      </ul>
                    )}
                  </li>
                );
              })}
          </ul>
        )}
        {levels.data && levels.data.papers.length === 0 && <Empty>No syllabus loaded.</Empty>}
        {levels.data && (
          <p className="mt-2 text-xs text-muted">
            Mastery moves {Math.round(levels.data.alpha * 100)}% of the way to each new result; levels: under {Math.round(levels.data.thresholds.intermediate * 100)}% beginner, under {Math.round(levels.data.thresholds.advanced * 100)}% intermediate, else advanced.
          </p>
        )}
      </Card>

      <AskMentor />
      <KnowledgeCard />
    </div>
  );
}
