/** Pure helpers for the Newspaper screen (no React, no network). */

export const NEWS_FEEDS = [
  { id: "pib", label: "Press Information Bureau (English)" },
  { id: "the_hindu_national", label: "The Hindu: National" },
  { id: "pib_hindi", label: "Press Information Bureau (Hindi)" },
] as const;
export type NewsFeedId = (typeof NEWS_FEEDS)[number]["id"];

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
