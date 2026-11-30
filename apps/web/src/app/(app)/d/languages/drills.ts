/** Pure measures for speaking and writing drills (mirror app/depts/languages/logic.py). */

const UPSC_LIMITS: Record<number, number> = { 150: 7, 250: 11 };

export function wordCount(text: string): number {
  return text.split(/\s+/).filter(Boolean).length;
}

/** WPM = words / (seconds / 60). */
export function wpm(words: number, seconds: number): number {
  return seconds > 0 ? words / (seconds / 60) : 0;
}

export function fillersPer100(fillers: number, words: number): number | null {
  return words > 0 ? (fillers / words) * 100 : null;
}

/** Words per minute needed: UPSC 150 words in 7 min, 250 in 11; null if unknown. */
export function requiredPace(limitWords: number, timeLimitMin?: number | null): number | null {
  const limit = timeLimitMin || UPSC_LIMITS[limitWords];
  return limit ? limitWords / limit : null;
}

/** "mm:ss" for a timer. */
export function clock(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
}
