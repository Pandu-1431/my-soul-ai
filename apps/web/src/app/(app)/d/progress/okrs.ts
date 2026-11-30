/** Pure helpers for OKRs and the weekly review (mirror app/depts/progress/logic.py). */

export type KrStatus = "on_track" | "at_risk" | "off_track";

/** "2026-Q4" for a YYYY-MM-DD day. */
export function quarterOf(day: string): string {
  const [year, month] = day.split("-").map(Number);
  return `${year}-Q${Math.floor((month - 1) / 3) + 1}`;
}

/** KR score: clamp((current - baseline) / (target - baseline), 0, 1). */
export function krScore(baseline: number, target: number, current: number): number {
  if (target === baseline) throw new Error("target must differ from baseline");
  return Math.min(Math.max((current - baseline) / (target - baseline), 0), 1);
}

export function statusLabel(status: KrStatus | null | undefined): string {
  return status === "on_track" ? "on track" : status === "at_risk" ? "at risk" : status === "off_track" ? "off track" : "no KRs";
}

export function statusTone(status: KrStatus | null | undefined): string {
  if (status === "on_track") return "bg-success/10 text-success";
  if (status === "at_risk") return "bg-warning/10 text-warning";
  if (status === "off_track") return "bg-danger/10 text-danger";
  return "bg-background text-muted";
}

/** One entry per non-empty line, trimmed, at most `max`. */
export function lines(text: string, max = 20): string[] {
  return text
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean)
    .slice(0, max);
}

/** "up" when the target is above the baseline, else "down" (the API checks they match). */
export function direction(baseline: number, target: number): "up" | "down" {
  return target > baseline ? "up" : "down";
}
