import { describe, expect, it } from "vitest";

import {
  barPercent,
  brierLabel,
  checkDecision,
  checkTxn,
  checkVentureModel,
  financialYear,
  formatDay,
  isStale,
  show,
  type TxnForm,
  txnData,
  txnTitle,
  VENTURE_FIELDS,
  ventureModelBody,
} from "./invest";

const txn: TxnForm = {
  asset_type: "equity",
  side: "buy",
  symbol: " infy ",
  scheme_code: "",
  units: "10",
  price: "1500.50",
  charges: "",
  trade_date: "2026-11-19",
  account: "Zerodha",
};

describe("formatDay", () => {
  it("uses the AMFI/NSE style", () => {
    expect(formatDay("2026-11-19")).toBe("19-Nov-2026");
    expect(formatDay("2026-01-05T10:00:00Z")).toBe("05-Jan-2026");
    expect(formatDay(null)).toBe("—");
  });
});

describe("isStale", () => {
  it("warns after more than 3 days", () => {
    expect(isStale(3)).toBe(false);
    expect(isStale(4)).toBe(true);
    expect(isStale(null)).toBe(false);
  });
});

describe("financialYear", () => {
  it("runs April to March", () => {
    expect(financialYear(new Date(2026, 10, 20))).toBe("2026-27");
    expect(financialYear(new Date(2027, 2, 31))).toBe("2026-27");
    expect(financialYear(new Date(2027, 3, 1))).toBe("2027-28");
    expect(financialYear(new Date(2099, 5, 1))).toBe("2099-00");
  });
});

describe("checkTxn / txnData", () => {
  it("accepts a valid equity buy and normalises it", () => {
    expect(checkTxn(txn)).toBe("");
    expect(txnData(txn)).toEqual({
      asset_type: "equity",
      side: "buy",
      symbol: "INFY",
      units: "10",
      price: "1500.50",
      charges: "0",
      trade_date: "2026-11-19",
      account: "Zerodha",
    });
    expect(txnTitle(txn)).toBe("buy 10 INFY");
  });

  it("needs a scheme code for mutual funds", () => {
    const mf = { ...txn, asset_type: "mf" as const, symbol: "" };
    expect(checkTxn(mf)).toMatch(/scheme code/);
    const ok = { ...mf, scheme_code: "120503" };
    expect(checkTxn(ok)).toBe("");
    expect(txnData(ok).scheme_code).toBe(120503);
    expect(txnData(ok).symbol).toBeUndefined();
  });

  it("rejects bad units, prices and dates", () => {
    expect(checkTxn({ ...txn, units: "1.00001" })).toMatch(/Units/);
    expect(checkTxn({ ...txn, units: "0" })).toMatch(/Units/);
    expect(checkTxn({ ...txn, price: "0" })).toMatch(/Price/);
    expect(checkTxn({ ...txn, charges: "1.234" })).toMatch(/Charges/);
    expect(checkTxn({ ...txn, symbol: "IN FY" })).toMatch(/Symbol/);
    expect(checkTxn({ ...txn, trade_date: "" })).toMatch(/date/);
  });
});

describe("checkDecision", () => {
  const form = {
    asset_ref: "NSE:INFY",
    thesis: "t",
    pre_mortem: "p",
    prediction: "x",
    confidence_pct: "70",
    review_on: "2027-01-01",
  };
  it("requires a pre-mortem and a 50–99 confidence", () => {
    expect(checkDecision(form)).toBe("");
    expect(checkDecision({ ...form, pre_mortem: "  " })).toMatch(/Pre-mortem/);
    expect(checkDecision({ ...form, confidence_pct: "100" })).toMatch(/50 to 99/);
    expect(checkDecision({ ...form, confidence_pct: "49" })).toMatch(/50 to 99/);
    expect(checkDecision({ ...form, review_on: "" })).toMatch(/Review/);
  });
});

describe("brierLabel", () => {
  it("describes the score", () => {
    expect(brierLabel(null)).toMatch(/No reviewed/);
    expect(brierLabel("0.0500")).toBe("Well calibrated");
    expect(brierLabel("0.2500")).toBe("Better than a coin flip");
    expect(brierLabel("0.4500")).toMatch(/Overconfident/);
  });
});

describe("venture model", () => {
  const values = Object.fromEntries(VENTURE_FIELDS.map((f) => [f.name, f.initial]));
  it("defaults to the spec's worked example and validates", () => {
    expect(checkVentureModel(values)).toBe("");
    expect(ventureModelBody(values).price).toBe("499");
    expect(checkVentureModel({ ...values, price: "0" })).toMatch(/Price/);
    expect(checkVentureModel({ ...values, monthly_churn_pct: "101" })).toMatch(/churn/);
  });
});

describe("barPercent / show", () => {
  it("clamps and formats", () => {
    expect(barPercent("150")).toBe(100);
    expect(barPercent("-1")).toBe(0);
    expect(barPercent("12.5")).toBe(12.5);
    expect(barPercent(null)).toBe(0);
    expect(show(null)).toBe("—");
    expect(show("7.50", " months")).toBe("7.50 months");
  });
});
