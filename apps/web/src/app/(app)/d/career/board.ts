/** Pure helpers for the career workspace (mirrors app/depts/career). */

export const STAGES = ["wishlist", "applied", "interview", "offer", "rejected"] as const;
export type Stage = (typeof STAGES)[number];

export const STAGE_LABELS: Record<Stage, string> = {
  wishlist: "Wishlist",
  applied: "Applied",
  interview: "Interview",
  offer: "Offer",
  rejected: "Rejected",
};

export const SECTIONS = ["summary", "experience", "education", "skills", "projects", "achievements"] as const;
export type Section = (typeof SECTIONS)[number];

export type ApplicationData = {
  company: string;
  role: string;
  stage: Stage;
  applied_on?: string | null;
  link?: string | null;
};

export type ResumeSectionData = { section: Section; order: number };

export type InterviewNoteData = { role: string; question: string; answer_notes: string };

export type Pipeline = {
  counts: Record<Stage, number>;
  total: number;
  applied_or_later: number;
  responses: number;
  response_rate: number | null;
};

export type PracticeReply = {
  mode: "question" | "feedback";
  question: string;
  feedback: string | null;
  ai_connected: boolean;
  notice: string | null;
};

/** Group records by stage, keeping every stage (possibly empty) in board order. */
export function groupByStage<T extends { data: { stage: string } }>(items: T[]): Record<Stage, T[]> {
  const groups = Object.fromEntries(STAGES.map((s) => [s, [] as T[]])) as Record<Stage, T[]>;
  for (const item of items) {
    if ((STAGES as readonly string[]).includes(item.data.stage)) groups[item.data.stage as Stage].push(item);
  }
  return groups;
}

/** 0.6 -> "60%", 0.6667 -> "66.7%", null -> "—". */
export function formatRate(rate: number | null): string {
  if (rate === null) return "—";
  const percent = Math.round(rate * 1000) / 10;
  return `${percent}%`;
}

/** Same rule as the API: only https:// links with a host. */
export function isHttpsUrl(value: string): boolean {
  try {
    const url = new URL(value);
    return url.protocol === "https:" && url.hostname !== "" && !url.username && !url.password;
  } catch {
    return false;
  }
}

/** Moving out of the wishlist without a date records today as the applied date. */
export function stageChange(
  current: ApplicationData,
  stage: Stage,
  today: string,
): Partial<ApplicationData> {
  if (current.stage === "wishlist" && stage !== "wishlist" && !current.applied_on) {
    return { stage, applied_on: today };
  }
  return { stage };
}

/** Today's date in India as YYYY-MM-DD. */
export function todayIndia(now: Date = new Date()): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata" }).format(now);
}
