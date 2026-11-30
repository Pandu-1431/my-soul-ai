import { describe, expect, it } from "vitest";

import { inr, invoiceTotals, toScaled } from "./money";

describe("invoiceTotals (same hand-worked figures as the API tests)", () => {
  it("rounds each line and the tax half-up", () => {
    const totals = invoiceTotals(
      [
        { description: "Design", quantity: 3, rate: "1250.50" }, // 3751.50
        { description: "Hosting", quantity: "0.5", rate: "999.99" }, // 499.995 -> 500.00
        { description: "Support", quantity: "1.333", rate: "10" }, // 13.33
      ],
      18,
    );
    expect(totals.lines).toEqual(["3751.50", "500.00", "13.33"]);
    expect([totals.subtotal, totals.tax, totals.total]).toEqual(["4264.83", "767.67", "5032.50"]);
    expect(totals.valid).toBe(true);
  });

  it("uses half-up, not banker's rounding: 5% of 2.50 = 0.125 -> 0.13", () => {
    const totals = invoiceTotals([{ description: "a", quantity: 1, rate: "2.50" }], 5);
    expect([totals.tax, totals.total]).toEqual(["0.13", "2.63"]);
  });

  it("adds 0.10 + 0.20 exactly", () => {
    const totals = invoiceTotals(
      [
        { description: "a", quantity: 1, rate: "0.10" },
        { description: "b", quantity: 1, rate: "0.20" },
      ],
      0,
    );
    expect(totals.total).toBe("0.30");
  });

  it("handles 28% on a large amount and fractional tax", () => {
    expect(invoiceTotals([{ description: "a", quantity: 1, rate: "99999.99" }], 28).total).toBe("127999.99");
    expect(invoiceTotals([{ description: "a", quantity: 1, rate: "100" }], "12.5").tax).toBe("12.50");
  });

  it("is zero for no lines", () => {
    expect(invoiceTotals([], 18)).toMatchObject({ subtotal: "0.00", tax: "0.00", total: "0.00", valid: true });
  });

  it("flags invalid lines and tax without counting them", () => {
    const totals = invoiceTotals(
      [
        { description: "ok", quantity: 2, rate: "10" },
        { description: "zero qty", quantity: 0, rate: "10" },
        { description: "too precise", quantity: 1, rate: "1.005" },
        { description: "negative", quantity: 1, rate: "-1" },
      ],
      18,
    );
    expect(totals.lines).toEqual(["20.00", null, null, null]);
    expect(totals.subtotal).toBe("20.00");
    expect(totals.valid).toBe(false);
    expect(invoiceTotals([], "28.01").valid).toBe(false);
  });
});

describe("toScaled", () => {
  it("parses plain decimals only", () => {
    expect(toScaled("12.5", 2)).toBe(BigInt(1250));
    expect(toScaled("7", 3)).toBe(BigInt(7000));
    expect(toScaled("1.", 2)).toBe(BigInt(100));
    expect(toScaled("1e3", 2)).toBeNull();
    expect(toScaled("", 2)).toBeNull();
    expect(toScaled("0.123", 2)).toBeNull();
  });
});

describe("inr", () => {
  it.each([
    ["0", "₹0.00"],
    ["999", "₹999.00"],
    ["1000", "₹1,000.00"],
    ["100000", "₹1,00,000.00"],
    ["1234567.5", "₹12,34,567.50"],
    ["10000000", "₹1,00,00,000.00"],
    ["-2180", "-₹2,180.00"],
  ])("%s -> %s", (input, expected) => {
    expect(inr(input)).toBe(expected);
  });

  it("shows a dash for missing values", () => {
    expect(inr(null)).toBe("—");
  });
});
