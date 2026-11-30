import { describe, expect, it } from "vitest";

import { indiaIso, indiaLabel, parseTags, sortTasks, streakLabel, weekPercent } from "./logic";

describe("indiaIso", () => {
  it("adds the India offset and defaults to the end of the day", () => {
    expect(indiaIso("2026-11-19", "09:30")).toBe("2026-11-19T09:30:00+05:30");
    expect(indiaIso("2026-11-19")).toBe("2026-11-19T23:59:00+05:30");
    expect(indiaIso("2026-11-19", "9:30")).toBe("2026-11-19T23:59:00+05:30");
  });

  it("returns null without a valid date", () => {
    expect(indiaIso("")).toBeNull();
    expect(indiaIso("19/11/2026", "10:00")).toBeNull();
  });
});

describe("indiaLabel", () => {
  it("shows India time whatever the device timezone", () => {
    // 18:30 UTC on the 18th is midnight on the 19th in India.
    expect(indiaLabel("2026-11-18T18:30:00Z")).toMatch(/19 Nov.*00:00/);
  });
});

describe("sortTasks", () => {
  const task = (id: number, priority: "low" | "medium" | "high", due: string | null, status = "open") => ({
    id,
    status,
    due_at: due,
    data: { priority },
  });

  it("orders open first, then priority, then earliest due, undated last", () => {
    const sorted = sortTasks([
      task(1, "low", "2026-11-19T08:00:00+05:30"),
      task(2, "high", null),
      task(3, "high", "2026-11-19T18:00:00+05:30"),
      task(4, "high", "2026-11-19T09:00:00+05:30", "done"),
      task(5, "medium", "2026-11-17T12:00:00+05:30"),
      task(6, "high", "2026-11-19T09:00:00+05:30"),
    ]);
    expect(sorted.map((t) => t.id)).toEqual([6, 3, 2, 5, 1, 4]);
  });

  it("does not modify the input", () => {
    const input = [task(1, "low", null), task(2, "high", null)];
    sortTasks(input);
    expect(input.map((t) => t.id)).toEqual([1, 2]);
  });
});

describe("parseTags", () => {
  it("trims, drops blanks and duplicates", () => {
    expect(parseTags(" home, , work,home ,")).toEqual(["home", "work"]);
    expect(parseTags("")).toEqual([]);
  });
});

describe("streak and week helpers", () => {
  it("labels streaks", () => {
    expect(streakLabel(0)).toBe("No streak yet");
    expect(streakLabel(1)).toBe("1 day");
    expect(streakLabel(12)).toBe("12 days");
  });

  it("caps the weekly percent at 100", () => {
    expect(weekPercent(2, 3)).toBe(67);
    expect(weekPercent(5, 4)).toBe(100);
    expect(weekPercent(0, 7)).toBe(0);
  });
});
