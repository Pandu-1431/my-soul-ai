/** Pure helpers for the UPSC pages (mirrors app/depts/upsc/logic.py where noted). */

export const PAPERS = ["Prelims_GS", "CSAT", "Essay", "GS1", "GS2", "GS3", "GS4", "SOC1", "SOC2"] as const;
export type Paper = (typeof PAPERS)[number];
export const PAPER_LABELS: Record<Paper, string> = {
  Prelims_GS: "Prelims GS",
  CSAT: "CSAT",
  Essay: "Essay",
  GS1: "GS 1",
  GS2: "GS 2",
  GS3: "GS 3",
  GS4: "GS 4",
  SOC1: "Sociology I",
  SOC2: "Sociology II",
};
export const MAINS_PAPERS = ["GS1", "GS2", "GS3", "GS4", "Essay", "SOC1", "SOC2"] as const;
export const COVERAGE = ["not_started", "read", "notes", "revised", "tested"] as const;
export type CoverageLevel = (typeof COVERAGE)[number];
export const COVERAGE_LABELS: Record<CoverageLevel, string> = {
  not_started: "Not started",
  read: "Read",
  notes: "Notes",
  revised: "Revised",
  tested: "Tested",
};
export const MISTAKE_TYPES = ["concept", "recall", "misread", "elimination", "silly", "time"] as const;
export type MistakeType = (typeof MISTAKE_TYPES)[number];
export const PYQ_MARKS = [2, 2.5, 10, 15, 20, 125] as const;
export const ANSWER_MARKS = [10, 15, 20, 125] as const;

export type SyllabusNodeData = {
  paper: Paper;
  code: string;
  official_text: string;
  coverage: CoverageLevel;
  confidence: number;
};
export type PyqData = {
  year: number;
  paper: Paper;
  marks: number;
  node_codes: string[];
  q_no?: number | null;
  theme?: string;
  official_pdf_url?: string | null;
  attempted?: boolean;
};
export type AnswerData = {
  question: string;
  paper: string;
  marks: number;
  word_limit: number;
  time_taken_min: number | null;
  answer_text: string;
  node_codes: string[];
  word_count?: number;
  score_est?: number;
  structure_score?: number;
  flags?: string[];
  feedback?: string;
  ai_status?: "not_evaluated" | "rule_based" | "ai";
  rewrite_due?: string | null;
};
export type MockData = {
  paper: "GS" | "CSAT";
  source: string;
  date: string;
  total_q: number;
  attempted: number;
  correct: number;
  wrong: number;
  time_min?: number | null;
  cutoff_ref?: number | null;
  mistakes?: Partial<Record<MistakeType, number>>;
  net?: number;
};
export type MistakeData = {
  mock_id?: number | null;
  node_code?: string | null;
  type: MistakeType;
  note: string;
  revisit_on?: string | null;
};
export type ExamEventData = { key: string; date: string; source_url?: string | null };

export function wordCount(text: string): number {
  return text.split(/\s+/).filter(Boolean).length;
}

/** Minutes for an answer: marks x 0.72 (180 min / 250 marks). */
export function timeBudget(marks: number): number {
  return Math.round(marks * 72) / 100;
}

/** "07:05" for 425 seconds; hours roll into minutes. */
export function formatClock(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
}

/** "184 days", "Today", "Tomorrow", "Done". */
export function daysLabel(days: number): string {
  if (days < 0) return "Done";
  if (days === 0) return "Today";
  if (days === 1) return "Tomorrow";
  return `${days} days`;
}

/** Heat chip colour by PYQ count. */
export function heatClass(count: number): string {
  if (count >= 5) return "bg-danger text-white";
  if (count >= 3) return "bg-warning text-white";
  if (count >= 1) return "bg-accent-soft text-accent";
  return "bg-background text-muted";
}

/** Mocks: net = m x correct - (m/3) x wrong (m = 2 GS, 2.5 CSAT), 2 decimals. */
export function mockNet(paper: "GS" | "CSAT", correct: number, wrong: number): number {
  const m = paper === "GS" ? 2 : 2.5;
  return Math.round((m * correct - (m / 3) * wrong) * 100) / 100;
}

/** SVG polyline points for values scaled into width x height (top = max). */
export function linePoints(values: number[], width: number, height: number, min: number, max: number): string {
  if (values.length === 0) return "";
  const span = max - min || 1;
  const step = values.length > 1 ? width / (values.length - 1) : 0;
  return values
    .map((v, i) => {
      const x = values.length > 1 ? i * step : width / 2;
      const y = height - ((v - min) / span) * height;
      return `${Math.round(x * 10) / 10},${Math.round(y * 10) / 10}`;
    })
    .join(" ");
}

/** Whole-number percentage shares that add up to 100 (largest remainder). */
export function shares(counts: number[]): number[] {
  const total = counts.reduce((a, b) => a + b, 0);
  if (total === 0) return counts.map(() => 0);
  const raw = counts.map((c) => (100 * c) / total);
  const floor = raw.map(Math.floor);
  let left = 100 - floor.reduce((a, b) => a + b, 0);
  const order = raw.map((r, i) => [r - Math.floor(r), i] as const).sort((a, b) => b[0] - a[0] || a[1] - b[1]);
  for (const [, i] of order) {
    if (left <= 0) break;
    floor[i] += 1;
    left -= 1;
  }
  return floor;
}

/** Today's date in India as YYYY-MM-DD. */
export function todayIndia(now: Date = new Date()): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata" }).format(now);
}

export function addDays(iso: string, days: number): string {
  const d = new Date(`${iso}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}
