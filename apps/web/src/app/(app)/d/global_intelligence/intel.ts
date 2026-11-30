/** Pure helpers for signals, the radar and forecasts (mirror app/depts/global_intelligence/logic.py). */

export const QUADRANT_LABELS: Record<string, string> = {
  techniques: "Techniques",
  tools: "Tools",
  platforms: "Platforms",
  languages: "Languages & frameworks",
  region: "Regions",
  theme: "Themes",
};
export const RINGS = ["adopt", "trial", "assess", "hold"] as const;
export const HORIZONS = ["H1", "H2", "H3"] as const;

/** HN score: (log10(1 + points) + 0.5 * log10(1 + comments)) * 0.5 ** (age_h / 24). */
export function hnScore(points: number, comments: number, ageHours: number): number {
  return (Math.log10(1 + points) + 0.5 * Math.log10(1 + comments)) * 0.5 ** (Math.max(ageHours, 0) / 24);
}

/** Brier score: mean((p - o)^2); null without resolved forecasts. */
export function brier(pairs: [number, 0 | 1][]): number | null {
  if (pairs.length === 0) return null;
  return pairs.reduce((sum, [p, o]) => sum + (p - o) ** 2, 0) / pairs.length;
}

/** ICD 203 estimative words for a probability (0..1). */
export function likelihoodWord(p: number): string {
  if (p < 0.05) return "almost no chance";
  if (p < 0.2) return "very unlikely";
  if (p < 0.45) return "unlikely";
  if (p <= 0.55) return "roughly even";
  if (p <= 0.8) return "likely";
  if (p <= 0.95) return "very likely";
  return "almost certain";
}

/** Parse a percent typed by the owner ("70" or "70%") into 0.01-0.99, or null. */
export function parseProbability(text: string): number | null {
  const n = Number(text.trim().replace(/%$/, ""));
  if (!Number.isFinite(n) || text.trim() === "") return null;
  const p = Math.round(n) / 100;
  return p >= 0.01 && p <= 0.99 ? p : null;
}

export function staleText(days: number): string {
  return days > 90 ? `stale: reviewed ${days} days ago` : days === 0 ? "reviewed today" : `reviewed ${days} days ago`;
}
