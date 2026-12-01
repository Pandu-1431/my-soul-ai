import { describe, expect, it } from "vitest";

import { isFinal, runProgress, toUtcIso } from "./command";

describe("runProgress", () => {
  it("counts done, failed and skipped as finished", () => {
    const steps = ["done", "failed", "skipped", "running", "pending"].map((status) => ({ status }));
    expect(runProgress(steps)).toEqual({ finished: 3, total: 5 });
  });
  it("handles no steps", () => {
    expect(runProgress([])).toEqual({ finished: 0, total: 0 });
  });
});

describe("isFinal", () => {
  it("is true only for ended runs", () => {
    expect(["completed", "failed", "cancelled"].every(isFinal)).toBe(true);
    expect(isFinal("planned") || isFinal("running")).toBe(false);
  });
});

describe("toUtcIso", () => {
  it("returns a timestamp with an explicit zone", () => {
    expect(toUtcIso("2026-12-05T10:00")).toMatch(/^2026-12-05T\d\d:\d\d:00\.000Z$/);
  });
  it("returns an empty string for an invalid value", () => {
    expect(toUtcIso("")).toBe("");
  });
});
