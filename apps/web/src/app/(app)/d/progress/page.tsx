"use client";

import { type FormEvent, useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Button, Card, cx, Empty, ErrorText, Field, Input, Spinner, Stat } from "@/components/ui";
import { ApiError } from "@/lib/api";
import { deptApi } from "@/lib/dept";
import { percent, plural } from "@/lib/format";
import { useApi } from "@/lib/use-api";

import { OkrCard, WeeklyReviewCard } from "./okrs-panel";
import { barHeights, formatMinutes, type GoalSummary, num, paceText, parseAmount, weekday, type WeeklyStudy } from "./logic";

const progress = deptApi("progress");

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

/** Today's date (YYYY-MM-DD) in India, the default for new entries. Only call it in
 * event handlers: reading the clock while rendering breaks prerendering. */
function indiaToday(): string {
  return new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
}

function GoalRow({ goal, onChanged }: { goal: GoalSummary; onChanged: () => void }) {
  const [value, setValue] = useState("");
  const [day, setDay] = useState(""); // blank = today (India)
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const unit = goal.unit ? ` ${goal.unit}` : "";

  async function run(action: () => Promise<unknown>, fallback: string): Promise<boolean> {
    setBusy(true);
    setError("");
    try {
      await action();
      onChanged();
      return true;
    } catch (err) {
      setError(message(err, fallback));
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function checkIn(event: FormEvent) {
    event.preventDefault();
    const amount = parseAmount(value);
    if (amount === null) {
      setError("Enter a number of 0 or more");
      return;
    }
    const saved = await run(
      () => progress.call("POST", `/goals/${goal.id}/check-in`, { value: amount, date: day || indiaToday() }),
      "Could not save",
    );
    if (saved) setValue("");
  }

  return (
    <li className="py-3">
      <div className="flex items-start gap-2">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-medium break-words">{goal.title}</span>
            <span
              className={cx(
                "rounded-full px-2 py-0.5 text-[11px]",
                goal.complete ? "bg-success/10 text-success" : goal.on_track ? "bg-accent-soft text-accent" : "bg-warning/10 text-warning",
              )}
            >
              {goal.complete ? "complete" : goal.on_track ? "on track" : "behind"}
            </span>
          </div>
          <div className="mt-0.5 text-xs text-muted tabular-nums">
            {num(goal.total)} / {num(goal.target)}
            {unit} · {percent(goal.percent)} · {plural(goal.checkins, "check-in")}
          </div>
        </div>
        <button
          className="shrink-0 text-xs text-muted hover:text-danger"
          disabled={busy}
          onClick={() => {
            if (window.confirm(`Delete goal "${goal.title}"? Its check-ins are deleted too.`))
              void run(() => progress.remove(goal.id), "Could not delete");
          }}
        >
          Delete
        </button>
      </div>
      <div
        className="mt-2 h-2 overflow-hidden rounded-full bg-border"
        role="progressbar"
        aria-label={`${goal.title} progress`}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={goal.display_percent}
      >
        <div
          className={cx("h-full rounded-full", goal.complete ? "bg-success" : goal.on_track ? "bg-accent" : "bg-warning")}
          style={{ width: `${goal.display_percent}%` }}
        />
      </div>
      <p className="mt-1 text-xs text-muted">{paceText(goal)}</p>
      <form onSubmit={(e) => void checkIn(e)} className="mt-2 flex flex-wrap items-end gap-2">
        <div className="w-24">
          <Input
            aria-label={`Amount for ${goal.title}`}
            inputMode="decimal"
            placeholder={goal.unit || "amount"}
            value={value}
            onChange={(e) => setValue(e.target.value)}
          />
        </div>
        <div className="w-40">
          <Input aria-label="Date (blank = today)" title="Blank = today" type="date" value={day} onChange={(e) => setDay(e.target.value)} />
        </div>
        <Button type="submit" variant="ghost" disabled={busy || value.trim() === ""}>
          Check in
        </Button>
      </form>
      <ErrorText>{error}</ErrorText>
    </li>
  );
}

function GoalForm({ onAdded }: { onAdded: () => void }) {
  const [title, setTitle] = useState("");
  const [target, setTarget] = useState("");
  const [unit, setUnit] = useState("");
  const [deadline, setDeadline] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const amount = parseAmount(target);
    if (amount === null || amount <= 0) {
      setError("Target must be a number greater than 0");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await progress.create({ kind: "goal", title, data: { target: amount, unit: unit.trim(), deadline: deadline || null } });
      setTitle("");
      setTarget("");
      setUnit("");
      setDeadline("");
      onAdded();
    } catch (err) {
      setError(message(err, "Could not add the goal"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={(e) => void submit(e)} className="flex flex-col gap-3 border-t border-border pt-3">
      <Field label="New goal">
        <Input required maxLength={300} value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Finish Laxmikanth" />
      </Field>
      <div className="grid grid-cols-3 gap-3">
        <Field label="Target">
          <Input required inputMode="decimal" value={target} onChange={(e) => setTarget(e.target.value)} placeholder="600" />
        </Field>
        <Field label="Unit">
          <Input maxLength={30} value={unit} onChange={(e) => setUnit(e.target.value)} placeholder="pages" />
        </Field>
        <Field label="Deadline">
          <Input type="date" value={deadline} onChange={(e) => setDeadline(e.target.value)} />
        </Field>
      </div>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" disabled={busy}>
        {busy ? "Saving…" : "Add goal"}
      </Button>
    </form>
  );
}

function StudyForm({ onAdded }: { onAdded: () => void }) {
  const [subject, setSubject] = useState("");
  const [minutes, setMinutes] = useState(60);
  const [day, setDay] = useState(""); // blank = today (India)
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await progress.create({
        kind: "study_log",
        title: `${subject.trim()} · ${minutes} min`,
        data: { minutes, subject, date: day || indiaToday() },
      });
      onAdded();
    } catch (err) {
      setError(message(err, "Could not log the session"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={(e) => void submit(e)} className="flex flex-col gap-3">
      <Field label="Subject">
        <Input required maxLength={100} value={subject} onChange={(e) => setSubject(e.target.value)} placeholder="Polity" />
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Minutes (1–720)">
          <Input required type="number" min={1} max={720} value={minutes} onChange={(e) => setMinutes(Number(e.target.value))} />
        </Field>
        <Field label="Date (blank = today)">
          <Input type="date" value={day} onChange={(e) => setDay(e.target.value)} />
        </Field>
      </div>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" disabled={busy}>
        {busy ? "Saving…" : "Log study"}
      </Button>
    </form>
  );
}

function WeekChart({ week }: { week: WeeklyStudy }) {
  const heights = barHeights(week.days.map((d) => d.minutes));
  return (
    <div>
      <div className="flex h-40 items-end gap-1 sm:gap-2" role="img" aria-label={`Study minutes per day from ${week.start} to ${week.end}`}>
        {week.days.map((d, i) => (
          <div key={d.day} className="flex h-full min-w-0 flex-1 flex-col items-center justify-end gap-1">
            <span className="text-[10px] text-muted tabular-nums">{d.minutes > 0 ? formatMinutes(d.minutes) : ""}</span>
            <div
              className={cx("w-full max-w-10 rounded-t-md", d.minutes > 0 ? "bg-accent" : "bg-border")}
              style={{ height: d.minutes > 0 ? `${Math.max(heights[i] ?? 0, 4)}%` : "2px" }}
              title={`${d.day}: ${formatMinutes(d.minutes)}`}
            />
          </div>
        ))}
      </div>
      <div className="mt-1 flex gap-1 sm:gap-2">
        {week.days.map((d) => (
          <div key={d.day} className="min-w-0 flex-1 text-center text-[11px] text-muted">
            {weekday(d.day)}
            {d.upsc_attempts > 0 && (
              <span className="block text-accent" title={`${plural(d.upsc_attempts, "UPSC practice attempt")}`}>
                ▲{d.upsc_attempts}
              </span>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export default function ProgressPage() {
  const goals = useApi(() => progress.call<GoalSummary[]>("GET", "/goals/summary"));
  const week = useApi(() => progress.call<WeeklyStudy>("GET", "/study/weekly"));
  const w = week.data;

  return (
    <>
      <PageHeader title="Progress" subtitle="Quarterly OKRs, a Sunday review, goals with check-ins and your study over the last 7 days (India time)." />
      <div className="grid gap-4 px-4 pb-8 md:px-8 lg:grid-cols-[1fr_24rem]">
        <div className="flex min-w-0 flex-col gap-4">
          <OkrCard />
          <WeeklyReviewCard />
          <Card title="Goals">
            <ErrorText>{goals.error}</ErrorText>
            {goals.loading && !goals.data && <Spinner />}
            {goals.data?.length === 0 && <Empty>No goals yet. Add one below.</Empty>}
            <ul className="flex flex-col divide-y divide-border">
              {goals.data?.map((g) => (
                <GoalRow key={g.id} goal={g} onChanged={goals.reload} />
              ))}
            </ul>
            <GoalForm onAdded={goals.reload} />
          </Card>

          <Card title={w ? `Study · ${w.start} to ${w.end}` : "Study · last 7 days"}>
            <ErrorText>{week.error}</ErrorText>
            {week.loading && !w && <Spinner />}
            {w && (
              <div className="flex flex-col gap-4">
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  <Stat label="Total" value={formatMinutes(w.total_minutes)} hint={`${num(w.total_minutes / 7)} min/day avg`} />
                  <Stat label="Top subject" value={w.subjects[0]?.subject ?? "—"} hint={w.subjects[0] ? formatMinutes(w.subjects[0].minutes) : undefined} />
                  <Stat
                    label="UPSC practice"
                    value={w.upsc.attempts}
                    hint={w.upsc.attempts ? `${percent(w.upsc.accuracy_percent)} accuracy` : "no attempts"}
                  />
                </div>
                {w.total_minutes === 0 && w.upsc.attempts === 0 ? (
                  <Empty>Nothing logged in the last 7 days.</Empty>
                ) : (
                  <WeekChart week={w} />
                )}
                {w.subjects.length > 0 && (
                  <ul className="flex flex-col gap-1 text-sm">
                    {w.subjects.map((s) => (
                      <li key={s.subject} className="flex justify-between gap-2">
                        <span className="min-w-0 break-words">{s.subject}</span>
                        <span className="shrink-0 text-muted tabular-nums">{formatMinutes(s.minutes)}</span>
                      </li>
                    ))}
                  </ul>
                )}
                {w.upsc.subjects.length > 0 && (
                  <p className="text-xs text-muted">
                    ▲ UPSC practice (read-only from the UPSC section):{" "}
                    {w.upsc.subjects.map((s) => `${s.subject} ${s.attempts}`).join(" · ")}
                  </p>
                )}
              </div>
            )}
          </Card>
        </div>

        <Card title="Log study" className="self-start">
          <StudyForm onAdded={week.reload} />
        </Card>
      </div>
    </>
  );
}
