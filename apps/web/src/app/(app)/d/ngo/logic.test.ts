import { describe, expect, it } from "vitest";

import { indiaInputToIso, inr, isoToIndiaInput, isPast, isWeekend, matchesVolunteer, parseSkills } from "./logic";

describe("India time", () => {
  it("treats datetime-local input as India time", () => {
    expect(indiaInputToIso("2026-12-01T07:00")).toBe("2026-12-01T07:00:00+05:30");
  });

  it("shows stored times in India time, whatever the offset", () => {
    expect(isoToIndiaInput("2026-12-01T07:00:00+05:30")).toBe("2026-12-01T07:00");
    // 18:30 UTC is midnight in India, already the next day
    expect(isoToIndiaInput("2026-11-30T18:30:00Z")).toBe("2026-12-01T00:00");
  });

  it("knows India weekends", () => {
    expect(isWeekend("2026-12-05T07:00:00+05:30")).toBe(true); // Saturday
    expect(isWeekend("2026-12-07T07:00:00+05:30")).toBe(false); // Monday
    expect(isWeekend("2026-12-04T19:00:00Z")).toBe(true); // Fri in UTC, Sat 00:30 in India
  });

  it("past means strictly before now", () => {
    const now = new Date("2026-11-20T06:30:00Z");
    expect(isPast("2026-11-20T11:59:00+05:30", now)).toBe(true);
    expect(isPast("2026-11-20T12:00:00+05:30", now)).toBe(false);
  });
});

describe("inr", () => {
  it.each([
    ["0", "₹0"],
    ["999", "₹999"],
    ["1000", "₹1,000"],
    ["500000", "₹5,00,000"],
    ["1234567.5", "₹12,34,567.50"],
    ["10000000", "₹1,00,00,000"],
  ])("%s -> %s", (input, expected) => {
    expect(inr(input)).toBe(expected);
  });
});

describe("volunteers", () => {
  const asha = { title: "Asha", data: { name: "Asha Rao", skills: ["First aid", "Driving"], available_weekends: true } };
  const bala = { title: "Bala", data: { name: "Bala", skills: ["Photography"], available_weekends: false } };

  it("parses skills uniquely", () => {
    expect(parseSkills("First aid, driving ,, First AID")).toEqual(["First aid", "driving"]);
    expect(parseSkills("  ")).toEqual([]);
  });

  it("filters by name, skill and weekend availability", () => {
    expect(matchesVolunteer(asha, "first", false)).toBe(true);
    expect(matchesVolunteer(asha, "rao", false)).toBe(true);
    expect(matchesVolunteer(bala, "first", false)).toBe(false);
    expect(matchesVolunteer(bala, "", true)).toBe(false);
    expect(matchesVolunteer(asha, "", true)).toBe(true);
  });
});
