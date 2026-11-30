import { describe, expect, it } from "vitest";

import {
  bullets,
  fyLabel,
  gstinCheckChar,
  gstSplit,
  isValidGstin,
  linePoints,
  liveTotals,
  milestoneError,
  mondayOf,
  nextFyInvoiceNumber,
  probabilityOf,
  resolveSupply,
  weightedValue,
} from "./pro";

describe("pipeline", () => {
  it("uses stage defaults unless overridden", () => {
    expect(probabilityOf("lead", null)).toBe(10);
    expect(probabilityOf("negotiation", 90)).toBe(90);
  });
  it("weights the spec example to ₹1,55,000", () => {
    const parts = [weightedValue("100000", 10), weightedValue("200000", 50), weightedValue("50000", 90)];
    expect(parts).toEqual(["10000.00", "100000.00", "45000.00"]);
    expect(weightedValue("0.05", 10)).toBe("0.01"); // 0.005 rounds half-up
  });
  it("checks milestones add to 100", () => {
    expect(milestoneError([40, 40, 10])).toBe("Milestones add up to 90%, not 100%");
    expect(milestoneError([40, 40, 20])).toBeNull();
    expect(milestoneError([])).toBeNull();
  });
});

describe("GST", () => {
  it("validates the GSTIN check character", () => {
    expect(gstinCheckChar("27AAPFU0939F1Z")).toBe("V");
    expect(isValidGstin("27aapfu0939f1zv")).toBe(true);
    expect(isValidGstin("27AAPFU0939F1ZW")).toBe(false);
  });
  it("labels the financial year", () => {
    expect(fyLabel("2027-03-31")).toBe("26-27");
    expect(fyLabel("2027-04-01")).toBe("27-28");
  });
  it("numbers invoices per FY", () => {
    const used = ["F9/26-27/001", "F9/26-27/007", "F9/25-26/020", "X"];
    expect(nextFyInvoiceNumber("F9", used, "2027-03-31")).toBe("F9/26-27/008");
    expect(nextFyInvoiceNumber("F9", used, "2027-04-01")).toBe("F9/27-28/001");
  });
  it("splits tax like the API", () => {
    expect(gstSplit(BigInt(5000000), 18, "intra")).toEqual({ cgst: "4500.00", sgst: "4500.00", igst: "0.00", total: "59000.00" });
    expect(gstSplit(BigInt(5000000), 18, "inter").igst).toBe("9000.00");
    expect(gstSplit(BigInt(33333), 18, "intra")).toMatchObject({ cgst: "30.00", total: "393.33" });
    expect(gstSplit(BigInt(100), 18, "export_lut").total).toBe("1.00");
  });
  it("computes live totals for new and old invoices", () => {
    const lines = [{ description: "a", quantity: "1", rate: "333.33" }];
    expect(liveTotals(lines, "0", 18, "intra")).toMatchObject({ tax: "60.00", total: "393.33", cgst: "30.00" });
    expect(liveTotals(lines, "18", null, "intra")).toMatchObject({ tax: "60.00", total: "393.33", cgst: "0.00" });
  });
  it("resolves the supply type", () => {
    expect(resolveSupply(null, "IN", "37", "37")).toBe("intra");
    expect(resolveSupply(null, "IN", "29", "37")).toBe("inter");
    expect(resolveSupply(null, "US", null, "37")).toBe("export_lut");
    expect(resolveSupply("inter", "IN", "37", "37")).toBe("inter");
  });
});

describe("misc", () => {
  it("finds the Monday", () => {
    expect(mondayOf("2026-11-20")).toBe("2026-11-16");
    expect(mondayOf("2026-11-16")).toBe("2026-11-16");
    expect(mondayOf("2026-11-22")).toBe("2026-11-16");
  });
  it("draws a line including zero", () => {
    expect(linePoints([0, 100], 10, 10)).toBe("0,10 10,0");
    expect(linePoints([], 10, 10)).toBe("");
  });
  it("splits bullets", () => {
    expect(bullets("- a\n\n* b\nc ")).toEqual(["a", "b", "c"]);
  });
});
