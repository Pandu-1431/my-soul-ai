"use client";

import { useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Button, Card, cx, Empty, ErrorText, inputClass, Spinner, Stat } from "@/components/ui";
import { api, unwrap } from "@/lib/api";
import { percent, plural } from "@/lib/format";
import { useApi } from "@/lib/use-api";

import { CountdownStrip, PriorityNodes } from "./countdown";
import { PracticeForm, RevisionForm, TopicForm } from "./forms";

// The UPSC read endpoints return free-form JSON; these mirror app/upsc/*.py.
type Analytics = {
  practice: { attempts: number; accuracy_percent: number | null };
  subjects: { subject: string; attempts: number; accuracy_percent: number | null }[];
  topics: { total: number; completed: number; in_progress: number; not_started: number; average_confidence: number | null };
  revisions: { pending: number; overdue: number; completed: number };
  low_confidence_topics: { subject: string; topic: string; confidence: number }[];
};
type Progress = {
  pending_revisions: { id: number; subject: string; topic: string; due_date: string; overdue: boolean }[];
};
type Plan = { date: string; personalized: boolean; tasks: { priority: number; subject: string; topic: string; reason: string }[] };
type Schedule = {
  sessions: { type: "study" | "break"; start: string; end: string; minutes: number; subject?: string; topic?: string }[];
  total_study_minutes: number;
};

const STUDY_OPTIONS = [
  [120, "2 hours"],
  [180, "3 hours"],
  [360, "6 hours (normal day)"],
  [480, "8 hours (extended day)"],
] as const;
const FORMS = ["Practice", "Topic", "Revision"] as const;

export default function UpscPage() {
  const [studyMinutes, setStudyMinutes] = useState(180);
  const [form, setForm] = useState<(typeof FORMS)[number]>("Practice");
  const overview = useApi(async () => {
    const [analytics, progress, plan] = await Promise.all([
      unwrap(api.GET("/api/upsc/analytics")) as Promise<Analytics>,
      unwrap(api.GET("/api/upsc/progress")) as Promise<Progress>,
      unwrap(api.GET("/api/upsc/study-plan")) as Promise<Plan>,
    ]);
    return { analytics, progress, plan };
  });
  const schedule = useApi(
    () =>
      unwrap(
        api.GET("/api/upsc/daily-schedule", { params: { query: { study_minutes: studyMinutes } } }),
      ) as Promise<Schedule>,
    String(studyMinutes),
  );
  const refresh = () => {
    overview.reload();
    schedule.reload();
  };

  async function completeRevision(id: number) {
    await api.POST("/api/upsc/revisions/{revision_id}/complete", { params: { path: { revision_id: id } } });
    refresh();
  }

  const data = overview.data;
  return (
    <>
      <PageHeader title="UPSC CSE 2027" subtitle="Prelims, CSAT, Mains and Sociology optional." />
      <div className="grid gap-4 px-4 pb-8 md:px-8 xl:grid-cols-3">
        <CountdownStrip onChanged={refresh} />
        {overview.loading && !data && <Spinner />}
        <ErrorText>{overview.error}</ErrorText>
        {data && (
          <>
            <Card title="Progress" className="xl:col-span-2">
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                <Stat label="Accuracy" value={percent(data.analytics.practice.accuracy_percent)} hint={plural(data.analytics.practice.attempts, "attempt")} />
                <Stat label="Topics completed" value={`${data.analytics.topics.completed}/${data.analytics.topics.total}`} />
                <Stat label="Avg confidence" value={data.analytics.topics.average_confidence ?? "—"} hint="out of 5" />
                <Stat label="Overdue revisions" value={data.analytics.revisions.overdue} hint={`${data.analytics.revisions.pending} pending`} />
              </div>
              {data.analytics.subjects.length > 0 && (
                <table className="mt-4 w-full text-sm">
                  <thead className="text-left text-xs text-muted">
                    <tr>
                      <th className="py-1 font-normal">Subject</th>
                      <th className="py-1 font-normal">Attempts</th>
                      <th className="py-1 font-normal">Accuracy</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.analytics.subjects.map((s) => (
                      <tr key={s.subject} className="border-t border-border">
                        <td className="py-1.5">{s.subject}</td>
                        <td className="py-1.5 tabular-nums">{s.attempts}</td>
                        <td className={cx("py-1.5 tabular-nums", (s.accuracy_percent ?? 100) < 60 && "text-danger")}>
                          {percent(s.accuracy_percent)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </Card>

            <Card title={`Study plan · ${data.plan.date}`}>
              <ol className="flex flex-col gap-2">
                {data.plan.tasks.map((t) => (
                  <li key={`${t.subject}-${t.topic}`} className="rounded-lg bg-background p-3 text-sm">
                    <div className="font-medium">
                      <span className="mr-2 rounded bg-accent-soft px-1.5 text-xs text-accent">P{t.priority}</span>
                      {t.subject} · {t.topic}
                    </div>
                    <div className="mt-0.5 text-xs text-muted">{t.reason}</div>
                  </li>
                ))}
              </ol>
            </Card>

            <Card
              title="Today's timetable"
              action={
                <select
                  aria-label="Study time"
                  className={cx(inputClass, "w-auto py-1 text-xs")}
                  value={studyMinutes}
                  onChange={(e) => setStudyMinutes(Number(e.target.value))}
                >
                  {STUDY_OPTIONS.map(([minutes, label]) => (
                    <option key={minutes} value={minutes}>
                      {label}
                    </option>
                  ))}
                </select>
              }
            >
              {schedule.loading && !schedule.data && <Spinner />}
              <ol className="flex flex-col gap-1 text-sm">
                {schedule.data?.sessions.map((s) => (
                  <li
                    key={s.start}
                    className={cx("flex gap-3 rounded-lg px-3 py-2", s.type === "study" ? "bg-background" : "text-xs text-muted")}
                  >
                    <span className="w-24 shrink-0 tabular-nums">
                      {s.start}–{s.end}
                    </span>
                    <span>{s.type === "study" ? `${s.subject} · ${s.topic}` : "Break"}</span>
                  </li>
                ))}
              </ol>
            </Card>

            <PriorityNodes />

            <Card title="Revisions due">
              {data.progress.pending_revisions.length === 0 ? (
                <Empty>No pending revisions.</Empty>
              ) : (
                <ul className="flex flex-col divide-y divide-border">
                  {data.progress.pending_revisions.map((r) => (
                    <li key={r.id} className="flex items-center gap-3 py-2 text-sm">
                      <div className="min-w-0 flex-1">
                        <div className="truncate">
                          {r.subject} · {r.topic}
                        </div>
                        <div className={cx("text-xs", r.overdue ? "text-danger" : "text-muted")}>
                          {r.overdue ? "Overdue · " : "Due "}
                          {r.due_date}
                        </div>
                      </div>
                      <Button variant="ghost" onClick={() => void completeRevision(r.id)}>
                        Done
                      </Button>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            <Card title="Low-confidence topics">
              {data.analytics.low_confidence_topics.length === 0 ? (
                <Empty>None. Topics rated 0–2 and not completed appear here.</Empty>
              ) : (
                <ul className="flex flex-col gap-1 text-sm">
                  {data.analytics.low_confidence_topics.map((t) => (
                    <li key={`${t.subject}-${t.topic}`} className="flex justify-between gap-2">
                      <span className="truncate">
                        {t.subject} · {t.topic}
                      </span>
                      <span className="text-muted">{t.confidence}/5</span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            <Card
              title="Log"
              action={
                <div className="flex gap-1">
                  {FORMS.map((f) => (
                    <button
                      key={f}
                      onClick={() => setForm(f)}
                      className={cx("rounded-md px-2 py-1 text-xs", form === f ? "bg-accent-soft text-accent" : "text-muted")}
                    >
                      {f}
                    </button>
                  ))}
                </div>
              }
            >
              {form === "Practice" && (
                <PracticeForm onSave={(body) => unwrap(api.POST("/api/upsc/practice", { body }))} onDone={refresh} />
              )}
              {form === "Topic" && (
                <TopicForm onSave={(body) => unwrap(api.POST("/api/upsc/topics", { body }))} onDone={refresh} />
              )}
              {form === "Revision" && (
                <RevisionForm onSave={(body) => unwrap(api.POST("/api/upsc/revisions", { body }))} onDone={refresh} />
              )}
            </Card>
          </>
        )}
      </div>
    </>
  );
}
