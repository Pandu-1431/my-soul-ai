export const DIMENSION_KINDS = [
  "political",
  "economic",
  "social",
  "technological",
  "legal",
  "environmental",
  "ethical",
  "international",
  "administrative",
  "other",
] as const;
export type DimensionKind = (typeof DIMENSION_KINDS)[number];

export type Dimension = { kind: DimensionKind; point: string; example: string };
export type Quote = { text: string; author: string; source: string; verified: boolean };

/** What the API stores for an essay plan (the review fields are written by the server). */
export type PlanData = {
  topic: string;
  source: string;
  pyq_id?: number | null;
  thesis: string;
  dimensions: Dimension[];
  counterview: string;
  anecdote_intro: string;
  quotes: Quote[];
  conclusion: string;
  score?: number | null;
  ai_feedback?: string | null;
  reviewed_with?: string | null;
};

export const EMPTY_PLAN: PlanData = {
  topic: "",
  source: "",
  pyq_id: null,
  thesis: "",
  dimensions: [],
  counterview: "",
  anecdote_intro: "",
  quotes: [],
  conclusion: "",
};

export const blankDimension = (kind: DimensionKind = "other"): Dimension => ({ kind, point: "", example: "" });
export const blankQuote = (): Quote => ({ text: "", author: "", source: "", verified: false });

/** Blank rows are dropped. A quote can only be "verified" with an author and a source. */
export function toPlanData(plan: PlanData): PlanData {
  return {
    topic: plan.topic.trim(),
    source: plan.source.trim(),
    pyq_id: plan.pyq_id ?? null,
    thesis: plan.thesis.trim(),
    dimensions: plan.dimensions
      .filter((d) => d.point.trim() || d.example.trim())
      .map((d) => ({ kind: d.kind, point: d.point.trim(), example: d.example.trim() })),
    counterview: plan.counterview.trim(),
    anecdote_intro: plan.anecdote_intro.trim(),
    quotes: plan.quotes
      .filter((q) => q.text.trim())
      .map((q) => {
        const author = q.author.trim();
        const source = q.source.trim();
        return { text: q.text.trim(), author, source, verified: q.verified && author !== "" && source !== "" };
      }),
    conclusion: plan.conclusion.trim(),
  };
}

export function fromPlanData(data: Partial<PlanData>): PlanData {
  return {
    ...EMPTY_PLAN,
    ...data,
    dimensions: (data.dimensions ?? []).map((d) => ({ ...d })),
    quotes: (data.quotes ?? []).map((q) => ({ ...q })),
  };
}

/** Section words as "Introduction 110 · Economic 220 ...". */
export function budgetLine(sections: { name: string; words: number }[]): string {
  return sections.map((s) => `${s.name} ${s.words}`).join(" · ");
}
