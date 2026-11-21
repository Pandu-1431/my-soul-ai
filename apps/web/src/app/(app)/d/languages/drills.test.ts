import { describe, expect, it } from "vitest";

import { clock, fillersPer100, requiredPace, wordCount, wpm } from "./drills";

describe("drill measures", () => {
  it("matches the spec's speaking example", () => {
    expect(wpm(312, 150)).toBeCloseTo(124.8);
    expect(fillersPer100(9, 312)).toBeCloseTo(2.88, 2);
    expect(fillersPer100(1, 0)).toBeNull();
  });
  it("flags the spec's slow writing example", () => {
    const required = requiredPace(250);
    expect(required).toBeCloseTo(22.727, 3);
    expect(230 / 11).toBeLessThan(required ?? 0);
    expect(requiredPace(150)).toBeCloseTo(21.43, 2);
    expect(requiredPace(1000)).toBeNull();
    expect(requiredPace(1000, 90)).toBeCloseTo(11.11, 2);
  });
  it("counts words including Hindi", () => {
    expect(wordCount("  उसका संकल्प  दृढ़ है ")).toBe(4);
  });
  it("formats the timer", () => {
    expect(clock(425)).toBe("07:05");
  });
});
