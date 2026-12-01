import { describe, expect, it } from "vitest";

import { blankDimension, blankQuote, budgetLine, EMPTY_PLAN, fromPlanData, toPlanData } from "./essays-lib";

describe("toPlanData", () => {
  it("drops blank dimensions and quotes and trims text", () => {
    const data = toPlanData({
      ...EMPTY_PLAN,
      thesis: "  My thesis  ",
      dimensions: [
        { kind: "social", point: " A point ", example: "" },
        blankDimension(),
        { kind: "legal", point: "", example: "Only an example" },
      ],
      quotes: [blankQuote(), { text: " Q ", author: "A", source: "S", verified: true }],
    });
    expect(data.thesis).toBe("My thesis");
    expect(data.dimensions.map((d) => d.kind)).toEqual(["social", "legal"]);
    expect(data.dimensions[0].point).toBe("A point");
    expect(data.quotes).toHaveLength(1);
  });

  it("never sends a quote as verified without an author and a source", () => {
    const data = toPlanData({
      ...EMPTY_PLAN,
      quotes: [
        { text: "q1", author: "", source: "S", verified: true },
        { text: "q2", author: "A", source: " ", verified: true },
        { text: "q3", author: "A", source: "S", verified: true },
      ],
    });
    expect(data.quotes.map((q) => q.verified)).toEqual([false, false, true]);
  });
});

describe("fromPlanData", () => {
  it("fills missing fields and copies rows", () => {
    const loaded = fromPlanData({ topic: "T", dimensions: [{ kind: "ethical", point: "p", example: "e" }] });
    expect(loaded.thesis).toBe("");
    expect(loaded.quotes).toEqual([]);
    expect(loaded.dimensions[0]).toEqual({ kind: "ethical", point: "p", example: "e" });
  });
});

describe("budgetLine", () => {
  it("lists each section with its words", () => {
    expect(budgetLine([{ name: "Introduction", words: 110 }, { name: "Social", words: 220 }])).toBe("Introduction 110 · Social 220");
  });
});
