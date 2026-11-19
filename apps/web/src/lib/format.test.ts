import { describe, expect, it } from "vitest";

import { percent, plural, shortTime } from "./format";

describe("shortTime", () => {
  const now = new Date(2026, 10, 19, 18, 0);

  it("shows the time for today", () => {
    expect(shortTime(new Date(2026, 10, 19, 9, 5).toISOString(), now)).toMatch(/09:05|9:05/);
  });

  it("says Yesterday", () => {
    expect(shortTime(new Date(2026, 10, 18, 23, 0).toISOString(), now)).toBe("Yesterday");
  });

  it("shows day and month for older dates", () => {
    expect(shortTime(new Date(2026, 10, 12, 10, 0).toISOString(), now)).toBe("12 Nov");
  });
});

describe("percent", () => {
  it("rounds to one decimal and handles missing values", () => {
    expect(percent(53.333)).toBe("53.3%");
    expect(percent(null)).toBe("—");
  });
});

describe("plural", () => {
  it("adds s except for one", () => {
    expect(plural(1, "attempt")).toBe("1 attempt");
    expect(plural(0, "attempt")).toBe("0 attempts");
  });
});
