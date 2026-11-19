import { describe, expect, it } from "vitest";

import { intervalLabel, sm2 } from "./review";

describe("sm2", () => {
  it("follows the hand-worked sequence used by the API tests", () => {
    // [quality, repetitions, interval, ease] from a new card (0, 0, 2.5)
    const steps: [number, number, number, number][] = [
      [5, 1, 1, 2.6],
      [5, 2, 6, 2.7],
      [4, 3, 16, 2.7], // round(6 * 2.7 = 16.2)
      [3, 4, 43, 2.56], // round(16 * 2.7 = 43.2); ease - 0.14
      [2, 0, 1, 2.24], // failure resets; ease - 0.32
      [5, 1, 1, 2.34],
    ];
    let card = { repetitions: 0, interval_days: 0, ease: 2.5 };
    for (const [quality, reps, interval, ease] of steps) {
      card = sm2(quality, card);
      expect([card.repetitions, card.interval_days]).toEqual([reps, interval]);
      expect(card.ease).toBeCloseTo(ease, 6);
    }
  });

  it("rounds half up and floors ease at 1.3", () => {
    expect(sm2(5, { repetitions: 2, interval_days: 5, ease: 2.5 }).interval_days).toBe(13); // 12.5
    expect(sm2(0, { repetitions: 7, interval_days: 100, ease: 1.3 })).toEqual({
      repetitions: 0,
      interval_days: 1,
      ease: 1.3,
    });
  });

  it.each([-1, 6, 2.5])("rejects quality %s", (q) => {
    expect(() => sm2(q, { repetitions: 0, interval_days: 0, ease: 2.5 })).toThrow("0-5");
  });
});

describe("intervalLabel", () => {
  it.each([
    [1, "1 day"],
    [6, "6 days"],
    [13, "13 days"],
    [16, "2 wk"],
    [43, "6 wk"],
    [400, "13 mo"],
  ])("%s -> %s", (days, label) => {
    expect(intervalLabel(days)).toBe(label);
  });
});
