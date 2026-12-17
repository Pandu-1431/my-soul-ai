/** What the API stores for a fact (kind `fact`). */
export type FactData = {
  indicator: string;
  value: number;
  unit: string;
  period: string;
  geo: string;
  source: string;
  source_url: string;
  retrieved_on?: string | null;
  verified: boolean;
  origin?: "manual" | "world_bank";
  note: string;
};

export type FactForm = {
  indicator: string;
  value: string;
  unit: string;
  period: string;
  geo: string;
  source: string;
  source_url: string;
  verified: boolean;
  note: string;
};

export const EMPTY_FACT: FactForm = {
  indicator: "",
  value: "",
  unit: "",
  period: "",
  geo: "India",
  source: "",
  source_url: "",
  verified: false,
  note: "",
};

/** The first thing wrong with the form, or null. Mirrors the API's source rules. */
export function factProblem(f: FactForm): string | null {
  if (!f.indicator.trim()) return "Name the indicator";
  if (f.value.trim() === "" || !Number.isFinite(Number(f.value))) return "The value must be a number";
  if (!/^\d{4}/.test(f.period.trim())) return "The period must start with a year, for example 2024";
  if (!f.source.trim()) return "Every fact needs its source";
  if (f.verified && !/^https?:\/\//.test(f.source_url.trim())) return "A verified fact needs the source URL";
  return null;
}

export function toFactData(f: FactForm): FactData {
  return {
    indicator: f.indicator.trim(),
    value: Number(f.value),
    unit: f.unit.trim(),
    period: f.period.trim(),
    geo: f.geo.trim() || "India",
    source: f.source.trim(),
    source_url: f.source_url.trim(),
    verified: f.verified,
    note: f.note.trim(),
  };
}

export function fromFactData(d: FactData): FactForm {
  return {
    indicator: d.indicator,
    value: String(d.value),
    unit: d.unit,
    period: d.period,
    geo: d.geo,
    source: d.source,
    source_url: d.source_url,
    verified: d.verified,
    note: d.note,
  };
}

/** "+5 (+5.0%)" style change text; the percentage is blank when it is undefined. */
export function changeText(delta: number | null | undefined, pct: number | null | undefined): string {
  if (delta == null) return "first value";
  const sign = (n: number) => (n > 0 ? "+" : "");
  const d = `${sign(delta)}${Number(delta.toFixed(4))}`;
  return pct == null ? d : `${d} (${sign(pct)}${Number(pct.toFixed(2))}%)`;
}
