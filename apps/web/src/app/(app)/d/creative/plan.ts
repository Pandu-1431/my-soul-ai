/** Briefs and content-calendar helpers (mirrors app/depts/creative/calendar.py and copy.py). */

import type { Channel, Objective, PostFormat, Stage } from "./types";

export const OBJECTIVES: { value: Objective; label: string }[] = [
  { value: "awareness", label: "Awareness" },
  { value: "engagement", label: "Engagement" },
  { value: "signups", label: "Sign-ups" },
  { value: "donations", label: "Donations" },
  { value: "attendance", label: "Event attendance" },
];

export const STAGES: Stage[] = ["idea", "brief", "draft", "design", "review", "scheduled", "published"];

export const POST_FORMATS: { value: PostFormat; label: string }[] = [
  { value: "caption", label: "Caption" },
  { value: "poster", label: "Poster" },
  { value: "carousel", label: "Carousel" },
  { value: "video", label: "Video" },
  { value: "certificate_batch", label: "Certificate batch" },
];

export const LEAD_DAYS: Record<PostFormat, number> = { poster: 5, video: 10, carousel: 4, caption: 1, certificate_batch: 3 };

/**
 * Caption budgets per channel: the hard limit and how much shows before "more".
 * X, Instagram and LinkedIn from the spec; the rest approximate. Last checked 2026-11-20.
 */
export const CHANNEL_BUDGET: Record<Channel, { limit: number; visible: number }> = {
  x: { limit: 280, visible: 280 },
  instagram: { limit: 2200, visible: 125 },
  linkedin: { limit: 3000, visible: 210 },
  facebook: { limit: 63206, visible: 125 },
  youtube_shorts: { limit: 100, visible: 100 },
  whatsapp_status: { limit: 700, visible: 700 },
};

export type BudgetNote = { channel: Channel; length: number; over: boolean; truncated: boolean };

export function budgetNotes(text: string, channels: Channel[]): BudgetNote[] {
  return channels.map((channel) => {
    const b = CHANNEL_BUDGET[channel];
    return { channel, length: text.length, over: text.length > b.limit, truncated: text.length > b.visible };
  });
}

/** Mandatories whose case-folded text is not in headline + body + CTA. */
export function missingMandatories(mandatories: string[], headline: string, body: string, cta: string): string[] {
  const text = `${headline}\n${body}\n${cta}`.toLowerCase();
  return mandatories.filter((m) => !text.includes(m.toLowerCase()));
}

const IST_OFFSET_MS = 330 * 60_000;

/** The IST calendar date (YYYY-MM-DD) of an instant. */
export function istDate(iso: string): string {
  return new Date(new Date(iso).getTime() + IST_OFFSET_MS).toISOString().slice(0, 10);
}

export function addDays(day: string, n: number): string {
  const d = new Date(`${day}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

/** Monday of the week containing `day` (weeks start Monday 00:00 IST). */
export function weekStart(day: string): string {
  const weekday = (new Date(`${day}T00:00:00Z`).getUTCDay() + 6) % 7;
  return addDays(day, -weekday);
}

export function weekDays(monday: string): string[] {
  return Array.from({ length: 7 }, (_, i) => addDays(monday, i));
}

/** An IST date + "HH:MM" as a UTC ISO instant. */
export function istToIso(day: string, time = "10:00"): string {
  return new Date(`${day}T${time}:00+05:30`).toISOString();
}

/** Back-planned brief date = publish date − lead days. */
export function briefDue(publishIso: string, format: PostFormat): string {
  return addDays(istDate(publishIso), -LEAD_DAYS[format]);
}

export function dayLabel(day: string): string {
  return new Date(`${day}T00:00:00Z`).toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });
}

/** "Instagram: 1 more this week". */
export function gapText(channelName: string, gap: number): string {
  return `${channelName}: ${gap} more ${gap === 1 ? "post" : "posts"} that week`;
}

export function nextStage(stage: Stage): Stage {
  return STAGES[Math.min(STAGES.indexOf(stage) + 1, STAGES.length - 1)];
}
