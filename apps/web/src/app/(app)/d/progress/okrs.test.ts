import { describe, expect, it } from "vitest";

import { direction, krScore, lines, quarterOf, statusLabel } from "./okrs";

describe("okr helpers", () => {
  it("scores the spec's examples", () => {
    expect(krScore(0, 40, 14)).toBeCloseTo(0.35);
    expect(krScore(8, 3, 5)).toBeCloseTo(0.6);
    expect(krScore(0, 10, 15)).toBe(1);
    expect(() => krScore(5, 5, 5)).toThrow();
  });
  it("finds the quarter", () => {
    expect(quarterOf("2026-11-20")).toBe("2026-Q4");
    expect(quarterOf("2027-01-01")).toBe("2027-Q1");
    expect(quarterOf("2026-03-31")).toBe("2026-Q1");
  });
  it("splits lines and caps them", () => {
    expect(lines(" a \n\n b\nc", 2)).toEqual(["a", "b"]);
  });
  it("labels status and direction", () => {
    expect(statusLabel("at_risk")).toBe("at risk");
    expect(statusLabel(null)).toBe("no KRs");
    expect(direction(8, 3)).toBe("down");
  });
});
