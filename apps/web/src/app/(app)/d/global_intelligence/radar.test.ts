import { describe, expect, it } from "vitest";

import { briefData, briefsFor, originLabel, parseKeywords, safeUrl, topicData } from "./radar";

describe("parseKeywords", () => {
  it("splits, tidies and removes repeats", () => {
    expect(parseKeywords(" AI, quantum   computing\nai ,, ")).toEqual({ keywords: ["AI", "quantum computing"], error: "" });
    expect(parseKeywords("भारत, C++").keywords).toEqual(["भारत", "C++"]);
  });

  it("rejects empty, too many, too long and symbol-only keywords", () => {
    expect(parseKeywords(" , ").error).toBe("Add at least one keyword.");
    const eleven = Array.from({ length: 11 }, (_, i) => `k${i}`).join(",");
    expect(parseKeywords(eleven).error).toBe("At most 10 keywords (you have 11).");
    expect(parseKeywords(Array.from({ length: 10 }, (_, i) => `k${i}`).join(",")).keywords).toHaveLength(10);
    expect(parseKeywords("x".repeat(61)).error).toMatch(/under 61/);
    expect(parseKeywords("x".repeat(60)).keywords).toHaveLength(1);
    expect(parseKeywords("AI, !!!").error).toBe('"!!!" needs a letter or digit.');
  });
});

describe("record readers", () => {
  it("reads topics defensively", () => {
    expect(topicData({ keywords: ["AI", 4], feeds: ["bbc_world", "pib_hindi"] })).toEqual({
      keywords: ["AI"],
      feeds: ["bbc_world"],
      last_scanned_at: null,
    });
  });

  it("reads briefs defensively", () => {
    const data = briefData({ topic_id: 7, sources: [{ title: "A", url: "https://a" }, { url: "x" }, null], ai_generated: "yes" });
    expect(data).toEqual({ topic_id: 7, sources: [{ title: "A", url: "https://a", origin: "" }], ai_generated: false, matched_headlines: 0 });
  });

  it("filters briefs by topic, newest first", () => {
    const briefs = [
      { id: 1, data: { topic_id: 5 } },
      { id: 3, data: { topic_id: 6 } },
      { id: 2, data: { topic_id: 5 } },
    ];
    expect(briefsFor(briefs, 5).map((b) => b.id)).toEqual([2, 1]);
    expect(briefsFor(briefs, null).map((b) => b.id)).toEqual([3, 2, 1]);
    expect(briefsFor(briefs, 9)).toEqual([]);
  });

  it("labels origins and guards links", () => {
    expect(originLabel("arxiv_ai")).toBe("arXiv cs.AI");
    expect(originLabel("Wikipedia")).toBe("Wikipedia");
    expect(safeUrl("data:text/html,x")).toBeNull();
    expect(safeUrl("https://bbc.co.uk/1")).toBe("https://bbc.co.uk/1");
  });
});
