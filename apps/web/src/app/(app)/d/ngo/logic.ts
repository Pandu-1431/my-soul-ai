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
