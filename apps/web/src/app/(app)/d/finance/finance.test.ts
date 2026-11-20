import { describe, expect, it } from "vitest";

import { buildBody, CALCULATORS, checkField, type FieldSpec, formatMoney, formatPercent } from "./finance";

const money: FieldSpec = { name: "principal", label: "Amount", type: "money", initial: "" };
const money0: FieldSpec = { ...money, type: "money0" };
const rate: FieldSpec = { name: "r", label: "Rate", type: "rate", initial: "" };
const months: FieldSpec = { name: "months", label: "Months", type: "whole", min: 1, max: 600, initial: "" };
const years: FieldSpec = { name: "years", label: "Years", type: "years", initial: "" };

describe("formatMoney", () => {
  it("groups digits the Indian way", () => {
    expect(formatMoney("12809.33")).toBe("₹12,809.33");
    expect(formatMoney("1234567.5")).toBe("₹12,34,567.50");
    expect(formatMoney("100")).toBe("₹100.00");
    expect(formatMoney("10000000.00")).toBe("₹1,00,00,000.00");
  });

  it("handles negatives, numbers and odd input", () => {
    expect(formatMoney("-1234.5")).toBe("−₹1,234.50");
    expect(formatMoney(0)).toBe("₹0.00");
    expect(formatMoney("5.2e+53")).toBe("5.2e+53");
  });
});

describe("formatPercent", () => {
  it("uses a real minus sign", () => {
    expect(formatPercent("-10.00")).toBe("−10.00%");
    expect(formatPercent("125.00")).toBe("125.00%");
  });
});

describe("checkField", () => {
  it("accepts valid values", () => {
    expect(checkField(money, "1000.50")).toBe("");
    expect(checkField(money0, "0")).toBe("");
    expect(checkField(rate, "0")).toBe("");
    expect(checkField(rate, "7.1234")).toBe("");
    expect(checkField(months, "600")).toBe("");
    expect(checkField(years, "0.5")).toBe("");
  });

  it("rejects what the API would reject", () => {
    expect(checkField(money, "")).toMatch(/required/);
    expect(checkField(money, "0")).toMatch(/more than 0/);
    expect(checkField(money, "10.001")).toMatch(/2 decimal/);
    expect(checkField(money, "-5")).toMatch(/plain number/);
    expect(checkField(money, "1e5")).toMatch(/plain number/);
    expect(checkField(money, "1000000000001")).toMatch(/too large/);
    expect(checkField(rate, "100.5")).toMatch(/0–100/);
    expect(checkField(rate, "1.23456")).toMatch(/4 decimal/);
    expect(checkField(months, "0")).toMatch(/1–600/);
    expect(checkField(months, "601")).toMatch(/1–600/);
    expect(checkField(months, "12.5")).toMatch(/whole/);
    expect(checkField(years, "0")).toMatch(/more than 0/);
  });
});

describe("buildBody", () => {
  it("sends decimals as strings, whole numbers as numbers and the choice", () => {
    const fd = CALCULATORS.find((c) => c.id === "fd")!;
    expect(buildBody(fd, { principal: " 100000 ", annual_rate_percent: "8", years: "1" })).toEqual({
      principal: "100000",
      annual_rate_percent: "8",
      years: 1,
      compounding: "quarterly",
    });
    expect(buildBody(fd, { principal: "1", annual_rate_percent: "8", years: "2", compounding: "monthly" })).toMatchObject({
      compounding: "monthly",
      years: 2,
    });
  });

  it("covers all five calculators", () => {
    expect(CALCULATORS.map((c) => c.id)).toEqual(["sip", "lumpsum", "fd", "emi", "cagr"]);
  });
});
