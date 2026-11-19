/** Pure helpers for the Daily Life screen. Times are shown and entered in India time. */

export type Priority = "low" | "medium" | "high";
export const PRIORITIES: Priority[] = ["high", "medium", "low"];

export type TaskData = { priority: Priority; tags: string[] };
export type HabitData = { target_per_week: number; checkins: string[] };

export type HabitStreak = {
  id: number;
  title: string;
  target_per_week: number;
  current_streak: number;
  checked_in_today: boolean;
  last_checkin: string | null;
  week_start: string;
  week_end: string;
  this_week: number;
  target_met: boolean;
};

export type TodayTask = { id: number; title: string; priority: Priority; tags: string[]; due_at: string; overdue: boolean };
export type TodayReminder = { id: number; title: string; body: string; due_at: string };
export type Today = { day: string; tasks: TodayTask[]; reminders: TodayReminder[]; habits: HabitStreak[] };

export type PlanStep = { task_id: number; title: string; priority: Priority; due_at: string | null };
export type Plan = { day: string; steps: PlanStep[]; summary: string; ai: boolean };

const RANK: Record<Priority, number> = { high: 0, medium: 1, low: 2 };
const INDIA = "Asia/Kolkata";

/** A date (YYYY-MM-DD) and optional time (HH:MM) typed in India -> ISO with +05:30.
 *  No time means the end of that day. Empty date -> null (no deadline). */
export function indiaIso(day: string, time = ""): string | null {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day)) return null;
  const clock = /^\d{2}:\d{2}$/.test(time) ? time : "23:59";
  return `${day}T${clock}:00+05:30`;
}

/** "19 Nov, 09:00" in India time. */
export function indiaLabel(iso: string): string {
  return new Date(iso).toLocaleString("en-IN", {
    timeZone: INDIA,
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  });
}

/** Open tasks first; then high > medium > low; then earliest due (undated last); then newest id. */
export function sortTasks<T extends { id: number; status: string; due_at: string | null; data: { priority?: Priority } }>(
  tasks: T[],
): T[] {
  return [...tasks].sort((a, b) => {
    const open = Number(a.status !== "open") - Number(b.status !== "open");
    if (open) return open;
    const rank = RANK[a.data.priority ?? "medium"] - RANK[b.data.priority ?? "medium"];
    if (rank) return rank;
    const due = dueValue(a.due_at) - dueValue(b.due_at);
    if (due) return due;
    return b.id - a.id;
  });
}

function dueValue(iso: string | null): number {
  return iso ? new Date(iso).getTime() : Number.MAX_SAFE_INTEGER;
}

/** "Comma, separated , tags" -> ["Comma", "separated", "tags"] (no blanks or duplicates). */
export function parseTags(text: string): string[] {
  return [...new Set(text.split(",").map((t) => t.trim()).filter(Boolean))].slice(0, 20);
}

/** "No streak yet", "1 day", "5 days". */
export function streakLabel(days: number): string {
  if (days <= 0) return "No streak yet";
  return `${days} day${days === 1 ? "" : "s"}`;
}

/** Share of the weekly target done, 0-100 for a progress bar. */
export function weekPercent(done: number, target: number): number {
  if (target <= 0) return 0;
  return Math.min(100, Math.round((100 * done) / target));
}
