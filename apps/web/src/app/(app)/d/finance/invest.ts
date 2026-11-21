/** Pure helpers for the portfolio, decision journal, ventures and market screens. */

import { checkField, type FieldSpec } from "./finance";

export const STALE_AFTER_DAYS = 3;

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** "2026-11-19" -> "19-Nov-2026" (the style AMFI and NSE use). */
export function formatDay(iso: string | null | undefined): string {
  if (!iso) return "—";
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  if (!match) return iso;
  return `${match[3]}-${MONTHS[Number(match[2]) - 1]}-${match[1]}`;
}

export function isStale(staleDays: number | null | undefined): boolean {
  return typeof staleDays === "number" && staleDays > STALE_AFTER_DAYS;
}

/** Current Indian financial year for a date: Apr–Mar, e.g. 2026-11-20 -> "2026-27". */
export function financialYear(day: Date): string {
  const year = day.getMonth() >= 3 ? day.getFullYear() : day.getFullYear() - 1;
  return `${year}-${String((year + 1) % 100).padStart(2, "0")}`;
}

export type TxnForm = {
  asset_type: "equity" | "mf" | "etf" | "gold" | "fd" | "other";
  side: "buy" | "sell" | "dividend" | "charge";
  symbol: string;
  scheme_code: string;
  units: string;
  price: string;
  charges: string;
  trade_date: string;
  account: string;
};

const PRICE: FieldSpec = { name: "price", label: "Price (₹)", type: "money", initial: "" };
const CHARGES: FieldSpec = { name: "charges", label: "Charges (₹)", type: "money0", initial: "0" };

/** Same rules as the API's Txn model. Returns an error message or "". */
export function checkTxn(form: TxnForm): string {
  if (form.asset_type === "mf") {
    if (!/^\d{1,8}$/.test(form.scheme_code.trim()) || Number(form.scheme_code) < 1)
      return "AMFI scheme code: a whole number (find it on amfiindia.com)";
  } else if (!/^[A-Za-z0-9][A-Za-z0-9.&_-]{0,19}$/.test(form.symbol.trim())) {
    return "Symbol: letters, digits and . & _ - only (max 20)";
  }
  const units = form.units.trim();
  if (!/^\d+(\.\d{1,4})?$/.test(units) || Number(units) <= 0) return "Units: more than 0, at most 4 decimals";
  const problem = checkField(PRICE, form.price) || checkField(CHARGES, form.charges || "0");
  if (problem) return problem;
  if (!/^\d{4}-\d{2}-\d{2}$/.test(form.trade_date)) return "Trade date: required";
  return "";
}

export function txnData(form: TxnForm): Record<string, unknown> {
  const data: Record<string, unknown> = {
    asset_type: form.asset_type,
    side: form.side,
    units: form.units.trim(),
    price: form.price.trim(),
    charges: (form.charges || "0").trim(),
    trade_date: form.trade_date,
    account: form.account.trim(),
  };
  if (form.asset_type === "mf") data.scheme_code = Number(form.scheme_code);
  else data.symbol = form.symbol.trim().toUpperCase();
  return data;
}

export function txnTitle(form: TxnForm): string {
  const what = form.asset_type === "mf" ? `AMFI ${form.scheme_code.trim()}` : form.symbol.trim().toUpperCase();
  return `${form.side} ${form.units.trim()} ${what}`;
}

/** Decision form checks (mirror the API: confidence 50–99, pre-mortem required). */
export function checkDecision(form: {
  asset_ref: string;
  thesis: string;
  pre_mortem: string;
  prediction: string;
  confidence_pct: string;
  review_on: string;
}): string {
  if (!form.asset_ref.trim()) return "What is the decision about? (asset or venture)";
  if (!form.thesis.trim()) return "Thesis: required";
  if (!form.pre_mortem.trim()) return "Pre-mortem: imagine it failed — why? (required)";
  if (!form.prediction.trim()) return "Prediction: write something that can be checked later";
  const pct = form.confidence_pct.trim();
  if (!/^\d+$/.test(pct) || Number(pct) < 50 || Number(pct) > 99) return "Confidence: a whole number from 50 to 99";
  if (!/^\d{4}-\d{2}-\d{2}$/.test(form.review_on)) return "Review date: required";
  return "";
}

export const GRID_CELLS = [
  { key: "earned", label: "Earned", hint: "good process, good outcome" },
  { key: "lucky", label: "Lucky", hint: "weak process, good outcome" },
  { key: "unlucky", label: "Unlucky", hint: "good process, bad outcome" },
  { key: "deserved", label: "Deserved", hint: "weak process, bad outcome" },
] as const;

/** Brier: 0 is perfect, 0.25 is what always saying 50% scores. */
export function brierLabel(brier: string | null | undefined): string {
  if (brier === null || brier === undefined) return "No reviewed decisions yet";
  const value = Number(brier);
  if (value <= 0.1) return "Well calibrated";
  if (value <= 0.25) return "Better than a coin flip";
  return "Overconfident or unlucky — review the pre-mortems";
}

export const VENTURE_FIELDS: FieldSpec[] = [
  { name: "price", label: "Price per unit / month (₹)", type: "money", initial: "499" },
  { name: "variable_cost", label: "Variable cost per unit (₹)", type: "money0", initial: "99" },
  { name: "fixed_cost_month", label: "Fixed cost a month (₹)", type: "money0", initial: "40000" },
  { name: "cac", label: "CAC: cost to win a customer (₹)", type: "money0", initial: "2000" },
  { name: "monthly_churn_pct", label: "Monthly churn (%)", type: "rate", initial: "5" },
  { name: "cash", label: "Cash in hand (₹)", type: "money0", initial: "300000" },
  { name: "revenue_month", label: "Revenue a month (₹)", type: "money0", initial: "20000" },
  { name: "cost_month", label: "Total cost a month (₹)", type: "money0", initial: "60000" },
];

export function checkVentureModel(values: Record<string, string>): string {
  for (const field of VENTURE_FIELDS) {
    const problem = checkField(field, values[field.name] ?? "");
    if (problem) return problem;
  }
  return "";
}

export function ventureModelBody(values: Record<string, string>): Record<string, string> {
  return Object.fromEntries(VENTURE_FIELDS.map((f) => [f.name, (values[f.name] ?? "").trim()]));
}

/** Width of the capital-used bar, clamped to 0–100. */
export function barPercent(value: string | number | null | undefined): number {
  const n = Number(value);
  if (!Number.isFinite(n) || n < 0) return 0;
  return Math.min(100, n);
}

export const STAGES = ["idea", "validating", "mvp", "traction", "scale", "stopped"] as const;
export const VENTURE_TYPES = [
  { value: "ai_agent", label: "AI agent" },
  { value: "app", label: "App" },
  { value: "startup", label: "Startup" },
  { value: "ngo", label: "NGO" },
  { value: "school", label: "School" },
] as const;

/** "—" for null, otherwise the value with an optional suffix. */
export function show(value: string | number | null | undefined, suffix = ""): string {
  return value === null || value === undefined ? "—" : `${value}${suffix}`;
}
