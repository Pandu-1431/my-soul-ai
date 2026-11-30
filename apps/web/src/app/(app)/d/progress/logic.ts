/** Pure helpers for the Progress screen. */

export type GoalSummary = {
  id: number;
  title: string;
  unit: string;
  target: number;
  total: number;
  percent: number;
  display_percent: number;
  remaining: number;
  complete: boolean;
  checkins: number;
  start: string;
  deadline: string | null;
  days_left: number | null;
  required_per_day: number | null;
  expected_by_today: number | null;
  on_track: boolean;
};

export type StudyDay = { day: string; minutes: number; upsc_attempts: number };
export type WeeklyStudy = {
  start: string;
  end: string;
  days: StudyDay[];
  total_minutes: number;
  subjects: { subject: string; minutes: number }[];
  upsc: {
    attempts: number;
    total_score: number;
    total_max_score: number;
    accuracy_percent: number | null;
    subjects: { subject: string; attempts: number }[];
  };
};

/** Bar heights as a percent of the busiest day (0 when nothing was logged). */
export function barHeights(minutes: number[]): number[] {
  const most = Math.max(0, ...minutes);
  return minutes.map((m) => (most > 0 ? Math.round((100 * m) / most) : 0));
}

/** 0 -> "0m", 45 -> "45m", 60 -> "1h", 95 -> "1h 35m". */
export function formatMinutes(minutes: number): string {
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  if (hours === 0) return `${rest}m`;
  return rest === 0 ? `${hours}h` : `${hours}h ${rest}m`;
}

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

/** "2026-11-19" -> "Thu" (a calendar date, so no timezone shift). */
export function weekday(isoDay: string): string {
  const [y = 0, m = 1, d = 1] = isoDay.split("-").map(Number);
  return WEEKDAYS[new Date(Date.UTC(y, m - 1, d)).getUTCDay()] ?? "";
}

/** Numbers without float noise: 12 -> "12", 7.5 -> "7.5", 8.333 -> "8.33". */
export function num(value: number): string {
  return String(Math.round(value * 100) / 100);
}

/** One line under a goal's bar describing its pace. */
export function paceText(goal: GoalSummary): string {
  const unit = goal.unit ? ` ${goal.unit}` : "";
  if (goal.complete) return goal.percent > 100 ? `Done: ${num(goal.percent)}% of target` : "Done";
  if (goal.deadline === null) return `${num(goal.remaining)}${unit} to go · no deadline`;
  if (goal.days_left === 0 || goal.required_per_day === null) return `Deadline ${goal.deadline} passed · ${num(goal.remaining)}${unit} short`;
  const days = goal.days_left === 1 ? "1 day" : `${goal.days_left} days`;
  return `Need ${num(goal.required_per_day)}${unit}/day for ${days} (to ${goal.deadline})`;
}

/** The value typed in a number box, or null when it is not a usable number >= 0. */
export function parseAmount(text: string): number | null {
  if (text.trim() === "") return null;
  const value = Number(text);
  return Number.isFinite(value) && value >= 0 ? value : null;
}
