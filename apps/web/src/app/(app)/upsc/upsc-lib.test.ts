import { describe, expect, it } from "vitest";

import { addDays, daysLabel, formatClock, heatClass, linePoints, mockNet, shares, timeBudget, todayIndia, wordCount } from "./upsc-lib";

describe("upsc helpers", () => {
  it("counts words and time budgets", () => {
    expect(wordCount("  one two\n\nthree ")).toBe(3);
    expect(wordCount("")).toBe(0);
    expect(timeBudget(10)).toBe(7.2);
    expect(timeBudget(15)).toBe(10.8);
  });

  it("formats the timer and day labels", () => {
    expect(formatClock(425)).toBe("07:05");
    expect(formatClock(-3)).toBe("00:00");
    expect(formatClock(3725)).toBe("62:05");
    expect([daysLabel(184), daysLabel(1), daysLabel(0), daysLabel(-1)]).toEqual(["184 days", "Tomorrow", "Today", "Done"]);
  });

  it("matches the backend mock net examples", () => {
    expect(mockNet("GS", 62, 23)).toBe(108.67);
    expect(mockNet("CSAT", 40, 12)).toBe(90);
  });

  it("scales line points and shares", () => {
    expect(linePoints([0, 10], 100, 50, 0, 10)).toBe("0,50 100,0");
    expect(linePoints([5], 100, 50, 0, 10)).toBe("50,25");
    expect(linePoints([], 100, 50, 0, 10)).toBe("");
    expect(shares([1, 1, 1])).toEqual([34, 33, 33]);
    expect(shares([0, 0])).toEqual([0, 0]);
    expect(shares([3, 1]).reduce((a, b) => a + b)).toBe(100);
  });

  it("picks heat colours and India dates", () => {
    expect(heatClass(0)).toContain("text-muted");
    expect(heatClass(6)).toContain("bg-danger");
    expect(todayIndia(new Date("2026-11-20T18:30:00Z"))).toBe("2026-11-21");
    expect(todayIndia(new Date("2026-11-20T18:00:00Z"))).toBe("2026-11-20");
    expect(addDays("2026-11-20", 21)).toBe("2026-12-11");
  });
});
