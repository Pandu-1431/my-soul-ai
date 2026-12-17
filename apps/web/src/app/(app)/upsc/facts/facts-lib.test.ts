import { describe, expect, it } from "vitest";

import { changeText, EMPTY_FACT, factProblem, fromFactData, toFactData } from "./facts-lib";

const good = { ...EMPTY_FACT, indicator: "CPI", value: "105", period: "2024", source: "Table 3" };

describe("factProblem", () => {
  it("accepts a complete fact", () => expect(factProblem(good)).toBeNull());
  it("requires a source", () => expect(factProblem({ ...good, source: " " })).toBe("Every fact needs its source"));
  it("requires a numeric value", () => expect(factProblem({ ...good, value: "abc" })).toBe("The value must be a number"));
  it("requires a year in the period", () => expect(factProblem({ ...good, period: "last year" })).not.toBeNull());
  it("verified needs a URL", () => {
    expect(factProblem({ ...good, verified: true })).toBe("A verified fact needs the source URL");
    expect(factProblem({ ...good, verified: true, source_url: "https://example.org" })).toBeNull();
  });
});

describe("toFactData / fromFactData", () => {
  it("round-trips and trims", () => {
    const data = toFactData({ ...good, indicator: "  CPI  ", unit: " idx " });
    expect(data).toMatchObject({ indicator: "CPI", value: 105, unit: "idx", geo: "India" });
    expect(fromFactData(data).value).toBe("105");
  });
});

describe("changeText", () => {
  it("formats the spec's change", () => {
    expect(changeText(5, 5)).toBe("+5 (+5%)");
    expect(changeText(-50, -25)).toBe("-50 (-25%)");
    expect(changeText(3, null)).toBe("+3");
    expect(changeText(null, null)).toBe("first value");
  });
});
