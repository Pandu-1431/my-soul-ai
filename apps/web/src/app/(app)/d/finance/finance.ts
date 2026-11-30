/** Pure helpers for the finance screen (calculator definitions, input checks, money format). */

export type CalcId = "sip" | "lumpsum" | "fd" | "emi" | "cagr";

export type FieldSpec = {
  name: string;
  label: string;
  /** money: > 0, 2 decimals; rate: 0–100, 4 decimals; whole: integer in [min, max]. */
  type: "money" | "money0" | "rate" | "whole" | "years";
  min?: number;
  max?: number;
  initial: string;
};

export type ResultRow = { key: string; label: string; unit: "money" | "percent" };

export type CalcSpec = {
  id: CalcId;
  label: string;
  blurb: string;
  fields: FieldSpec[];
  choice?: { name: string; label: string; options: { value: string; label: string }[]; initial: string };
  rows: ResultRow[];
};

export const MAX_AMOUNT = 1_000_000_000_000;

export const CALCULATORS: CalcSpec[] = [
  {
    id: "sip",
    label: "SIP",
    blurb: "Monthly investment at the start of each month, compounded monthly.",
    fields: [
      { name: "monthly_investment", label: "Monthly investment (₹)", type: "money", initial: "5000" },
      { name: "annual_return_percent", label: "Expected return (% a year)", type: "rate", initial: "12" },
      { name: "years", label: "Years", type: "whole", min: 1, max: 100, initial: "10" },
    ],
    rows: [
      { key: "future_value", label: "Future value", unit: "money" },
      { key: "total_invested", label: "Total invested", unit: "money" },
      { key: "estimated_returns", label: "Estimated returns", unit: "money" },
    ],
  },
  {
    id: "lumpsum",
    label: "Lumpsum",
    blurb: "One-time investment compounded once a year.",
    fields: [
      { name: "principal", label: "Amount (₹)", type: "money", initial: "100000" },
      { name: "annual_return_percent", label: "Expected return (% a year)", type: "rate", initial: "10" },
      { name: "years", label: "Years", type: "whole", min: 1, max: 100, initial: "5" },
    ],
    rows: [
      { key: "future_value", label: "Future value", unit: "money" },
      { key: "total_invested", label: "Invested", unit: "money" },
      { key: "estimated_returns", label: "Estimated returns", unit: "money" },
    ],
  },
  {
    id: "fd",
    label: "FD",
    blurb: "Fixed deposit maturity with the bank's compounding frequency.",
    fields: [
      { name: "principal", label: "Deposit (₹)", type: "money", initial: "100000" },
      { name: "annual_rate_percent", label: "Interest rate (% a year)", type: "rate", initial: "7" },
      { name: "years", label: "Years", type: "whole", min: 1, max: 100, initial: "3" },
    ],
    choice: {
      name: "compounding",
      label: "Compounding",
      initial: "quarterly",
      options: [
        { value: "yearly", label: "Yearly" },
        { value: "half_yearly", label: "Half-yearly" },
        { value: "quarterly", label: "Quarterly" },
        { value: "monthly", label: "Monthly" },
      ],
    },
    rows: [
      { key: "maturity_value", label: "Maturity value", unit: "money" },
      { key: "total_invested", label: "Deposited", unit: "money" },
      { key: "total_interest", label: "Interest earned", unit: "money" },
    ],
  },
  {
    id: "emi",
    label: "EMI",
    blurb: "Monthly loan instalment on a reducing balance.",
    fields: [
      { name: "principal", label: "Loan amount (₹)", type: "money", initial: "1000000" },
      { name: "annual_rate_percent", label: "Interest rate (% a year)", type: "rate", initial: "9" },
      { name: "months", label: "Tenure (months)", type: "whole", min: 1, max: 600, initial: "240" },
    ],
    rows: [
      { key: "emi", label: "Monthly EMI", unit: "money" },
      { key: "total_payment", label: "Total payment", unit: "money" },
      { key: "total_interest", label: "Total interest", unit: "money" },
    ],
  },
  {
    id: "cagr",
    label: "CAGR",
    blurb: "The steady yearly growth rate that turns the start value into the end value.",
    fields: [
      { name: "start_value", label: "Start value (₹)", type: "money", initial: "100000" },
      { name: "end_value", label: "End value (₹)", type: "money0", initial: "200000" },
      { name: "years", label: "Years (decimals allowed)", type: "years", initial: "5" },
    ],
    rows: [
      { key: "cagr_percent", label: "CAGR", unit: "percent" },
      { key: "absolute_return_percent", label: "Absolute return", unit: "percent" },
    ],
  },
];

const DECIMAL = /^\d+(\.\d+)?$/;

function places(raw: string): number {
  const dot = raw.indexOf(".");
  return dot === -1 ? 0 : raw.length - dot - 1;
}

/** Same rules as the API, so most mistakes are caught before sending. Returns an error or "". */
export function checkField(field: FieldSpec, raw: string): string {
  const value = raw.trim();
  if (!value) return `${field.label}: required`;
  if (!DECIMAL.test(value)) return `${field.label}: enter a plain number`;
  const n = Number(value);
  switch (field.type) {
    case "money":
    case "money0":
      if (places(value) > 2) return `${field.label}: at most 2 decimal places`;
      if (field.type === "money" && n <= 0) return `${field.label}: must be more than 0`;
      if (n > MAX_AMOUNT) return `${field.label}: too large`;
      return "";
    case "rate":
      if (places(value) > 4) return `${field.label}: at most 4 decimal places`;
      return n > 100 ? `${field.label}: must be 0–100` : "";
    case "years":
      if (places(value) > 4) return `${field.label}: at most 4 decimal places`;
      return n <= 0 || n > 100 ? `${field.label}: must be more than 0 and at most 100` : "";
    case "whole":
      if (places(value) > 0) return `${field.label}: whole numbers only`;
      return n < (field.min ?? 1) || n > (field.max ?? 100)
        ? `${field.label}: must be ${field.min ?? 1}–${field.max ?? 100}`
        : "";
  }
}

/** Request body: decimals go as strings so nothing is lost to floating point. */
export function buildBody(spec: CalcSpec, values: Record<string, string>): Record<string, string | number> {
  const body: Record<string, string | number> = {};
  for (const field of spec.fields) {
    const raw = (values[field.name] ?? "").trim();
    body[field.name] = field.type === "whole" ? Number(raw) : raw;
  }
  if (spec.choice) body[spec.choice.name] = values[spec.choice.name] ?? spec.choice.initial;
  return body;
}

/** Indian digit grouping on the exact decimal string: "1234567.5" -> "12,34,567.50". */
export function formatMoney(value: string | number): string {
  const text = String(value);
  if (!/^-?\d+(\.\d+)?$/.test(text)) return text; // e.g. exponent form: show as given
  const negative = text.startsWith("-");
  const [whole, fraction = ""] = text.replace("-", "").split(".");
  const last3 = whole.slice(-3);
  const rest = whole.slice(0, -3);
  const grouped = rest ? `${rest.replace(/\B(?=(\d{2})+$)/g, ",")},${last3}` : last3;
  return `${negative ? "−" : ""}₹${grouped}.${(fraction + "00").slice(0, 2)}`;
}

export function formatPercent(value: string | number): string {
  const text = String(value);
  return `${text.startsWith("-") ? "−" + text.slice(1) : text}%`;
}

export const DISCLAIMER = "Educational only, not investment advice.";
