import { describe, expect, it } from "vitest";

import { brier, hnScore, likelihoodWord, parseProbability, staleText } from "./intel";

describe("intel helpers", () => {
  it("scores the spec's HN example", () => {
    expect(hnScore(250, 120, 12)).toBeCloseTo(2.433, 3);
  });
  it("computes the spec's Brier example", () => {
    expect(brier([[0.8, 1], [0.3, 0], [0.6, 0]])).toBeCloseTo(0.1633, 4);
    expect(brier([])).toBeNull();
  });
  it("maps probabilities to ICD 203 words", () => {
    expect([0.03, 0.1, 0.3, 0.5, 0.7, 0.9, 0.97].map(likelihoodWord)).toEqual([
      "almost no chance", "very unlikely", "unlikely", "roughly even", "likely", "very likely", "almost certain",
    ]);
  });
  it("parses probabilities and rejects certainty", () => {
    expect(parseProbability("70%")).toBe(0.7);
    expect(parseProbability("0")).toBeNull();
    expect(parseProbability("100")).toBeNull();
    expect(parseProbability("x")).toBeNull();
  });
  it("labels stale blips after 90 days", () => {
    expect(staleText(90)).toBe("reviewed 90 days ago");
    expect(staleText(91)).toMatch(/^stale/);
  });
});
