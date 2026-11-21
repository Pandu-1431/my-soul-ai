import { describe, expect, it } from "vitest";

import { blockProblem, overlaps, percentText, share, toMinutes } from "./blocks";

describe("time blocks", () => {
  it("converts times", () => {
    expect(toMinutes("10:30")).toBe(630);
  });
  it("allows touching edges but not overlaps", () => {
    expect(overlaps({ start: "10:00", end: "11:00" }, { start: "11:00", end: "12:00" })).toBe(false);
    expect(overlaps({ start: "10:00", end: "11:00" }, { start: "10:30", end: "12:00" })).toBe(true);
  });
  it("explains problems", () => {
    expect(blockProblem({ start: "11:00", end: "10:00" }, [])).toMatch(/after start/);
    expect(blockProblem({ start: "23:00", end: "01:00" }, [])).toMatch(/midnight/);
    expect(blockProblem({ start: "9:00", end: "10:00" }, [])).toMatch(/HH:MM/);
    expect(blockProblem({ start: "10:00", end: "11:00" }, [{ start: "10:30", end: "11:30", title: "Essay" }])).toBe("Overlaps Essay (10:30–11:30)");
    expect(blockProblem({ start: "10:00", end: "11:00" }, [{ start: "11:00", end: "12:00" }])).toBe("");
  });
  it("formats the audit example", () => {
    expect(percentText(165 / 180)).toBe("91.7%");
    expect(percentText(150 / 180)).toBe("83.3%");
    expect(percentText(null)).toBe("—");
    expect(share(30, 120)).toBe(25);
  });
});
