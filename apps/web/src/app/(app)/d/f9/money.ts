/**
 * Exact invoice arithmetic for live totals, matching the API (app/depts/f9/logic.py):
 * each line = quantity x rate rounded half-up to paise; subtotal = sum of lines;
 * tax = subtotal x tax% rounded half-up; total = subtotal + tax.
 * Uses BigInt on scaled integers, never floating point.
 */

const ZERO = BigInt(0);
const TEN = BigInt(10);

/** "12.5" with 2 places -> 1250n; null when not a plain non-negative decimal or too precise. */
export function toScaled(value: string | number, places: number): bigint | null {
  const text = String(value).trim();
  const match = /^(\d+)(?:\.(\d*))?$/.exec(text);
  if (!match) return null;
  const fraction = match[2] ?? "";
  if (fraction.length > places) return null;
  return BigInt(match[1] + fraction.padEnd(places, "0"));
}

/** Divide non-negative `value` by 10^digits, rounding half-up. */
export function roundDown(value: bigint, digits: number): bigint {
  const divisor = TEN ** BigInt(digits);
  return (value * BigInt(2) + divisor) / (divisor * BigInt(2));
}

/** Paise -> "1234.50" (as the API returns money). */
export function paiseToString(paise: bigint): string {
  const negative = paise < ZERO;
  const abs = negative ? -paise : paise;
  const whole = abs / BigInt(100);
  const rest = (abs % BigInt(100)).toString().padStart(2, "0");
  return `${negative ? "-" : ""}${whole}.${rest}`;
}

export type LineInput = { description: string; quantity: string | number; rate: string | number };

export type Totals = {
  lines: (string | null)[]; // null = this line's numbers are not valid yet
  subtotal: string;
  tax: string;
  total: string;
  valid: boolean;
};

export function lineAmountPaise(line: LineInput): bigint | null {
  const quantity = toScaled(line.quantity, 3); // thousandths
  const rate = toScaled(line.rate, 2); // paise
  if (quantity === null || rate === null || quantity === ZERO) return null;
  return roundDown(quantity * rate, 3);
}

export function invoiceTotals(lines: LineInput[], taxPercent: string | number): Totals {
  const tax = toScaled(taxPercent, 2); // hundredths of a percent
  const amounts = lines.map(lineAmountPaise);
  const subtotal = amounts.reduce<bigint>((sum, a) => sum + (a ?? ZERO), ZERO);
  const taxOk = tax !== null && tax <= BigInt(2800);
  const taxPaise = taxOk ? roundDown(subtotal * tax, 4) : ZERO;
  return {
    lines: amounts.map((a) => (a === null ? null : paiseToString(a))),
    subtotal: paiseToString(subtotal),
    tax: paiseToString(taxPaise),
    total: paiseToString(subtotal + taxPaise),
    valid: taxOk && amounts.every((a) => a !== null),
  };
}

/** "1234567.5" -> "₹12,34,567.50" (Indian digit grouping, always 2 decimals). */
export function inr(amount: string | number | null | undefined): string {
  if (amount === null || amount === undefined || amount === "") return "—";
  const text = String(amount);
  const negative = text.startsWith("-");
  const scaled = toScaled(negative ? text.slice(1) : text, 20);
  if (scaled === null) return text;
  const paise = roundDown(scaled, 18);
  const [whole, fraction] = paiseToString(paise).split(".");
  let grouped = whole;
  if (whole.length > 3) {
    const head = whole.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",");
    grouped = `${head},${whole.slice(-3)}`;
  }
  return `${negative ? "-" : ""}₹${grouped}.${fraction}`;
}
