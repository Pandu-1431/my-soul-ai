/** Pure helpers for time blocks (mirror app/depts/daily_life/logic.py). */

export const CATEGORIES = ["deep", "study", "shallow", "health", "admin", "break", "creative"] as const;
export type Category = (typeof CATEGORIES)[number];

export function toMinutes(hhmm: string): number {
  const [h, m] = hhmm.split(":").map(Number);
  return h * 60 + m;
}

/** start < other.end and end > other.start; touching edges are fine. */
export function overlaps(a: { start: string; end: string }, b: { start: string; end: string }): boolean {
  return toMinutes(a.start) < toMinutes(b.end) && toMinutes(a.end) > toMinutes(b.start);
}

/** "" when the block is fine, else the reason (the API checks again). */
export function blockProblem(block: { start: string; end: string }, others: { start: string; end: string; title?: string }[]): string {
  const valid = /^([01]\d|2[0-3]):[0-5]\d$/;
  if (!valid.test(block.start) || !valid.test(block.end)) return "Times must be HH:MM";
  if (block.end <= block.start) return "End must be after start (blocks cannot cross midnight)";
  const clash = others.find((o) => overlaps(block, o));
  return clash ? `Overlaps ${clash.title ?? "another block"} (${clash.start}–${clash.end})` : "";
}

/** Bar width in percent of the largest value. */
export function share(value: number, max: number): number {
  return max > 0 ? Math.round((100 * value) / max) : 0;
}

export function percentText(ratio: number | null | undefined): string {
  return ratio === null || ratio === undefined ? "—" : `${(ratio * 100).toFixed(1)}%`;
}
