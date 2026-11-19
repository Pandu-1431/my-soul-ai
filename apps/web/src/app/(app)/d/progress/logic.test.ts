import { describe, expect, it } from "vitest";

import { barHeights, formatMinutes, type GoalSummary, num, paceText, parseAmount, weekday } from "./logic";

describe("barHeights", () => {
  it("scales to the busiest day", () => {
    expect(barHeights([30, 0, 0, 0, 0, 0, 65])).toEqual([46, 0, 0, 0, 0, 0, 100]);
    expect(barHeights([10, 20, 40])).toEqual([25, 50, 100]);
  });

  it("is all zero with no study", () => {
    expect(barHeights([0, 0, 0])).toEqual([0, 0, 0]);
    expect(barHeights([])).toEqual([]);
  });
});

describe("formatMinutes", () => {
  it("formats hours and minutes", () => {
    expect(formatMinutes(0)).toBe("0m");
    expect(formatMinutes(45)).toBe("45m");
    expect(formatMinutes(60)).toBe("1h");
    expect(formatMinutes(95)).toBe("1h 35m");
    expect(formatMinutes(720)).toBe("12h");
  });
});

describe("weekday", () => {
  it("names the calendar day", () => {
    expect(weekday("2026-11-19")).toBe("Thu");
    expect(weekday("2026-11-16")).toBe("Mon");
    expect(weekday("2024-02-29")).toBe("Thu");
  });
});

describe("num", () => {
  it("drops float noise", () => {
    expect(num(12)).toBe("12");
    expect(num(7.5)).toBe("7.5");
    expect(num(50 / 6)).toBe("8.33");
    expect(num(0.1 + 0.2)).toBe("0.3");
  });
});

describe("paceText", () => {
  const goal: GoalSummary = {
    id: 1,
    title: "Pages",
    unit: "pages",
    target: 100,
    total: 40,
    percent: 40,
    display_percent: 40,
    remaining: 60,
    complete: false,
    checkins: 2,
    start: "2026-11-10",
    deadline: "2026-11-19",
    days_left: 6,
    required_per_day: 10,
    expected_by_today: 50,
    on_track: false,
  };

  it("describes the pace needed", () => {
    expect(paceText(goal)).toBe("Need 10 pages/day for 6 days (to 2026-11-19)");
    expect(paceText({ ...goal, days_left: 1, required_per_day: 60 })).toBe("Need 60 pages/day for 1 day (to 2026-11-19)");
  });

  it("handles passed deadlines, no deadline and finished goals", () => {
    expect(paceText({ ...goal, days_left: 0, required_per_day: null })).toBe("Deadline 2026-11-19 passed · 60 pages short");
    expect(paceText({ ...goal, deadline: null, days_left: null, required_per_day: null })).toBe("60 pages to go · no deadline");
    expect(paceText({ ...goal, complete: true, percent: 120 })).toBe("Done: 120% of target");
    expect(paceText({ ...goal, complete: true, percent: 100, unit: "" })).toBe("Done");
  });
});

describe("parseAmount", () => {
  it("accepts numbers >= 0 only", () => {
    expect(parseAmount("7.5")).toBe(7.5);
    expect(parseAmount("0")).toBe(0);
    expect(parseAmount("")).toBeNull();
    expect(parseAmount("-1")).toBeNull();
    expect(parseAmount("abc")).toBeNull();
  });
});
