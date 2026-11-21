/** Poster / social-card layouts, the text-fit estimate and the SVG renderer (mirrors poster.py). */

import { type Colors, contrastRatio, roleColors } from "./brand";
import type { BrandKitData, DesignData, DesignFieldsData, Size, TemplateName } from "./types";

export type { DesignData, DesignFieldsData, Size, TemplateName };

export type Layout = { width: number; height: number; margin: number; headlinePx: number };

/** Platform sizes; A4 at 150 dpi. Last checked 2026-11-20. */
export const LAYOUTS: Record<Size, Layout> = {
  ig_square_1080x1080: { width: 1080, height: 1080, margin: 80, headlinePx: 72 },
  ig_portrait_1080x1350: { width: 1080, height: 1350, margin: 80, headlinePx: 80 },
  story_1080x1920: { width: 1080, height: 1920, margin: 80, headlinePx: 88 },
  yt_thumb_1280x720: { width: 1280, height: 720, margin: 64, headlinePx: 96 },
  a4_portrait: { width: 1240, height: 1754, margin: 96, headlinePx: 88 },
  a4_landscape: { width: 1754, height: 1240, margin: 96, headlinePx: 88 },
  linkedin_1200x627: { width: 1200, height: 627, margin: 64, headlinePx: 56 },
};

export const SIZES: { value: Size; label: string }[] = [
  { value: "ig_square_1080x1080", label: "Instagram square 1080×1080" },
  { value: "ig_portrait_1080x1350", label: "Instagram portrait 1080×1350" },
  { value: "story_1080x1920", label: "Story / Reel 1080×1920" },
  { value: "yt_thumb_1280x720", label: "YouTube thumbnail 1280×720" },
  { value: "linkedin_1200x627", label: "LinkedIn 1200×627" },
  { value: "a4_portrait", label: "A4 portrait (print)" },
  { value: "a4_landscape", label: "A4 landscape (print)" },
];

export const TEMPLATES: { value: TemplateName; label: string; size: Size }[] = [
  { value: "event_poster", label: "Event poster", size: "a4_portrait" },
  { value: "quote_card", label: "Quote card", size: "ig_square_1080x1080" },
  { value: "announcement", label: "Announcement", size: "ig_portrait_1080x1350" },
  { value: "carousel_slide", label: "Carousel slide", size: "ig_portrait_1080x1350" },
  { value: "yt_thumbnail", label: "YouTube thumbnail", size: "yt_thumb_1280x720" },
  { value: "story", label: "Story", size: "story_1080x1920" },
  { value: "certificate", label: "Certificate", size: "a4_landscape" },
];

export const FIELD_LIMITS: Record<keyof DesignFieldsData, number> = {
  headline: 90,
  subhead: 140,
  body: 400,
  date: 60,
  venue: 120,
  cta: 60,
  footer: 120,
};

export const HEADLINE_MAX_LINES = 3;
const INDIC = /[ऀ-෿]/;

export function glyphWidth(text: string): number {
  return INDIC.test(text) ? 0.65 : 0.55;
}

/** floor((W − 2·margin) / (glyph × font_px)), at least 1. */
export function charsPerLine(width: number, margin: number, fontPx: number, glyph = 0.55): number {
  return Math.max(1, Math.floor((width - 2 * margin) / (glyph * fontPx)));
}

export function linesNeeded(text: string, perLine: number): number {
  return text ? Math.ceil(text.length / perLine) : 0;
}

export function headlineFit(headline: string, size: Size): { lines: number; maxLines: number; fits: boolean } {
  const l = LAYOUTS[size];
  const lines = linesNeeded(headline, charsPerLine(l.width, l.margin, l.headlinePx, glyphWidth(headline)));
  return { lines, maxLines: HEADLINE_MAX_LINES, fits: lines <= HEADLINE_MAX_LINES };
}

export function escapeXml(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&apos;");
}

/** Greedy word wrap to at most `perLine` characters (long words are split). */
export function wrap(text: string, perLine: number): string[] {
  const lines: string[] = [];
  for (const paragraph of text.split("\n")) {
    let line = "";
    for (let word of paragraph.split(/\s+/).filter(Boolean)) {
      while (word.length > perLine) {
        if (line) lines.push(line);
        lines.push(word.slice(0, perLine));
        word = word.slice(perLine);
        line = "";
      }
      const next = line ? `${line} ${word}` : word;
      if (next.length > perLine) {
        lines.push(line);
        line = word;
      } else line = next;
    }
    if (line) lines.push(line);
  }
  return lines;
}

/** Live checks the browser can do without the server (contrast and fit). */
export function liveChecks(design: DesignData, kit: BrandKitData | null): { contrast: number; minimum: number; fit: ReturnType<typeof headlineFit> } {
  const colors = roleColors(kit?.palette, design.color_overrides);
  const minimum = LAYOUTS[design.size].headlinePx >= 24 ? 3 : 4.5;
  return {
    contrast: contrastRatio(colors.primary, colors.background),
    minimum,
    fit: headlineFit(design.fields.headline, design.size),
  };
}

function base64(text: string): string {
  const bytes = new TextEncoder().encode(text);
  let binary = "";
  for (const b of bytes) binary += String.fromCharCode(b);
  return btoa(binary);
}

type Block = { text: string; px: number; color: string; font: string; weight?: number; maxLines?: number };

function textBlock(b: Block, x: number, y: number, width: number, anchor: "start" | "middle"): { svg: string; height: number } {
  if (!b.text.trim()) return { svg: "", height: 0 };
  const per = charsPerLine(width, 0, b.px, glyphWidth(b.text));
  let lines = wrap(b.text, per);
  if (b.maxLines && lines.length > b.maxLines) lines = [...lines.slice(0, b.maxLines - 1), `${lines[b.maxLines - 1]}…`];
  const lh = Math.round(b.px * 1.2);
  const spans = lines
    .map((line, i) => `<tspan x="${x}" dy="${i === 0 ? 0 : lh}">${escapeXml(line)}</tspan>`)
    .join("");
  const svg =
    `<text x="${x}" y="${y + b.px}" font-family="${escapeXml(b.font)}, sans-serif" font-size="${b.px}" ` +
    `font-weight="${b.weight ?? 400}" fill="${b.color}" text-anchor="${anchor}">${spans}</text>`;
  return { svg, height: lh * lines.length };
}

/**
 * The design as an SVG string. Every field is escaped; the brand logo is embedded as a
 * data-URI <image>, which browsers render without running any script inside it.
 */
export function renderSvg(design: DesignData, kit: BrandKitData | null): string {
  const { width: W, height: H, margin: m, headlinePx: h } = LAYOUTS[design.size];
  const c: Colors = roleColors(kit?.palette, design.color_overrides);
  const f: DesignFieldsData = design.fields;
  const heading = kit?.fonts.heading || "Poppins";
  const bodyFont = kit?.fonts.body || "Inter";
  const centred = design.template === "quote_card" || design.template === "certificate";
  const anchor = centred ? "middle" : "start";
  const x = centred ? W / 2 : m;
  const inner = W - 2 * m;
  const top = design.size === "story_1080x1920" ? Math.round(H * 0.14) : m;
  const bottom = design.size === "story_1080x1920" ? H - Math.round(H * 0.14) : H - m;
  const parts: string[] = [`<rect width="${W}" height="${H}" fill="${c.background}"/>`];

  if (design.template === "certificate") {
    parts.push(
      `<rect x="${m / 2}" y="${m / 2}" width="${W - m}" height="${H - m}" fill="none" stroke="${c.accent}" stroke-width="10"/>`,
      `<rect x="${m / 2 + 18}" y="${m / 2 + 18}" width="${W - m - 36}" height="${H - m - 36}" fill="none" stroke="${c.accent}" stroke-width="3"/>`,
    );
  } else if (design.template === "yt_thumbnail") {
    parts.push(`<rect x="${W * 0.62}" width="${W * 0.38}" height="${H}" fill="${c.accent}"/>`);
  } else {
    parts.push(`<rect width="${W}" height="${Math.round(m / 4)}" fill="${c.accent}"/>`);
  }
  if (design.template === "quote_card") {
    parts.push(
      `<text x="${W / 2}" y="${top + h * 1.6}" font-family="Georgia, serif" font-size="${h * 2.4}" fill="${c.accent}" text-anchor="middle" opacity="0.35">“</text>`,
    );
  }
  if (kit?.logo_svg) {
    const size = Math.round(Math.min(W, H) * 0.12);
    parts.push(
      `<image x="${W - m - size}" y="${top}" width="${size}" height="${size}" href="data:image/svg+xml;base64,${base64(kit.logo_svg)}"/>`,
    );
  }

  const textWidth = design.template === "yt_thumbnail" ? W * 0.62 - 2 * m : inner;
  let y = design.template === "quote_card" ? top + h * 2 : design.template === "certificate" ? top + h * 0.6 : top + h * 0.4;
  const blocks: Block[] =
    design.template === "certificate"
      ? [
          { text: f.subhead, px: Math.round(h * 0.45), color: c.accent, font: heading, weight: 700, maxLines: 2 },
          { text: f.headline, px: h, color: c.primary, font: heading, weight: 700, maxLines: 3 },
          { text: f.body, px: Math.round(h * 0.38), color: c.text, font: bodyFont, maxLines: 5 },
        ]
      : [
          { text: f.headline, px: h, color: c.primary, font: heading, weight: 700, maxLines: 3 },
          { text: f.subhead, px: Math.round(h * 0.5), color: c.text, font: bodyFont, maxLines: 3 },
          { text: f.body, px: Math.round(h * 0.36), color: c.text, font: bodyFont, maxLines: 8 },
        ];
  for (const b of blocks) {
    const out = textBlock(b, x, y, textWidth, anchor);
    parts.push(out.svg);
    if (out.height) y += out.height + Math.round(h * 0.4);
  }
  const details = [f.date, f.venue].filter((s) => s.trim()).join("  ·  ");
  const detail = textBlock({ text: details, px: Math.round(h * 0.4), color: c.secondary, font: bodyFont, weight: 700, maxLines: 2 }, x, y, textWidth, anchor);
  parts.push(detail.svg);

  const footerPx = Math.round(h * 0.3);
  let ctaBottom = bottom;
  if (f.footer.trim()) {
    parts.push(textBlock({ text: f.footer, px: footerPx, color: c.text, font: bodyFont, maxLines: 1 }, x, bottom - footerPx * 1.3, inner, anchor).svg);
    ctaBottom = bottom - footerPx * 2;
  }
  if (f.cta.trim()) {
    const px = Math.round(h * 0.42);
    const pillH = Math.round(px * 2);
    const pillW = Math.min(textWidth, Math.round(f.cta.length * px * 0.6 + px * 2));
    const px0 = centred ? (W - pillW) / 2 : m;
    const py = ctaBottom - pillH;
    parts.push(
      `<rect x="${px0}" y="${py}" width="${pillW}" height="${pillH}" rx="${pillH / 2}" fill="${c.primary}"/>`,
      `<text x="${px0 + pillW / 2}" y="${py + pillH / 2 + px * 0.35}" font-family="${escapeXml(bodyFont)}, sans-serif" font-size="${px}" font-weight="700" fill="${c.background}" text-anchor="middle">${escapeXml(f.cta)}</text>`,
    );
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${parts.join("")}</svg>`;
}

export function svgDataUrl(svg: string): string {
  return `data:image/svg+xml;base64,${base64(svg)}`;
}
