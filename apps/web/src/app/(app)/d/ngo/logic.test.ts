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

import { ageOn, byMonth, daysLabel, minorCheck, nextDue, parseOutputs, pct, reminderText } from "./logic";

describe("M9b helpers", () => {
  it("computes age like the API", () => {
    expect(ageOn("2010-03-01", "2027-02-28")).toBe(16);
    expect(ageOn("2009-03-01", "2027-03-01")).toBe(18);
  });

  it("applies the minor rules", () => {
    const teen = { dob: "2010-03-01", guardian_consent_on: null };
    expect(minorCheck(teen, "blood_camp", "2027-02-28T09:00:00+05:30")).toBe("minor_blocked");
    expect(minorCheck(teen, "awareness", "2027-02-28T09:00:00+05:30")).toBe("minor_needs_consent");
    expect(minorCheck({ ...teen, guardian_consent_on: "2027-01-01" }, "awareness", "2027-02-28T09:00:00+05:30")).toBe("minor_ok");
    expect(minorCheck({ dob: "1990-01-01" }, "blood_camp", "2027-02-28T09:00:00+05:30")).toBe("adult");
    expect(minorCheck({}, "other", "2027-02-28T09:00:00+05:30")).toBe("unknown");
  });

  it("formats percentages and days", () => {
    expect(pct("80.00")).toBe("80%");
    expect(pct("87.50")).toBe("87.5%");
    expect(pct(null)).toBe("—");
    expect(daysLabel(11)).toBe("in 11 days");
    expect(daysLabel(0)).toBe("today");
    expect(daysLabel(-1)).toBe("1 day late");
  });

  it("lists the next unfiled dues and groups by month", () => {
    const rows = [
      { due: "2027-07-31", state: "upcoming" },
      { due: "2027-05-31", state: "due_soon" },
      { due: "2027-05-07", state: "filed" },
      { due: "2027-04-30", state: "overdue" },
    ];
    expect(nextDue(rows, 2).map((r) => r.due)).toEqual(["2027-04-30", "2027-05-31"]);
    expect(byMonth(rows).map(([k, label, list]) => [k, label, list.length])).toEqual([
      ["2027-04", "Apr 2027", 1],
      ["2027-05", "May 2027", 2],
      ["2027-07", "Jul 2027", 1],
    ]);
  });

  it("parses outputs per event type", () => {
    expect(parseOutputs("beach_cleanup", { waste_kg: " 120.5 ", bags: "14", plastic_kg: "" })).toEqual({
      waste_kg: "120.5",
      bags: 14,
    });
    expect(parseOutputs("blood_camp", {})).toBeNull();
  });

  it("builds a reminder in India time", () => {
    expect(reminderText("Asha", "Clean-up", "RK Beach", "2026-12-05T07:00:00+05:30")).toBe(
      "Hi Asha, a reminder: Clean-up at RK Beach on Sat 05/12/2026, 07:00. Please reply to confirm. Thank you!",
    );
  });
});
