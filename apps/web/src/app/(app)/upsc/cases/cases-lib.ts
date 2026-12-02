export type Stakeholder = { name: string; interest: string };
export type Option = { title: string; pros: string; cons: string; addresses: string[] };

/** What the API stores for a case (the review fields are written by the server). */
export type CaseData = {
  scenario: string;
  source: string;
  dilemma: string;
  facts: string[];
  stakeholders: Stakeholder[];
  values: string[];
  laws: string[];
  options: Option[];
  chosen: string;
  justification: string;
  score?: number | null;
  passed?: string[];
  ai_feedback?: string | null;
  reviewed_with?: string | null;
};

/** The form keeps list fields as text: one entry per line. */
export type CaseForm = {
  title: string;
  scenario: string;
  source: string;
  dilemma: string;
  facts: string;
  stakeholders: string; // "Name: interest" per line
  values: string;
  laws: string;
  options: Option[];
  chosen: string;
  justification: string;
};

export const EMPTY_FORM: CaseForm = {
  title: "",
  scenario: "",
  source: "",
  dilemma: "",
  facts: "",
  stakeholders: "",
  values: "",
  laws: "",
  options: [
    { title: "", pros: "", cons: "", addresses: [] },
    { title: "", pros: "", cons: "", addresses: [] },
  ],
  chosen: "",
  justification: "",
};

export function parseLines(text: string): string[] {
  return text
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
}

/** "Citizens: need honest spending" -> {name: "Citizens", interest: "need honest spending"}. */
export function parseStakeholders(text: string): Stakeholder[] {
  return parseLines(text).map((line) => {
    const at = line.indexOf(":");
    return at < 0
      ? { name: line, interest: "" }
      : { name: line.slice(0, at).trim(), interest: line.slice(at + 1).trim() };
  });
}

export function stakeholdersToText(list: Stakeholder[]): string {
  return list.map((s) => (s.interest ? `${s.name}: ${s.interest}` : s.name)).join("\n");
}

/** Options without a title are dropped; addresses that are no longer stakeholders are removed. */
export function toCaseData(form: CaseForm): CaseData {
  const stakeholders = parseStakeholders(form.stakeholders);
  const names = new Set(stakeholders.map((s) => s.name.toLowerCase()));
  const options = form.options
    .filter((o) => o.title.trim())
    .map((o) => ({
      title: o.title.trim(),
      pros: o.pros.trim(),
      cons: o.cons.trim(),
      addresses: o.addresses.filter((a) => names.has(a.toLowerCase())),
    }));
  const chosen = options.some((o) => o.title === form.chosen) ? form.chosen : "";
  return {
    scenario: form.scenario.trim(),
    source: form.source.trim(),
    dilemma: form.dilemma.trim(),
    facts: parseLines(form.facts),
    stakeholders,
    values: parseLines(form.values),
    laws: parseLines(form.laws),
    options,
    chosen,
    justification: form.justification.trim(),
  };
}

export function toForm(title: string, data: CaseData): CaseForm {
  return {
    title,
    scenario: data.scenario ?? "",
    source: data.source ?? "",
    dilemma: data.dilemma ?? "",
    facts: (data.facts ?? []).join("\n"),
    stakeholders: stakeholdersToText(data.stakeholders ?? []),
    values: (data.values ?? []).join("\n"),
    laws: (data.laws ?? []).join("\n"),
    options: data.options?.length ? data.options.map((o) => ({ ...o })) : EMPTY_FORM.options.map((o) => ({ ...o })),
    chosen: data.chosen ?? "",
    justification: data.justification ?? "",
  };
}
