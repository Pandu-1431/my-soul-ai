/** Pure helpers for the UPSC mentor page (mirrors app/depts/upsc/mentor.py where noted). */

export type Level = "beginner" | "intermediate" | "advanced";
export const LEVELS: readonly Level[] = ["beginner", "intermediate", "advanced"];
export const LEVEL_LABELS: Record<Level, string> = {
  beginner: "Beginner",
  intermediate: "Intermediate",
  advanced: "Advanced",
};
// Mirrors BEGINNER_BELOW / INTERMEDIATE_BELOW in mentor.py.
export const BEGINNER_BELOW = 0.4;
export const INTERMEDIATE_BELOW = 0.75;

export type ActionKind = "revise" | "fix_mistake" | "placement" | "learn" | "practice";
export const ACTION_LABELS: Record<ActionKind, string> = {
  revise: "Revise",
  fix_mistake: "Fix mistake",
  placement: "Placement check",
  learn: "Learn",
  practice: "Practise",
};

export const KIND_LABELS: Record<string, string> = {
  syllabus: "Syllabus",
  pyq: "PYQ",
  ca_note: "CA note",
  answer: "My answer",
  study_note: "My note",
  mistake: "My mistake",
  memory: "Memory",
};

/** Same thresholds as the API: < 0.4 beginner, < 0.75 intermediate, else advanced. */
export function levelFor(mean: number): Level {
  if (mean < BEGINNER_BELOW) return "beginner";
  if (mean < INTERMEDIATE_BELOW) return "intermediate";
  return "advanced";
}

export function levelClass(level: Level): string {
  if (level === "advanced") return "bg-accent-soft text-success";
  if (level === "intermediate") return "bg-accent-soft text-accent";
  return "bg-background text-warning";
}

/** Progress (0-100) through the current level band towards the next level; null at the top. */
export function progressToNext(mean: number): { next: Level | null; pct: number } {
  const level = levelFor(mean);
  if (level === "advanced") return { next: null, pct: 100 };
  const [start, end] = level === "beginner" ? [0, BEGINNER_BELOW] : [BEGINNER_BELOW, INTERMEDIATE_BELOW];
  const pct = Math.round((100 * (mean - start)) / (end - start));
  return { next: LEVELS[LEVELS.indexOf(level) + 1], pct: Math.max(0, Math.min(100, pct)) };
}

/** 0.504 -> "50%"; null (not assessed) -> "—". */
export function masteryLabel(m: number | null | undefined): string {
  return m === null || m === undefined ? "—" : `${Math.round(m * 100)}%`;
}

/** "+12 pts", "−5 pts", "new: 30%" for a mastery change. */
export function masteryChange(before: number | null, after: number | null): string {
  if (after === null) return "—";
  if (before === null) return `new: ${masteryLabel(after)}`;
  const delta = Math.round((after - before) * 100);
  return `${delta >= 0 ? "+" : "−"}${Math.abs(delta)} pts`;
}

/** MCQ choices: null means skipped; ready once every question has been seen (any value). */
export function emptyChoices(count: number): (number | null)[] {
  return Array.from({ length: count }, () => null);
}

export function setChoice(choices: (number | null)[], index: number, value: number | null): (number | null)[] {
  return choices.map((c, i) => (i === index ? value : c));
}

export function answeredCount(choices: (number | null)[]): number {
  return choices.filter((c) => c !== null).length;
}

/** Option letters A-D as UPSC prints them. */
export function optionLetter(index: number): string {
  return String.fromCharCode(65 + index);
}
