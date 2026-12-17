export const FACT_FIELDS = ["ministry", "launch_year", "scheme_type", "funding_centre_pct", "outlay_crore"] as const;
export type FactField = (typeof FACT_FIELDS)[number];
export const FACT_LABELS: Record<FactField, string> = {
  ministry: "Ministry",
  launch_year: "Launch year",
  scheme_type: "Type",
  funding_centre_pct: "Centre's share (%)",
  outlay_crore: "Outlay (Rs crore)",
};
export const LEVELS = ["inputs", "activities", "outputs", "outcomes", "impact"] as const;
export type Level = (typeof LEVELS)[number];

export type Provenance = { source: string; source_url: string; verified: boolean };
export type SchemeData = {
  ministry: string;
  launch_year: number | null;
  scheme_type: "CS" | "CSS" | "other" | null;
  objective: string;
  beneficiaries: string;
  funding_centre_pct: number | null;
  outlay_crore: number | null;
  outlay_period: string;
  outcome_indicators: string[];
  criticisms: string[];
  logframe: Record<Level, string[]>;
  syllabus_codes: string[];
  provenance: Partial<Record<FactField, Provenance>>;
};

/** The form keeps numbers and lists as text; lists are one entry per line. */
export type SchemeForm = {
  title: string;
  ministry: string;
  launch_year: string;
  scheme_type: string;
  objective: string;
  beneficiaries: string;
  funding_centre_pct: string;
  outlay_crore: string;
  outlay_period: string;
  outcome_indicators: string;
  criticisms: string;
  logframe: Record<Level, string>;
  syllabus_codes: string;
  provenance: Record<FactField, Provenance>;
};

const NO_SOURCE: Provenance = { source: "", source_url: "", verified: false };

export const EMPTY_FORM: SchemeForm = {
  title: "",
  ministry: "",
  launch_year: "",
  scheme_type: "",
  objective: "",
  beneficiaries: "",
  funding_centre_pct: "",
  outlay_crore: "",
  outlay_period: "",
  outcome_indicators: "",
  criticisms: "",
  logframe: { inputs: "", activities: "", outputs: "", outcomes: "", impact: "" },
  syllabus_codes: "",
  provenance: {
    ministry: { ...NO_SOURCE },
    launch_year: { ...NO_SOURCE },
    scheme_type: { ...NO_SOURCE },
    funding_centre_pct: { ...NO_SOURCE },
    outlay_crore: { ...NO_SOURCE },
  },
};

export function parseLines(text: string): string[] {
  return text
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
}

/** "" -> null; otherwise a finite number, or null when it is not one. */
export function parseNumber(text: string): number | null {
  const t = text.trim();
  if (!t) return null;
  const n = Number(t);
  return Number.isFinite(n) ? n : null;
}

/** Codes may be separated by commas, spaces or new lines; duplicates are dropped. */
export function parseCodes(text: string): string[] {
  return [...new Set(text.split(/[\s,]+/).map((c) => c.trim().toUpperCase()).filter(Boolean))];
}

/** A fact keeps its source note only while it has a value; "verified" needs a source. */
export function toSchemeData(form: SchemeForm): SchemeData {
  const values: Record<FactField, boolean> = {
    ministry: !!form.ministry.trim(),
    launch_year: parseNumber(form.launch_year) !== null,
    scheme_type: !!form.scheme_type,
    funding_centre_pct: parseNumber(form.funding_centre_pct) !== null,
    outlay_crore: parseNumber(form.outlay_crore) !== null,
  };
  const provenance: SchemeData["provenance"] = {};
  for (const key of FACT_FIELDS) {
    const p = form.provenance[key];
    if (!values[key] || (!p.source.trim() && !p.source_url.trim())) continue;
    provenance[key] = { source: p.source.trim(), source_url: p.source_url.trim(), verified: p.verified && !!p.source.trim() };
  }
  const type = form.scheme_type;
  return {
    ministry: form.ministry.trim(),
    launch_year: parseNumber(form.launch_year),
    scheme_type: type === "CS" || type === "CSS" || type === "other" ? type : null,
    objective: form.objective.trim(),
    beneficiaries: form.beneficiaries.trim(),
    funding_centre_pct: parseNumber(form.funding_centre_pct),
    outlay_crore: parseNumber(form.outlay_crore),
    outlay_period: form.outlay_period.trim(),
    outcome_indicators: parseLines(form.outcome_indicators),
    criticisms: parseLines(form.criticisms),
    logframe: Object.fromEntries(LEVELS.map((l) => [l, parseLines(form.logframe[l])])) as SchemeData["logframe"],
    syllabus_codes: parseCodes(form.syllabus_codes),
    provenance,
  };
}

export function toForm(title: string, data: SchemeData): SchemeForm {
  const provenance = Object.fromEntries(
    FACT_FIELDS.map((k) => [k, { ...NO_SOURCE, ...(data.provenance?.[k] ?? {}) }]),
  ) as SchemeForm["provenance"];
  return {
    title,
    ministry: data.ministry ?? "",
    launch_year: data.launch_year?.toString() ?? "",
    scheme_type: data.scheme_type ?? "",
    objective: data.objective ?? "",
    beneficiaries: data.beneficiaries ?? "",
    funding_centre_pct: data.funding_centre_pct?.toString() ?? "",
    outlay_crore: data.outlay_crore?.toString() ?? "",
    outlay_period: data.outlay_period ?? "",
    outcome_indicators: (data.outcome_indicators ?? []).join("\n"),
    criticisms: (data.criticisms ?? []).join("\n"),
    logframe: Object.fromEntries(LEVELS.map((l) => [l, (data.logframe?.[l] ?? []).join("\n")])) as SchemeForm["logframe"],
    syllabus_codes: (data.syllabus_codes ?? []).join(", "),
    provenance,
  };
}
