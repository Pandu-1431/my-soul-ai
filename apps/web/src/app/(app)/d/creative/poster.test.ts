import { describe, expect, it } from "vitest";

import { newKit } from "./brand";
import { charsPerLine, escapeXml, headlineFit, linesNeeded, liveChecks, renderSvg, wrap, type DesignData } from "./poster";

const design = (fields: Partial<DesignData["fields"]> = {}, extra: Partial<DesignData> = {}): DesignData => ({
  template: "event_poster",
  size: "ig_square_1080x1080",
  brand_id: null,
  fields: { headline: "Beach clean-up", subhead: "", body: "", date: "", venue: "", cta: "", footer: "", ...fields },
  image_asset_id: null,
  color_overrides: {},
  ai_generated: false,
  alt_text: "",
  ...extra,
});

describe("text fit", () => {
  it("matches the worked example", () => {
    expect(charsPerLine(1080, 80, 72)).toBe(23);
    expect(linesNeeded("x".repeat(60), 23)).toBe(3);
    expect(linesNeeded("x".repeat(75), 23)).toBe(4);
    expect(headlineFit("x".repeat(60), "ig_square_1080x1080")).toEqual({ lines: 3, maxLines: 3, fits: true });
    expect(headlineFit("x".repeat(75), "ig_square_1080x1080").fits).toBe(false);
    expect(headlineFit("అ".repeat(60), "ig_square_1080x1080").lines).toBe(4);
  });
  it("wraps by words and splits long words", () => {
    expect(wrap("aa bb cc", 5)).toEqual(["aa bb", "cc"]);
    expect(wrap("abcdefgh", 3)).toEqual(["abc", "def", "gh"]);
    expect(wrap("", 5)).toEqual([]);
  });
});

describe("renderSvg", () => {
  it("escapes markup and ampersands in every field", () => {
    const svg = renderSvg(design({ headline: "<script>alert(1)</script>", body: "Tom & Jerry", cta: '"go"' }), newKit());
    expect(svg).not.toContain("<script>");
    expect(svg).toContain("&lt;script&gt;");
    expect(svg).toContain("Tom &amp; Jerry");
    expect(svg).toContain("&quot;go&quot;");
    expect(escapeXml("a'b")).toBe("a&apos;b");
  });
  it("uses the brand colours and size", () => {
    const svg = renderSvg(design(), newKit());
    expect(svg).toContain('viewBox="0 0 1080 1080"');
    expect(svg).toContain('fill="#0047AB"');
    expect(svg).toContain('fill="#FFFFFF"');
  });
  it("embeds the logo only as a data-URI image", () => {
    const kit = { ...newKit(), logo_svg: '<svg><script>alert(1)</script></svg>' };
    const svg = renderSvg(design(), kit);
    expect(svg).toContain('href="data:image/svg+xml;base64,');
    expect(svg).not.toContain("alert(1)");
  });
  it("renders every template without a kit", () => {
    for (const template of ["event_poster", "quote_card", "announcement", "carousel_slide", "yt_thumbnail", "story", "certificate"] as const) {
      expect(renderSvg(design({ cta: "Join", footer: "@me", date: "5 Dec" }, { template }), null)).toMatch(/^<svg.*<\/svg>$/);
    }
  });
});

describe("liveChecks", () => {
  it("reports contrast and fit", () => {
    const pale = { ...newKit(), palette: [{ name: "pale", hex: "#DDDDDD", role: "primary" as const }] };
    const result = liveChecks(design(), pale);
    expect(result.minimum).toBe(3);
    expect(result.contrast).toBeLessThan(3);
    expect(result.fit.lines).toBe(1);
  });
});
