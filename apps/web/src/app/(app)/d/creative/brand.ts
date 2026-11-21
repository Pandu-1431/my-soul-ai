/** Brand-kit maths and types (mirrors app/depts/creative/brand.py). */

import type { BrandKitData, BrandName, Channel, PaletteColor, Role } from "./types";

export type { BrandKitData, BrandName, Channel, PaletteColor, Role };

export const BRANDS: { value: BrandName; label: string }[] = [
  { value: "f9tech", label: "F9 Tech" },
  { value: "ngo", label: "NGO" },
  { value: "personal", label: "Personal" },
  { value: "other", label: "Other" },
];

export const ROLES: Role[] = ["primary", "secondary", "accent", "text", "background"];

export const CHANNELS: { value: Channel; label: string }[] = [
  { value: "instagram", label: "Instagram" },
  { value: "linkedin", label: "LinkedIn" },
  { value: "x", label: "X" },
  { value: "youtube_shorts", label: "YouTube Shorts" },
  { value: "facebook", label: "Facebook" },
  { value: "whatsapp_status", label: "WhatsApp Status" },
];

export function channelLabel(channel: string): string {
  return CHANNELS.find((c) => c.value === channel)?.label ?? channel;
}

export function brandLabel(brand: string): string {
  return BRANDS.find((b) => b.value === brand)?.label ?? brand;
}

const HEX = /^#[0-9A-Fa-f]{6}$/;

export function isHex(value: string): boolean {
  return HEX.test(value);
}

/** Round half up like Math.round (the API uses the same rule). */
export function roundTo(value: number, places: number): number {
  const f = 10 ** places;
  return Math.round((value + Number.EPSILON) * f) / f;
}

export function channelLinear(value: number): number {
  const c = value / 255;
  return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
}

export function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  return 0.2126 * channelLinear(r) + 0.7152 * channelLinear(g) + 0.0722 * channelLinear(b);
}

/** WCAG 2.1 contrast ratio, rounded to 2 dp. */
export function contrastRatio(fg: string, bg: string): number {
  const a = luminance(fg);
  const b = luminance(bg);
  return roundTo((Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05), 2);
}

export type Contrast = { ratio: number; aa_normal: boolean; aa_large: boolean; aaa_normal: boolean };

export function contrast(fg: string, bg: string): Contrast {
  const ratio = contrastRatio(fg, bg);
  return { ratio, aa_normal: ratio >= 4.5, aa_large: ratio >= 3, aaa_normal: ratio >= 7 };
}

/** size_n = round(base × ratio^n, 1). */
export function typeScale(base: number, ratio: number, steps = 5): number[] {
  return Array.from({ length: steps }, (_, n) => roundTo(base * ratio ** n, 1));
}

export type Colors = Record<Role, string>;

/** Overrides, then the palette (first of each role), then defaults. */
export function roleColors(palette: PaletteColor[] | undefined, overrides: Partial<Record<Role, string>> = {}): Colors {
  const found: Partial<Colors> = {};
  for (const p of palette ?? []) found[p.role] ??= p.hex.toUpperCase();
  for (const [role, hex] of Object.entries(overrides)) if (hex) found[role as Role] = hex.toUpperCase();
  const background = found.background ?? "#FFFFFF";
  const text = found.text ?? "#111111";
  const primary = found.primary ?? text;
  return {
    background,
    text,
    primary,
    secondary: found.secondary ?? primary,
    accent: found.accent ?? primary,
  };
}

export function pillarTotal(pillars: { target_share: number }[]): number {
  return pillars.reduce((sum, p) => sum + p.target_share, 0);
}

/** Pillars are valid when empty or summing to exactly 100. */
export function pillarsOk(pillars: { target_share: number }[]): boolean {
  return pillars.length === 0 || pillarTotal(pillars) === 100;
}

/** The Google Fonts CSS2 URL for the kit's fonts (regular + bold). */
export function googleFontsUrl(fonts: string[]): string {
  const families = [...new Set(fonts.map((f) => f.trim()).filter(Boolean))];
  const params = families.map((f) => `family=${encodeURIComponent(f).replace(/%20/g, "+")}:wght@400;700`);
  return `https://fonts.googleapis.com/css2?${[...params, "display=swap"].join("&")}`;
}

/** One rule per line → list (blank lines dropped, at most `max`). */
export function linesToList(text: string, max: number): string[] {
  return text
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean)
    .slice(0, max);
}

export function newKit(brand: BrandName = "personal"): BrandKitData {
  return {
    brand,
    palette: [
      { name: "Brand blue", hex: "#0047AB", role: "primary" },
      { name: "Paper", hex: "#FFFFFF", role: "background" },
      { name: "Ink", hex: "#111111", role: "text" },
    ],
    fonts: { heading: "Poppins", body: "Inter", indic: "Noto Sans Telugu" },
    type_scale_ratio: 1.25,
    voice: { adjectives: [], do: [], dont: [] },
    tagline: "",
    logo_svg: "",
    handles: {},
    pillars: [],
    cadence: {},
  };
}
