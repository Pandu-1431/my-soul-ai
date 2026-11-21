import { describe, expect, it } from "vitest";

import {
  articleData,
  coverageLabel,
  feedLabel,
  fetchSummary,
  filterCounts,
  filterGroups,
  monthLabel,
  monthOf,
  NEWS_FEEDS,
  nodeLabel,
  noteData,
  percent,
  publishedLabel,
  safeUrl,
  sortNotes,
  toggleFeed,
} from "./news";

const art = (id: number, data: Record<string, unknown>) => ({ id, data: { source: "pib", url: `https://x/${id}`, ...data } });

const groups = [
  {
    source: "pib",
    label: "PIB",
    articles: [
      art(1, { gs_papers: ["GS2", "GS3"], analysis_status: "done" }),
      art(2, { gs_papers: [], analysis_status: "needs_ai" }),
    ],
  },
  { source: "the_hindu_national", label: "Hindu", articles: [art(3, { gs_papers: ["GS3"], analysis_status: "done" }), art(4, {})] },
];

describe("articleData", () => {
  it("fills defaults and drops unknown values", () => {
    const data = articleData({ source: "pib", url: "https://a", gs_papers: ["GS9", "GS1", 3], upsc_relevance: "huge", key_terms: "x" });
    expect(data.gs_papers).toEqual(["GS1"]);
    expect(data.upsc_relevance).toBeNull();
    expect(data.key_terms).toEqual([]);
    expect(data.analysis_status).toBe("none");
    expect(data.published_at).toBeNull();
  });
});

describe("filterGroups", () => {
  it("keeps only matching articles and drops empty groups", () => {
    expect(filterGroups(groups, "GS2").map((g) => [g.source, g.articles.map((a) => a.id)])).toEqual([["pib", [1]]]);
    expect(filterGroups(groups, "GS3").map((g) => g.articles.map((a) => a.id))).toEqual([[1], [3]]);
    expect(filterGroups(groups, "unanalysed").map((g) => g.articles.map((a) => a.id))).toEqual([[2], [4]]);
    expect(filterGroups(groups, "Essay")).toEqual([]);
    expect(filterGroups(groups, "all")).toHaveLength(2);
  });

  it("counts every chip", () => {
    expect(filterCounts(groups)).toEqual({ all: 4, unanalysed: 2, GS1: 0, GS2: 1, GS3: 2, GS4: 0, Essay: 0, Prelims: 0 });
    expect(filterCounts([]).all).toBe(0);
  });
});

describe("fetchSummary", () => {
  it("reports saved, skipped and failed feeds", () => {
    expect(
      fetchSummary({
        saved: 1,
        skipped: 2,
        feeds: [
          { label: "PIB", saved: 1, skipped: 2, error: null },
          { label: "Hindu", saved: 0, skipped: 0, error: "feed could not be reached" },
        ],
      }),
    ).toEqual(["Saved 1 new article (2 already saved).", "Hindu: feed could not be reached"]);
    expect(fetchSummary({ saved: 0, skipped: 0, feeds: [] })).toEqual(["Saved 0 new articles."]);
  });
});

describe("links and dates", () => {
  it("only allows http(s) links", () => {
    expect(safeUrl("https://pib.gov.in/x")).toBe("https://pib.gov.in/x");
    expect(safeUrl("javascript:alert(1)")).toBeNull();
    expect(safeUrl("")).toBeNull();
  });

  it("shows India time", () => {
    const label = publishedLabel("2026-11-20T04:30:00+00:00");
    expect(label).toContain("20 Nov");
    expect(label).toMatch(/10:00/);
    expect(publishedLabel(null)).toBe("");
    expect(publishedLabel("nonsense")).toBe("");
  });
});

describe("feeds", () => {
  it("lists nine feeds and caps a fetch at eight", () => {
    const all = NEWS_FEEDS.map((f) => f.id);
    expect(all).toHaveLength(9);
    const eight = all.slice(0, 8);
    expect(toggleFeed(eight, all[8])).toEqual(eight);
    expect(toggleFeed(eight, "rbi")).toHaveLength(7);
    expect(toggleFeed([], "rbi")).toEqual(["rbi"]);
    expect(feedLabel("ie_explained")).toBe("Indian Express: Explained");
    expect(feedLabel("other")).toBe("other");
  });
});

describe("notes", () => {
  it("reads note data defensively", () => {
    const data = noteData({ date: "2026-11-20", gs_papers: ["GS2", "GS9"], points: ["a", 1], source_url: "javascript:x" });
    expect(data.gs_papers).toEqual(["GS2"]);
    expect(data.points).toEqual(["a"]);
    expect(data.source_url).toBeNull();
    expect(data.include_in_monthly).toBe(true);
    expect(data.made_by).toBe("rule_based");
    expect(noteData({ include_in_monthly: false, made_by: "ai" })).toMatchObject({ include_in_monthly: false, made_by: "ai" });
  });

  it("sorts newest first", () => {
    const notes = [
      { id: 1, data: { date: "2026-11-01" } },
      { id: 2, data: { date: "2026-11-03" } },
      { id: 3, data: { date: "2026-11-01" } },
    ];
    expect(sortNotes(notes).map((n) => n.id)).toEqual([2, 3, 1]);
  });

  it("formats months, shares and coverage", () => {
    expect(monthOf(new Date("2026-11-30T19:00:00Z"))).toBe("2026-12"); // 00:30 IST on 1 Dec
    expect(monthOf(new Date("2026-11-20T04:30:00Z"))).toBe("2026-11");
    expect(monthLabel("2026-11")).toBe("November 2026");
    expect(monthLabel("bad")).toBe("bad");
    expect(percent(0.75)).toBe("75%");
    expect(percent(1 / 3)).toBe("33%");
    expect(coverageLabel(2.33)).toBe("2.33 notes per news day");
    expect(coverageLabel(1)).toBe("1 note per news day");
    expect(coverageLabel(null)).toBe("No news fetched this month");
    expect(nodeLabel("")).toBe("Not tagged to a syllabus node");
    expect(nodeLabel("GS2.3.1")).toBe("GS2.3.1");
  });
});
