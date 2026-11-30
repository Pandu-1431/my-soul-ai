"use client";

import { type FormEvent, useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner } from "@/components/ui";
import { ApiError } from "@/lib/api";
import { deptApi, type DeptItem } from "@/lib/dept";
import { useApi } from "@/lib/use-api";

import { AuditCard, BlocksCard } from "./blocks-panel";
import {
  type HabitData,
  type HabitStreak,
  indiaIso,
  indiaLabel,
  type Plan,
  type Priority,
  PRIORITIES,
  parseTags,
  sortTasks,
  streakLabel,
  type TaskData,
  type Today,
  weekPercent,
} from "./logic";

const daily = deptApi("daily_life");

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

const PRIORITY_STYLE: Record<Priority, string> = {
  high: "bg-danger/10 text-danger",
  medium: "bg-warning/10 text-warning",
  low: "bg-accent-soft text-accent",
};

function PriorityBadge({ priority }: { priority: Priority }) {
  return <span className={cx("rounded-full px-2 py-0.5 text-[11px]", PRIORITY_STYLE[priority])}>{priority}</span>;
}

/** Runs an action, then reloads; shows the error in the shared slot. */
function useAction(reload: () => void) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  /** True when the action succeeded (forms keep what was typed when it fails). */
  async function run(action: () => Promise<unknown>, fallback: string): Promise<boolean> {
    setBusy(true);
    setError("");
    try {
      await action();
      return true;
    } catch (err) {
      setError(message(err, fallback));
      return false;
    } finally {
      setBusy(false);
      reload();
    }
  }
  return { error, busy, run };
}

function TodayPanel({ today }: { today: ReturnType<typeof useApi<Today>> }) {
  const data = today.data;
  return (
    <Card title={data ? `Today · ${data.day}` : "Today"}>
      <ErrorText>{today.error}</ErrorText>
      {today.loading && !data && <Spinner />}
      {data && data.tasks.length + data.reminders.length + data.habits.length === 0 && (
        <Empty>All clear: nothing due, no reminders, every habit checked in.</Empty>
      )}
      {data && data.tasks.length > 0 && (
        <div className="mb-3">
          <h3 className="mb-1 text-xs font-medium text-muted uppercase">Tasks due</h3>
          <ul className="flex flex-col gap-1">
            {data.tasks.map((t) => (
              <li key={t.id} className="flex flex-wrap items-center gap-2 text-sm">
                <PriorityBadge priority={t.priority} />
                <span className="min-w-0 flex-1 break-words">{t.title}</span>
                <span className={cx("text-xs", t.overdue ? "text-danger" : "text-muted")}>
                  {t.overdue ? "Overdue · " : ""}
                  {indiaLabel(t.due_at)}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
      {data && data.reminders.length > 0 && (
        <div className="mb-3">
          <h3 className="mb-1 text-xs font-medium text-muted uppercase">Reminders</h3>
          <ul className="flex flex-col gap-1">
            {data.reminders.map((r) => (
              <li key={r.id} className="flex gap-2 text-sm">
                <span className="shrink-0 text-xs text-muted tabular-nums">{indiaLabel(r.due_at)}</span>
                <span className="min-w-0 break-words">{r.title}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      {data && data.habits.length > 0 && (
        <div>
          <h3 className="mb-1 text-xs font-medium text-muted uppercase">Habits to check in</h3>
          <p className="text-sm">{data.habits.map((h) => h.title).join(" · ")}</p>
        </div>
      )}
    </Card>
  );
}

function PlanCard() {
  const [plan, setPlan] = useState<Plan | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function makePlan() {
    setBusy(true);
    setError("");
    try {
      setPlan(await daily.call<Plan>("POST", "/plan-day"));
    } catch (err) {
      setError(message(err, "Could not make a plan"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card
      title="Plan my day"
      action={
        <Button onClick={() => void makePlan()} disabled={busy}>
          {busy ? "Planning…" : plan ? "Re-plan" : "Plan my day"}
        </Button>
      }
    >
      <ErrorText>{error}</ErrorText>
      {!plan && !error && <p className="text-sm text-muted">Orders today&apos;s open tasks (due today or overdue) into a short plan.</p>}
      {plan && (
        <div className="flex flex-col gap-2">
          <p
            className={cx(
              "rounded-lg px-3 py-2 text-xs",
              plan.ai ? "bg-accent-soft text-accent" : "bg-warning/10 text-warning",
            )}
          >
            {plan.ai ? "AI plan · " : "Not AI · "}
            {plan.summary}
          </p>
          {plan.steps.length > 0 && (
            <ol className="flex list-decimal flex-col gap-1 pl-5 text-sm">
              {plan.steps.map((s) => (
                <li key={s.task_id}>
                  <span className="break-words">{s.title}</span>{" "}
                  <span className="text-xs text-muted">
                    · {s.priority}
                    {s.due_at && ` · ${indiaLabel(s.due_at)}`}
                  </span>
                </li>
              ))}
            </ol>
          )}
        </div>
      )}
    </Card>
  );
}

function TaskForm({ onAdd }: { onAdd: (title: string, data: TaskData, due: string | null) => Promise<boolean> }) {
  const [title, setTitle] = useState("");
  const [priority, setPriority] = useState<Priority>("medium");
  const [day, setDay] = useState("");
  const [time, setTime] = useState("");
  const [tags, setTags] = useState("");

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!(await onAdd(title, { priority, tags: parseTags(tags) }, indiaIso(day, time)))) return;
    setTitle("");
    setTags("");
    setDay("");
    setTime("");
  }

  return (
    <form onSubmit={(e) => void submit(e)} className="flex flex-col gap-3 border-t border-border pt-3">
      <Field label="New task">
        <Input required maxLength={300} value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Renew passport" />
      </Field>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Field label="Priority">
          <select className={inputClass} value={priority} onChange={(e) => setPriority(e.target.value as Priority)}>
            {PRIORITIES.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Deadline (India)">
          <Input type="date" value={day} onChange={(e) => setDay(e.target.value)} />
        </Field>
        <Field label="Time">
          <Input type="time" value={time} onChange={(e) => setTime(e.target.value)} disabled={!day} />
        </Field>
        <Field label="Tags">
          <Input value={tags} onChange={(e) => setTags(e.target.value)} placeholder="home, bank" />
        </Field>
      </div>
      <Button type="submit">Add task</Button>
    </form>
  );
}

function TasksCard({ items, reload }: { items: DeptItem<TaskData>[]; reload: () => void }) {
  const action = useAction(reload);
  const [showDone, setShowDone] = useState(false);
  const visible = sortTasks(items).filter((t) => showDone || t.status === "open");
  const doneCount = items.filter((t) => t.status === "done").length;

  return (
    <Card
      title="Tasks"
      action={
        doneCount > 0 && (
          <Button variant="ghost" onClick={() => setShowDone((v) => !v)}>
            {showDone ? "Hide done" : `Show done (${doneCount})`}
          </Button>
        )
      }
    >
      <ErrorText>{action.error}</ErrorText>
      {visible.length === 0 && <Empty>No open tasks. Add one below.</Empty>}
      <ul className="mb-3 flex flex-col divide-y divide-border">
        {visible.map((t) => {
          const done = t.status === "done";
          return (
            <li key={t.id} className="flex items-start gap-3 py-2">
              <input
                type="checkbox"
                className="mt-1 h-4 w-4 shrink-0 accent-[var(--color-accent)]"
                checked={done}
                disabled={action.busy}
                aria-label={done ? `Reopen ${t.title}` : `Complete ${t.title}`}
                onChange={() =>
                  void action.run(() => daily.update(t.id, { status: done ? "open" : "done" }), "Could not update the task")
                }
              />
              <div className="min-w-0 flex-1">
                <div className={cx("text-sm break-words", done && "text-muted line-through")}>{t.title}</div>
                <div className="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-muted">
                  <PriorityBadge priority={t.data.priority ?? "medium"} />
                  {t.due_at && <span>due {indiaLabel(t.due_at)}</span>}
                  {t.data.tags?.length ? <span>#{t.data.tags.join(" #")}</span> : null}
                </div>
              </div>
              <Button
                variant="danger"
                disabled={action.busy}
                aria-label={`Delete ${t.title}`}
                onClick={() => {
                  if (window.confirm(`Delete "${t.title}"?`)) void action.run(() => daily.remove(t.id), "Could not delete");
                }}
              >
                Delete
              </Button>
            </li>
          );
        })}
      </ul>
      <TaskForm
        onAdd={(title, data, due) => action.run(() => daily.create({ kind: "task", title, data, due_at: due }), "Could not add the task")}
      />
    </Card>
  );
}

function HabitsCard({
  streaks,
  reload,
}: {
  streaks: ReturnType<typeof useApi<HabitStreak[]>>;
  reload: () => void;
}) {
  const action = useAction(reload);
  const [title, setTitle] = useState("");
  const [target, setTarget] = useState(3);

  async function add(event: FormEvent) {
    event.preventDefault();
    const added = await action.run(
      () => daily.create<HabitData>({ kind: "habit", title, data: { target_per_week: target, checkins: [] } }),
      "Could not add the habit",
    );
    if (added) setTitle("");
  }

  return (
    <Card title="Habits">
      <ErrorText>{streaks.error || action.error}</ErrorText>
      {streaks.loading && !streaks.data && <Spinner />}
      {streaks.data?.length === 0 && <Empty>No habits yet.</Empty>}
      <ul className="mb-3 flex flex-col gap-3">
        {streaks.data?.map((h) => (
          <li key={h.id} className="rounded-lg bg-background p-3">
            <div className="flex items-start gap-2">
              <div className="min-w-0 flex-1">
                <div className="text-sm font-medium break-words">{h.title}</div>
                <div className="text-xs text-muted">
                  Streak: {streakLabel(h.current_streak)} · this week {h.this_week}/{h.target_per_week}
                  {h.target_met && <span className="text-success"> · target met</span>}
                </div>
              </div>
              <Button
                variant={h.checked_in_today ? "ghost" : "primary"}
                disabled={h.checked_in_today || action.busy}
                onClick={() => void action.run(() => daily.call("POST", `/habits/${h.id}/check-in`), "Could not check in")}
              >
                {h.checked_in_today ? "Done today ✓" : "Check in"}
              </Button>
            </div>
            <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-border" aria-hidden>
              <div
                className={cx("h-full rounded-full", h.target_met ? "bg-success" : "bg-accent")}
                style={{ width: `${weekPercent(h.this_week, h.target_per_week)}%` }}
              />
            </div>
            <div className="mt-1 flex justify-end">
              <button
                className="text-xs text-muted hover:text-danger"
                disabled={action.busy}
                onClick={() => {
                  if (window.confirm(`Delete habit "${h.title}" and its history?`))
                    void action.run(() => daily.remove(h.id), "Could not delete");
                }}
              >
                Delete
              </button>
            </div>
          </li>
        ))}
      </ul>
      <form onSubmit={(e) => void add(e)} className="flex flex-col gap-3 border-t border-border pt-3 sm:flex-row sm:items-end">
        <div className="flex-1">
          <Field label="New habit">
            <Input required maxLength={300} value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Read 20 pages" />
          </Field>
        </div>
        <Field label="Days / week">
          <Input type="number" min={1} max={7} value={target} onChange={(e) => setTarget(Number(e.target.value))} />
        </Field>
        <Button type="submit" disabled={action.busy}>
          Add habit
        </Button>
      </form>
    </Card>
  );
}

function RemindersCard({ items, reload }: { items: DeptItem[]; reload: () => void }) {
  const action = useAction(reload);
  const [title, setTitle] = useState("");
  const [day, setDay] = useState("");
  const [time, setTime] = useState("09:00");
  const open = [...items]
    .filter((r) => r.status === "open")
    .sort((a, b) => (a.due_at ?? "9999").localeCompare(b.due_at ?? "9999"));

  async function add(event: FormEvent) {
    event.preventDefault();
    const added = await action.run(
      () => daily.create({ kind: "reminder", title, data: {}, due_at: indiaIso(day, time) }),
      "Could not add the reminder",
    );
    if (added) setTitle("");
  }

  return (
    <Card title="Reminders">
      <ErrorText>{action.error}</ErrorText>
      {open.length === 0 && <Empty>No reminders.</Empty>}
      <ul className="mb-3 flex flex-col divide-y divide-border">
        {open.map((r) => (
          <li key={r.id} className="flex items-center gap-2 py-2 text-sm">
            <div className="min-w-0 flex-1">
              <div className="break-words">{r.title}</div>
              <div className="text-xs text-muted">{r.due_at ? indiaLabel(r.due_at) : "No time set"}</div>
            </div>
            <Button variant="ghost" disabled={action.busy} onClick={() => void action.run(() => daily.update(r.id, { status: "done" }), "Could not update")}>
              Done
            </Button>
            <Button variant="danger" disabled={action.busy} aria-label={`Delete ${r.title}`} onClick={() => void action.run(() => daily.remove(r.id), "Could not delete")}>
              ✕
            </Button>
          </li>
        ))}
      </ul>
      <form onSubmit={(e) => void add(e)} className="flex flex-col gap-3 border-t border-border pt-3">
        <Field label="New reminder">
          <Input required maxLength={300} value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Call the electrician" />
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Date (India)">
            <Input required type="date" value={day} onChange={(e) => setDay(e.target.value)} />
          </Field>
          <Field label="Time">
            <Input type="time" value={time} onChange={(e) => setTime(e.target.value)} />
          </Field>
        </div>
        <Button type="submit" disabled={action.busy}>
          Add reminder
        </Button>
      </form>
    </Card>
  );
}

export default function DailyLifePage() {
  const items = useApi(() => daily.list<Record<string, unknown>>({}));
  const today = useApi(() => daily.call<Today>("GET", "/today"));
  const streaks = useApi(() => daily.call<HabitStreak[]>("GET", "/habits/streaks"));

  function reloadAll() {
    items.reload();
    today.reload();
    streaks.reload();
  }

  const all = items.data ?? [];
  const tasks = all.filter((i) => i.kind === "task") as unknown as DeptItem<TaskData>[];
  const reminders = all.filter((i) => i.kind === "reminder");

  return (
    <>
      <PageHeader title="Daily Life" subtitle="Tasks, habits and reminders, with a plan for today. Dates are India time." />
      <div className="grid gap-4 px-4 pb-8 md:px-8 lg:grid-cols-[1fr_24rem]">
        <div className="flex min-w-0 flex-col gap-4">
          <TodayPanel today={today} />
          <PlanCard />
          <BlocksCard />
          {items.error && <ErrorText>{items.error}</ErrorText>}
          {items.loading && !items.data ? <Spinner /> : <TasksCard items={tasks} reload={reloadAll} />}
        </div>
        <div className="flex min-w-0 flex-col gap-4">
          <AuditCard />
          <HabitsCard streaks={streaks} reload={reloadAll} />
          {items.data && <RemindersCard items={reminders} reload={reloadAll} />}
        </div>
      </div>
    </>
  );
}
