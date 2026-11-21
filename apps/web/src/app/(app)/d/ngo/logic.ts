/** Pure helpers for the NGO workspace (Vizag: all times are shown in India time). */

export const EVENT_TYPES = ["beach_cleanup", "blood_camp", "awareness", "other"] as const;
export type EventType = (typeof EVENT_TYPES)[number];

export const EVENT_LABELS: Record<EventType, string> = {
  beach_cleanup: "Beach clean-up",
  blood_camp: "Blood camp",
  awareness: "Awareness drive",
  other: "Other",
};

export const PROPOSAL_STATUSES = ["draft", "submitted", "approved", "declined"] as const;
export type ProposalStatus = (typeof PROPOSAL_STATUSES)[number];

const INDIA = "Asia/Kolkata";

/** "2026-12-01T07:00" from <input type="datetime-local"> -> "2026-12-01T07:00:00+05:30". */
export function indiaInputToIso(local: string): string {
  const withSeconds = local.length === 16 ? `${local}:00` : local;
  return `${withSeconds}+05:30`;
}

function indiaParts(iso: string): Record<string, string> {
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: INDIA,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    weekday: "short",
    hourCycle: "h23",
  }).formatToParts(new Date(iso));
  return Object.fromEntries(parts.map((p) => [p.type, p.value]));
}

/** Any ISO time -> "YYYY-MM-DDTHH:MM" in India, for editing in a datetime-local input. */
export function isoToIndiaInput(iso: string): string {
  const p = indiaParts(iso);
  return `${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}`;
}

/** True when the event falls on a Saturday or Sunday in India. */
export function isWeekend(iso: string): boolean {
  const weekday = indiaParts(iso).weekday;
  return weekday === "Sat" || weekday === "Sun";
}

/** "Sat 05/12/2026, 07:00" style label in India time. */
export function indiaLabel(iso: string): string {
  const p = indiaParts(iso);
  return `${p.weekday} ${p.day}/${p.month}/${p.year}, ${p.hour}:${p.minute}`;
}

export function isPast(iso: string, now: Date = new Date()): boolean {
  return new Date(iso).getTime() < now.getTime();
}

/** Indian digit grouping like the API's proposals: 500000 -> "₹5,00,000"; 1234567.5 -> "₹12,34,567.50". */
export function inr(amount: string | number): string {
  const text = String(amount).trim();
  const match = /^(-?)(\d+)(?:\.(\d+))?$/.exec(text);
  if (!match) return text;
  const [, sign, whole, fraction = ""] = match;
  const paise = fraction.padEnd(2, "0").slice(0, 2);
  const grouped =
    whole.length > 3 ? `${whole.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",")},${whole.slice(-3)}` : whole;
  return `${sign}₹${grouped}${paise === "00" ? "" : `.${paise}`}`;
}

/** "First aid, driving ,, First Aid" -> ["First aid", "driving"] (case-insensitive unique). */
export function parseSkills(text: string): string[] {
  const seen = new Set<string>();
  const skills: string[] = [];
  for (const raw of text.split(",")) {
    const skill = raw.trim();
    if (skill && !seen.has(skill.toLowerCase())) {
      seen.add(skill.toLowerCase());
      skills.push(skill);
    }
  }
  return skills;
}

export type VolunteerLike = { title: string; data: { name: string; skills: string[]; available_weekends: boolean } };

/** Search by name or skill; optionally only weekend-available volunteers. */
export function matchesVolunteer(v: VolunteerLike, query: string, weekendsOnly: boolean): boolean {
  if (weekendsOnly && !v.data.available_weekends) return false;
  const q = query.trim().toLowerCase();
  if (!q) return true;
  return v.data.name.toLowerCase().includes(q) || v.data.skills.some((s) => s.toLowerCase().includes(q));
}

// M9b: consent, compliance, outputs and logframe helpers

/** Completed years on a date (both "YYYY-MM-DD"): 2010-03-01 on 2027-02-28 -> 16. */
export function ageOn(dob: string, on: string): number {
  const [by, bm, bd] = dob.split("-").map(Number);
  const [y, m, d] = on.split("-").map(Number);
  return y - by - (m < bm || (m === bm && d < bd) ? 1 : 0);
}

/** India calendar date "YYYY-MM-DD" of an ISO time. */
export function indiaDate(iso: string): string {
  return isoToIndiaInput(iso).slice(0, 10);
}

export type MinorCheck = "adult" | "unknown" | "minor_ok" | "minor_blocked" | "minor_needs_consent";

/** Mirrors the API rule: under-18s never on blood camps; other events need guardian consent. */
export function minorCheck(
  v: { dob?: string | null; guardian_consent_on?: string | null },
  eventType: EventType,
  eventIso: string,
): MinorCheck {
  if (!v.dob) return "unknown";
  if (ageOn(v.dob, indiaDate(eventIso)) >= 18) return "adult";
  if (eventType === "blood_camp") return "minor_blocked";
  return v.guardian_consent_on ? "minor_ok" : "minor_needs_consent";
}

/** "80.00" -> "80%", "87.50" -> "87.5%", null -> "—". */
export function pct(value: string | number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return `${Number(value).toLocaleString("en-IN", { maximumFractionDigits: 2 })}%`;
}

export function num(value: string | number | null | undefined, unit = ""): string {
  if (value === null || value === undefined) return "—";
  return `${Number(value).toLocaleString("en-IN", { maximumFractionDigits: 2 })}${unit}`;
}

export const STATE_CLASS: Record<string, string> = {
  overdue: "text-danger",
  due_soon: "text-warning",
  upcoming: "text-muted",
  filed: "text-success",
  done: "text-success",
  ready: "text-accent",
  blocked: "text-muted",
  green: "text-success",
  amber: "text-warning",
  red: "text-danger",
  go: "text-success",
  caution: "text-warning",
  "no-go": "text-danger",
  ok: "text-success",
  no_expiry: "text-muted",
  renew_soon: "text-warning",
  expiring: "text-warning",
  expired: "text-danger",
};

/** "in 11 days" / "today" / "3 days late". */
export function daysLabel(days: number): string {
  if (days === 0) return "today";
  if (days > 0) return `in ${days} day${days === 1 ? "" : "s"}`;
  return `${-days} day${days === -1 ? "" : "s"} late`;
}

type Dated = { due: string; state: string };

/** The next n filings not yet filed, soonest first (overdue ones included). */
export function nextDue<T extends Dated>(rows: T[], n = 5): T[] {
  return rows
    .filter((r) => r.state !== "filed")
    .sort((a, b) => a.due.localeCompare(b.due))
    .slice(0, n);
}

/** Group by due month: [["2027-05", "May 2027", rows], ...] in date order. */
export function byMonth<T extends { due: string }>(rows: T[]): [string, string, T[]][] {
  const groups = new Map<string, T[]>();
  for (const r of [...rows].sort((a, b) => a.due.localeCompare(b.due))) {
    const key = r.due.slice(0, 7);
    groups.set(key, [...(groups.get(key) ?? []), r]);
  }
  const names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  return [...groups].map(([key, list]) => [key, `${names[Number(key.slice(5)) - 1]} ${key.slice(0, 4)}`, list]);
}

/** Current Indian financial year (April-March) for a date. */
export function currentFy(now: Date = new Date()): number {
  const [y, m] = indiaDate(now.toISOString()).split("-").map(Number);
  return m >= 4 ? y : y - 1;
}

/** Plain reminder text to copy into WhatsApp/SMS (sending waits for the Approvals connectors). */
export function reminderText(name: string, eventTitle: string, location: string, startsIso: string): string {
  return `Hi ${name}, a reminder: ${eventTitle} at ${location} on ${indiaLabel(startsIso)}. Please reply to confirm. Thank you!`;
}

/** Which output fields to ask for after each type of event. */
export const OUTPUT_FIELDS: Record<EventType, { key: string; label: string; decimal?: boolean }[]> = {
  beach_cleanup: [
    { key: "waste_kg", label: "Waste (kg)", decimal: true },
    { key: "plastic_kg", label: "Plastic (kg)", decimal: true },
    { key: "bags", label: "Bags" },
    { key: "km_cleaned", label: "Km cleaned", decimal: true },
  ],
  blood_camp: [
    { key: "donors_registered", label: "Donors registered" },
    { key: "donors_deferred", label: "Donors deferred" },
    { key: "units_collected", label: "Units collected" },
  ],
  awareness: [
    { key: "participants", label: "Participants" },
    { key: "pre_avg", label: "Pre-test average", decimal: true },
    { key: "post_avg", label: "Post-test average", decimal: true },
    { key: "max_score", label: "Maximum score", decimal: true },
  ],
  other: [{ key: "participants", label: "Participants" }],
};

/** Form strings -> outputs object: blanks dropped, integers for counts. Null if all blank. */
export function parseOutputs(
  type: EventType,
  values: Record<string, string>,
): Record<string, string | number> | null {
  const out: Record<string, string | number> = {};
  for (const f of OUTPUT_FIELDS[type]) {
    const raw = (values[f.key] ?? "").trim();
    if (raw === "") continue;
    out[f.key] = f.decimal ? raw : Math.trunc(Number(raw));
  }
  return Object.keys(out).length ? out : null;
}
