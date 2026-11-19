/** Pure helpers for the languages workspace (mirrors app/depts/languages/logic.py). */

export type Language = "en" | "hi";

export const LANGUAGE_LABELS: Record<Language, string> = { en: "English", hi: "Hindi" };

export type FlashcardData = {
  language: Language;
  front: string;
  back: string;
  ease: number;
  interval_days: number;
  repetitions: number;
  due: string;
};

export type PracticeData = { language: Language; text: string; corrected: string; notes: string };

export const GRADES = [
  { quality: 0, label: "Blackout", hint: "No memory at all" },
  { quality: 1, label: "Wrong", hint: "Recognised the answer" },
  { quality: 2, label: "Almost", hint: "Wrong, but it felt easy to recall" },
  { quality: 3, label: "Hard", hint: "Right with serious effort" },
  { quality: 4, label: "Good", hint: "Right after a pause" },
  { quality: 5, label: "Easy", hint: "Perfect recall" },
] as const;

export type Schedule = { repetitions: number; interval_days: number; ease: number };

/** SM-2 step, identical to the API: used to preview "next review in N days" on each button. */
export function sm2(quality: number, card: Schedule): Schedule {
  if (!Number.isInteger(quality) || quality < 0 || quality > 5) throw new Error("quality must be 0-5");
  let { repetitions, interval_days } = card;
  if (quality < 3) {
    repetitions = 0;
    interval_days = 1;
  } else {
    repetitions += 1;
    if (repetitions === 1) interval_days = 1;
    else if (repetitions === 2) interval_days = 6;
    else interval_days = Math.min(36500, Math.max(1, Math.floor(interval_days * card.ease + 0.5)));
  }
  const miss = 5 - quality;
  const ease = Math.max(1.3, card.ease + 0.1 - miss * (0.08 + miss * 0.02));
  return { repetitions, interval_days, ease: Math.round(ease * 1e6) / 1e6 };
}

/** 1 -> "1 day", 6 -> "6 days", 43 -> "6 wk", 400 -> "13 mo". */
export function intervalLabel(days: number): string {
  if (days < 14) return days === 1 ? "1 day" : `${days} days`;
  if (days < 60) return `${Math.round(days / 7)} wk`;
  return `${Math.round(days / 30)} mo`;
}

export const MAX_TEXT = 2000;
