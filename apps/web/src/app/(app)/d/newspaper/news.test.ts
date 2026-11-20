import { describe, expect, it } from "vitest";

import { articleData, fetchSummary, filterCounts, filterGroups, publishedLabel, safeUrl } from "./news";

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
