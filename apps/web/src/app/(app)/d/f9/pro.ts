/**
 * Pure helpers for the F9 professional screens (mirrors app/depts/f9/gst.py and
 * pipeline.py). Money is BigInt paise, never floating point.
 */
import { invoiceTotals, type LineInput, paiseToString, roundDown, toScaled } from "./money";

export const STAGES = ["lead", "qualified", "proposal", "negotiation", "won", "lost"] as const;
export type Stage = (typeof STAGES)[number];
export const OPEN_STAGES: Stage[] = ["lead", "qualified", "proposal", "negotiation"];
export const DEFAULT_PROBABILITY: Record<Stage, number> = {
  lead: 10,
  qualified: 25,
  proposal: 50,
  negotiation: 75,
  won: 100,
  lost: 0,
};

export function probabilityOf(stage: Stage, override: number | null | undefined): number {
  return override ?? DEFAULT_PROBABILITY[stage];
}

/** value x probability% rounded half-up to paise, as "1234.50". */
export function weightedValue(value: string, probability: number): string {
  const paise = toScaled(value, 2);
  if (paise === null) return "0.00";
  return paiseToString(roundDown(paise * BigInt(probability), 2));
}

/** Milestone percentages must add up to 100 (an empty list is allowed). */
export function milestoneError(percents: number[]): string | null {
  if (percents.length === 0) return null;
  const total = percents.reduce((a, b) => a + (Number.isFinite(b) ? b : 0), 0);
  return total === 100 ? null : `Milestones add up to ${total}%, not 100%`;
}

const CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";
const GSTIN_RE = /^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/;

export function gstinCheckChar(first14: string): string {
  let sum = 0;
  for (let i = 0; i < 14; i++) {
    const product = CHARS.indexOf(first14[i]) * (i % 2 === 0 ? 1 : 2);
    sum += Math.floor(product / 36) + (product % 36);
  }
  return CHARS[(36 - (sum % 36)) % 36];
}

export function isValidGstin(value: string): boolean {
  const v = value.trim().toUpperCase();
  return GSTIN_RE.test(v) && gstinCheckChar(v.slice(0, 14)) === v[14];
}

/** Indian financial year label: 2027-03-31 -> "26-27"; 2027-04-01 -> "27-28". */
export function fyLabel(isoDate: string): string {
  const [y, m] = isoDate.split("-").map(Number);
  const start = m >= 4 ? y : y - 1;
  const two = (n: number) => String(n % 100).padStart(2, "0");
  return `${two(start)}-${two(start + 1)}`;
}

export type Supply = "intra" | "inter" | "export_lut";

/** Same rule as the API: invoice choice, else foreign = export, other state = inter. */
export function resolveSupply(
  chosen: Supply | null,
  clientCountry: string,
  clientState: string | null,
  supplierState: string,
): Supply {
  if (chosen) return chosen;
  if (clientCountry !== "IN") return "export_lut";
  if (clientState && clientState !== supplierState) return "inter";
  return "intra";
}

/** CGST/SGST (each half the rate, rounded) or IGST on the taxable value in paise. */
export function gstSplit(taxablePaise: bigint, rate: number, supply: Supply) {
  const zero = BigInt(0);
  let cgst = zero;
  let sgst = zero;
  let igst = zero;
  if (supply === "intra" && rate > 0) {
    cgst = roundDown(taxablePaise * BigInt(rate * 5), 3); // rate/2 % = rate*5 / 1000
    sgst = cgst;
  } else if (supply === "inter" && rate > 0) {
    igst = roundDown(taxablePaise * BigInt(rate), 2);
  }
  const total = taxablePaise + cgst + sgst + igst;
  return {
    cgst: paiseToString(cgst),
    sgst: paiseToString(sgst),
    igst: paiseToString(igst),
    total: paiseToString(total),
  };
}

export const BUCKETS = ["current", "1-30", "31-60", "61-90", "90+"] as const;

/** Monday (YYYY-MM-DD) of the week containing an ISO date. */
export function mondayOf(isoDate: string): string {
  const [y, m, d] = isoDate.split("-").map(Number);
  const day = new Date(Date.UTC(y, m - 1, d));
  const back = (day.getUTCDay() + 6) % 7;
  day.setUTCDate(day.getUTCDate() - back);
  return day.toISOString().slice(0, 10);
}

/** Points for an SVG polyline of closing balances (width x height box). */
export function linePoints(values: number[], width: number, height: number): string {
  if (values.length === 0) return "";
  const min = Math.min(0, ...values);
  const max = Math.max(0, ...values);
  const span = max - min || 1;
  const step = values.length > 1 ? width / (values.length - 1) : 0;
  return values
    .map((v, i) => `${Math.round(i * step * 10) / 10},${Math.round((height - ((v - min) / span) * height) * 10) / 10}`)
    .join(" ");
}

/** "a\nb" -> ["a", "b"] (blank lines and leading bullets removed). */
export function bullets(text: string): string[] {
  return text
    .split("\n")
    .map((l) => l.replace(/^\s*[-*•]\s*/, "").trim())
    .filter(Boolean);
}

/** Next number in the FY series, e.g. "F9/26-27/004" (restarts every 1 April). */
export function nextFyInvoiceNumber(prefix: string, existing: string[], isoDate: string): string {
  const head = `${prefix}/${fyLabel(isoDate)}/`;
  const used = existing
    .filter((n) => n.startsWith(head))
    .map((n) => n.slice(head.length))
    .filter((t) => /^\d+$/.test(t))
    .map(Number);
  return `${head}${String((used.length ? Math.max(...used) : 0) + 1).padStart(3, "0")}`;
}

/** Live invoice totals: GST split when a GST rate is chosen, else the older single tax %. */
export function liveTotals(lines: LineInput[], legacyTax: string | number, gstRate: number | null, supply: Supply) {
  const base = invoiceTotals(lines, gstRate === null ? legacyTax : 0);
  if (gstRate === null) return { ...base, cgst: "0.00", sgst: "0.00", igst: "0.00" };
  const subtotal = toScaled(base.subtotal, 2) ?? BigInt(0);
  const split = gstSplit(subtotal, gstRate, supply);
  const tax = paiseToString((toScaled(split.total, 2) ?? subtotal) - subtotal);
  return { ...base, ...split, tax };
}
