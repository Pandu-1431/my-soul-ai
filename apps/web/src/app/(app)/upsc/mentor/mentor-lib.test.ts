import { describe, expect, it } from "vitest";

import { answeredCount, emptyChoices, levelFor, masteryChange, masteryLabel, optionLetter, progressToNext, setChoice } from "./mentor-lib";

describe("mentor helpers", () => {
  it("uses the API's level thresholds (worked example: mean 0.248 is beginner)", () => {
    expect(levelFor(0.248)).toBe("beginner");
    expect(levelFor(0.4)).toBe("intermediate");
    expect(levelFor(0.745)).toBe("intermediate");
    expect(levelFor(0.75)).toBe("advanced");
    expect(levelFor(0.79)).toBe("advanced");
  });

  it("shows progress to the next level", () => {
    expect(progressToNext(0.2)).toEqual({ next: "intermediate", pct: 50 });
    expect(progressToNext(0.575)).toEqual({ next: "advanced", pct: 50 });
    expect(progressToNext(0.9)).toEqual({ next: null, pct: 100 });
    expect(progressToNext(0)).toEqual({ next: "intermediate", pct: 0 });
  });

  it("formats mastery and its change", () => {
    expect(masteryLabel(0.504)).toBe("50%");
    expect(masteryLabel(null)).toBe("—");
    expect(masteryChange(null, 0.3)).toBe("new: 30%");
    expect(masteryChange(0.6, 0.72)).toBe("+12 pts");
    expect(masteryChange(0.72, 0.504)).toBe("−22 pts");
    expect(masteryChange(0.5, null)).toBe("—");
  });

  it("tracks MCQ choices immutably", () => {
    const start = emptyChoices(3);
    const next = setChoice(start, 1, 2);
    expect(start).toEqual([null, null, null]);
    expect(next).toEqual([null, 2, null]);
    expect(answeredCount(next)).toBe(1);
    expect(optionLetter(0)).toBe("A");
    expect(optionLetter(3)).toBe("D");
  });
});
