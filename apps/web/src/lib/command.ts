import type { Schemas } from "./api";

type Step = Pick<Schemas["StepOut"], "status">;

/** How far a run has got: finished steps (done, failed or skipped) out of all steps. */
export function runProgress(steps: Step[]): { finished: number; total: number } {
  const finished = steps.filter((s) => s.status !== "pending" && s.status !== "running").length;
  return { finished, total: steps.length };
}

/** A run still moving: polling should continue until it reaches one of these. */
export function isFinal(status: string): boolean {
  return status === "completed" || status === "failed" || status === "cancelled";
}

export const PRIORITIES = ["low", "normal", "high"] as const;
export type Priority = (typeof PRIORITIES)[number];

/** A <input type="datetime-local"> value (local time, no zone) as a UTC ISO timestamp. */
export function toUtcIso(local: string): string {
  const date = new Date(local);
  return Number.isNaN(date.getTime()) ? "" : date.toISOString();
}
