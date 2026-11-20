/** Pure helpers for the Newspaper screen (no React, no network). */

export const NEWS_FEEDS = [
  { id: "pib", label: "Press Information Bureau (English)" },
  { id: "the_hindu_national", label: "The Hindu: National" },
  { id: "pib_features", label: "PIB Features (explainers)" },
  { id: "the_hindu_editorial", label: "The Hindu: Editorial" },
  { id: "the_hindu_lead", label: "The Hindu: Lead (op-ed)" },
  { id: "ie_explained", label: "Indian Express: Explained" },
  { id: "the_hindu_ap", label: "The Hindu: Andhra Pradesh" },
  { id: "rbi", label: "RBI press releases" },
  { id: "pib_hindi", label: "Press Information Bureau (Hindi)" },
] as const;
export type NewsFeedId = (typeof NEWS_FEEDS)[number]["id"];
/** The API accepts at most this many feeds per fetch. */
export const MAX_FEEDS = 8;

/** Toggle a feed, refusing to add a ninth one. */
export function toggleFeed(chosen: NewsFeedId[], id: NewsFeedId): NewsFeedId[] {
  if (chosen.includes(id)) return chosen.filter((f) => f !== id);
  return chosen.length >= MAX_FEEDS ? chosen : [...chosen, id];
}

export function feedLabel(id: string): string {
  return NEWS_FEEDS.find((f) => f.id === id)?.label ?? id;
}

export const GS_PAPERS = ["GS1", "GS2", "GS3", "GS4", "Essay", "Prelims"] as const;
export type GsPaper = (typeof GS_PAPERS)[number];
/** Chip filter: a GS paper, "all", or articles not analysed yet. */
export type PaperFilter = GsPaper | "all" | "unanalysed";

export type ArticleData = {
  source: string;
  url: string;
  published_at: string | null;
  summary: string;
  gs_papers: GsPaper[];
  upsc_relevance: "high" | "medium" | "low" | null;
  upsc_question: string;
  key_terms: string[];
  analysis_status: "none" | "done" | "needs_ai";
};

type Item = { id: number; data: Record<string, unknown> };
type Group<A extends Item> = { source: string; label: string; articles: A[] };

function strings(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((v): v is string => typeof v === "string") : [];
}

/** Read an article's data defensively (records can be edited through the generic API). */
export function articleData(data: Record<string, unknown>): ArticleData {
  const text = (v: unknown) => (typeof v === "string" ? v : "");
  const relevance = data.upsc_relevance;
  const status = data.analysis_status;
  return {
    source: text(data.source),
    url: text(data.url),
    published_at: typeof data.published_at === "string" ? data.published_at : null,
    summary: text(data.summary),
    gs_papers: strings(data.gs_papers).filter((p): p is GsPaper => (GS_PAPERS as readonly string[]).includes(p)),
    upsc_relevance: relevance === "high" || relevance === "medium" || relevance === "low" ? relevance : null,
    upsc_question: text(data.upsc_question),
    key_terms: strings(data.key_terms),
    analysis_status: status === "done" || status === "needs_ai" ? status : "none",
  };
}

export function matchesFilter(data: ArticleData, filter: PaperFilter): boolean {
  if (filter === "all") return true;
  if (filter === "unanalysed") return data.analysis_status !== "done";
  return data.gs_papers.includes(filter);
}

/** Keep only matching articles; groups left empty are dropped. */
export function filterGroups<A extends Item>(groups: Group<A>[], filter: PaperFilter): Group<A>[] {
  return groups
    .map((g) => ({ ...g, articles: g.articles.filter((a) => matchesFilter(articleData(a.data), filter)) }))
    .filter((g) => g.articles.length > 0);
}

/** How many articles each chip would show. */
export function filterCounts<A extends Item>(groups: Group<A>[]): Record<PaperFilter, number> {
  const all = groups.flatMap((g) => g.articles.map((a) => articleData(a.data)));
  const counts = { all: all.length, unanalysed: 0 } as Record<PaperFilter, number>;
  for (const paper of GS_PAPERS) counts[paper] = 0;
  for (const data of all) {
    if (data.analysis_status !== "done") counts.unanalysed += 1;
    for (const paper of data.gs_papers) counts[paper] += 1;
  }
  return counts;
}

type FeedResult = { label: string; saved: number; skipped: number; error: string | null };

/** "Saved 3 new articles (1 already saved)." plus one line per failed feed. */
export function fetchSummary(result: { saved: number; skipped: number; feeds: FeedResult[] }): string[] {
  const noun = result.saved === 1 ? "article" : "articles";
  const head =
    `Saved ${result.saved} new ${noun}` + (result.skipped ? ` (${result.skipped} already saved).` : ".");
  return [head, ...result.feeds.filter((f) => f.error).map((f) => `${f.label}: ${f.error}`)];
}

/** Only http(s) links are rendered as links. */
export function safeUrl(url: string): string | null {
  return /^https?:\/\//i.test(url) ? url : null;
}

/** "2026-11-20T04:30:00+00:00" -> "20 Nov, 10:00 am" in India time. */
export function publishedLabel(iso: string | null): string {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    hour: "numeric",
    minute: "2-digit",
    timeZone: "Asia/Kolkata",
  });
}

// Current-affairs notes (ca_note) and the monthly compilation

export type NoteData = {
  article_id: number | null;
  date: string;
  source: string;
  source_url: string | null;
  node_codes: string[];
  gs_papers: GsPaper[];
  points: string[];
  data_point: string;
  probable_question: string;
  include_in_monthly: boolean;
  made_by: "ai" | "rule_based";
};

/** Read a note's data defensively (records can be edited through the generic API). */
export function noteData(data: Record<string, unknown>): NoteData {
  const text = (v: unknown) => (typeof v === "string" ? v : "");
  return {
    article_id: typeof data.article_id === "number" ? data.article_id : null,
    date: text(data.date),
    source: text(data.source),
    source_url: typeof data.source_url === "string" ? safeUrl(data.source_url) : null,
    node_codes: strings(data.node_codes),
    gs_papers: strings(data.gs_papers).filter((p): p is GsPaper => (GS_PAPERS as readonly string[]).includes(p)),
    points: strings(data.points),
    data_point: text(data.data_point),
    probable_question: text(data.probable_question),
    include_in_monthly: data.include_in_monthly !== false,
    made_by: data.made_by === "ai" ? "ai" : "rule_based",
  };
}

/** "2026-11" for a date in India time. */
export function monthOf(now: Date): string {
  const parts = new Intl.DateTimeFormat("en-CA", { year: "numeric", month: "2-digit", timeZone: "Asia/Kolkata" })
    .formatToParts(now)
    .reduce<Record<string, string>>((acc, p) => ({ ...acc, [p.type]: p.value }), {});
  return `${parts.year}-${parts.month}`;
}

/** "2026-11" -> "November 2026"; anything else is returned unchanged. */
export function monthLabel(month: string): string {
  const match = /^(\d{4})-(0[1-9]|1[0-2])$/.exec(month);
  if (!match) return month;
  const date = new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, 1));
  return date.toLocaleString("en-IN", { month: "long", year: "numeric", timeZone: "UTC" });
}

/** 0.333 -> "33%". */
export function percent(share: number): string {
  return `${Math.round(share * 100)}%`;
}

/** "2.33 notes per news day", or a hint when nothing was fetched. */
export function coverageLabel(coverage: number | null): string {
  if (coverage === null) return "No news fetched this month";
  return `${coverage} ${coverage === 1 ? "note" : "notes"} per news day`;
}

export function nodeLabel(code: string): string {
  return code || "Not tagged to a syllabus node";
}

/** Notes newest first (date, then id). */
export function sortNotes<A extends Item>(notes: A[]): A[] {
  return [...notes].sort((a, b) => {
    const da = noteData(a.data).date;
    const db = noteData(b.data).date;
    return da === db ? b.id - a.id : da < db ? 1 : -1;
  });
}
