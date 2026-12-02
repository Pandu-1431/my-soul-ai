import { describe, expect, it } from "vitest";

import { isFinal, runProgress } from "./command";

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
