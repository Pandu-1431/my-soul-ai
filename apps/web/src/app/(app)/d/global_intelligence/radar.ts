/** Pure helpers for the Global Intelligence screen (no React, no network). */

export const RADAR_FEEDS = [
  { id: "bbc_world", label: "BBC World" },
  { id: "arxiv_ai", label: "arXiv cs.AI" },
  { id: "arxiv_cy", label: "arXiv cs.CY (computers & society)" },
  { id: "pib", label: "PIB (English)" },
  { id: "the_hindu_intl", label: "The Hindu: International" },
  { id: "techcrunch", label: "TechCrunch" },
  { id: "mit_tr", label: "MIT Technology Review" },
] as const;

export const JSON_SOURCES = [
  { id: "hn", label: "Hacker News" },
  { id: "gh", label: "GitHub (new repos)" },
  { id: "hf_papers", label: "Hugging Face papers" },
] as const;
export type JsonSourceId = (typeof JSON_SOURCES)[number]["id"];
export type RadarFeedId = (typeof RADAR_FEEDS)[number]["id"];

export const MAX_KEYWORDS = 10;
export const MAX_KEYWORD_LENGTH = 60;

export type TopicData = { keywords: string[]; feeds: RadarFeedId[]; last_scanned_at: string | null };
export type BriefSource = { title: string; url: string; origin: string };
export type BriefData = { topic_id: number; sources: BriefSource[]; ai_generated: boolean; matched_headlines: number };

/**
 * "AI, quantum computing, ai" -> ["AI", "quantum computing"]: split on commas or new lines,
 * collapse spaces, drop case-insensitive repeats. Mirrors the API's own checks.
 */
export function parseKeywords(text: string): { keywords: string[]; error: string } {
  const keywords: string[] = [];
  const seen = new Set<string>();
  for (const raw of text.split(/[,\n]/)) {
    const word = raw.trim().split(/\s+/).join(" ");
    if (!word) continue;
    if (word.length > MAX_KEYWORD_LENGTH) return { keywords: [], error: `Keep each keyword under ${MAX_KEYWORD_LENGTH + 1} characters.` };
    if (!/[\p{L}\p{N}]/u.test(word)) return { keywords: [], error: `"${word}" needs a letter or digit.` };
    if (!seen.has(word.toLowerCase())) {
      seen.add(word.toLowerCase());
      keywords.push(word);
    }
  }
  if (keywords.length === 0) return { keywords, error: "Add at least one keyword." };
  if (keywords.length > MAX_KEYWORDS) return { keywords: [], error: `At most ${MAX_KEYWORDS} keywords (you have ${keywords.length}).` };
  return { keywords, error: "" };
}

function strings(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((v): v is string => typeof v === "string") : [];
}

export function topicData(data: Record<string, unknown>): TopicData {
  const ids: string[] = RADAR_FEEDS.map((f) => f.id);
  return {
    keywords: strings(data.keywords),
    feeds: strings(data.feeds).filter((f): f is RadarFeedId => ids.includes(f)),
    last_scanned_at: typeof data.last_scanned_at === "string" ? data.last_scanned_at : null,
  };
}

export function briefData(data: Record<string, unknown>): BriefData {
  const sources = Array.isArray(data.sources) ? data.sources : [];
  return {
    topic_id: typeof data.topic_id === "number" ? data.topic_id : 0,
    sources: sources.flatMap((s: unknown) => {
      if (!s || typeof s !== "object") return [];
      const r = s as Record<string, unknown>;
      if (typeof r.title !== "string") return [];
      return [{ title: r.title, url: typeof r.url === "string" ? r.url : "", origin: typeof r.origin === "string" ? r.origin : "" }];
    }),
    ai_generated: data.ai_generated === true,
    matched_headlines: typeof data.matched_headlines === "number" ? data.matched_headlines : 0,
  };
}

/** Feed keys become their names; research providers (e.g. "Wikipedia") stay as they are. */
export function originLabel(origin: string): string {
  return RADAR_FEEDS.find((f) => f.id === origin)?.label ?? JSON_SOURCES.find((f) => f.id === origin)?.label ?? origin;
}

/** Briefs of one topic (or all when topicId is null), newest first by id. */
export function briefsFor<B extends { id: number; data: Record<string, unknown> }>(briefs: B[], topicId: number | null): B[] {
  return briefs.filter((b) => topicId === null || briefData(b.data).topic_id === topicId).sort((a, b) => b.id - a.id);
}

export function safeUrl(url: string): string | null {
  return /^https?:\/\//i.test(url) ? url : null;
}
