import { describe, expect, it } from "vitest";

import { formatRate, groupByStage, isHttpsUrl, stageChange, todayIndia } from "./board";

describe("groupByStage", () => {
  it("keeps every stage in board order and drops unknown stages", () => {
    const items = [
      { id: 1, data: { stage: "offer" } },
      { id: 2, data: { stage: "applied" } },
      { id: 3, data: { stage: "applied" } },
      { id: 4, data: { stage: "ghosted" } },
    ];
    const groups = groupByStage(items);
    expect(Object.keys(groups)).toEqual(["wishlist", "applied", "interview", "offer", "rejected"]);
    expect(groups.applied.map((i) => i.id)).toEqual([2, 3]);
    expect(groups.offer.map((i) => i.id)).toEqual([1]);
    expect(groups.wishlist).toEqual([]);
  });
});

describe("formatRate", () => {
  it.each([
    [0.6, "60%"],
    [0.6667, "66.7%"],
    [0, "0%"],
    [1, "100%"],
    [null, "—"],
  ])("%s -> %s", (rate, text) => {
    expect(formatRate(rate)).toBe(text);
  });
});

describe("isHttpsUrl", () => {
  it.each([
    ["https://jobs.example.com/42", true],
    ["http://jobs.example.com", false],
    ["javascript:alert(1)", false],
    ["https://user:pw@example.com", false],
    ["not a url", false],
  ])("%s -> %s", (value, ok) => {
    expect(isHttpsUrl(value)).toBe(ok);
  });
});

describe("stageChange", () => {
  const base = { company: "Acme", role: "Analyst" };
  it("records today when leaving the wishlist without a date", () => {
    expect(stageChange({ ...base, stage: "wishlist" }, "applied", "2026-11-19")).toEqual({
      stage: "applied",
      applied_on: "2026-11-19",
    });
  });
  it("keeps an existing applied date", () => {
    expect(stageChange({ ...base, stage: "wishlist", applied_on: "2026-10-01" }, "applied", "2026-11-19")).toEqual({
      stage: "applied",
    });
  });
  it("only changes the stage later in the pipeline", () => {
    expect(stageChange({ ...base, stage: "applied" }, "interview", "2026-11-19")).toEqual({ stage: "interview" });
  });
});

describe("todayIndia", () => {
  it("uses the India date, not UTC", () => {
    // 20:00 UTC on 19 Nov is 01:30 on 20 Nov in India (UTC+05:30).
    expect(todayIndia(new Date("2026-11-19T20:00:00Z"))).toBe("2026-11-20");
    expect(todayIndia(new Date("2026-11-19T18:29:00Z"))).toBe("2026-11-19");
  });
});
