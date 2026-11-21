import { describe, expect, it } from "vitest";

import { addDays, briefDue, budgetNotes, istDate, istToIso, missingMandatories, nextStage, weekDays, weekStart } from "./plan";

describe("calendar dates (IST)", () => {
  it("weeks start Monday 00:00 IST", () => {
    expect(istDate("2026-11-22T18:30:00Z")).toBe("2026-11-23"); // Mon 00:00 IST
    expect(istDate("2026-11-22T18:29:00Z")).toBe("2026-11-22"); // Sun 23:59 IST
    expect(weekStart("2026-11-23")).toBe("2026-11-23");
    expect(weekStart("2026-11-22")).toBe("2026-11-16");
    expect(weekDays("2026-11-30")).toHaveLength(7);
    expect(weekDays("2026-11-30")[6]).toBe("2026-12-06");
  });
  it("back-plans the brief date", () => {
    expect(briefDue(istToIso("2026-12-10"), "video")).toBe("2026-11-30");
    expect(briefDue(istToIso("2026-12-10"), "poster")).toBe("2026-12-05");
    expect(addDays("2026-03-01", -1)).toBe("2026-02-28");
  });
  it("converts IST to UTC", () => {
    expect(istToIso("2026-12-05", "10:00")).toBe("2026-12-05T04:30:00.000Z");
  });
});

describe("briefs", () => {
  it("finds missing mandatories case-insensitively", () => {
    expect(missingMandatories(["5 Dec", "Register"], "Clean-up on 5 dec", "Gloves", "")).toEqual(["Register"]);
    expect(missingMandatories(["5 Dec"], "", "", "on 5 DEC")).toEqual([]);
  });
  it("checks channel budgets", () => {
    const [x, ig] = budgetNotes("a".repeat(281), ["x", "instagram"]);
    expect(x).toMatchObject({ over: true, truncated: true });
    expect(ig).toMatchObject({ over: false, truncated: true });
  });
  it("advances stages and stops at published", () => {
    expect(nextStage("idea")).toBe("brief");
    expect(nextStage("published")).toBe("published");
  });
});
