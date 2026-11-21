import { describe, expect, it } from "vitest";

import { contrast, contrastRatio, googleFontsUrl, isHex, linesToList, luminance, pillarsOk, roleColors, typeScale } from "./brand";

describe("contrast (WCAG 2.1)", () => {
  it("matches the hand-worked examples", () => {
    expect(contrastRatio("#000000", "#FFFFFF")).toBe(21);
    expect(contrast("#777777", "#FFFFFF")).toEqual({ ratio: 4.48, aa_normal: false, aa_large: true, aaa_normal: false });
    // Exact formula: B lin 0.4072, L 0.0745 → 8.44 (the spec rounded B lin to 0.4103 → 8.42).
    expect(luminance("#0047AB")).toBeCloseTo(0.0745, 4);
    expect(contrast("#FFFFFF", "#0047AB")).toEqual({ ratio: 8.44, aa_normal: true, aa_large: true, aaa_normal: true });
  });
  it("is symmetric and case-insensitive", () => {
    expect(contrastRatio("#0047ab", "#ffffff")).toBe(contrastRatio("#FFFFFF", "#0047AB"));
    expect(contrastRatio("#123456", "#123456")).toBe(1);
  });
});

describe("type scale", () => {
  it("rounds half up like the spec", () => {
    expect(typeScale(16, 1.25)).toEqual([16, 20, 25, 31.3, 39.1]);
  });
});

describe("helpers", () => {
  it("validates hex", () => {
    expect(isHex("#0047AB")).toBe(true);
    expect(isHex("#12345")).toBe(false);
    expect(isHex("0047AB")).toBe(false);
  });
  it("resolves role colours with fallbacks and overrides", () => {
    expect(roleColors([])).toEqual({
      background: "#FFFFFF",
      text: "#111111",
      primary: "#111111",
      secondary: "#111111",
      accent: "#111111",
    });
    const palette = [
      { name: "a", hex: "#0047ab", role: "primary" as const },
      { name: "b", hex: "#ff0000", role: "primary" as const },
    ];
    expect(roleColors(palette).primary).toBe("#0047AB");
    expect(roleColors(palette, { primary: "#00ff00" }).primary).toBe("#00FF00");
  });
  it("checks pillar shares", () => {
    expect(pillarsOk([])).toBe(true);
    expect(pillarsOk([{ target_share: 60 }, { target_share: 40 }])).toBe(true);
    expect(pillarsOk([{ target_share: 90 }])).toBe(false);
  });
  it("builds the Google Fonts URL", () => {
    expect(googleFontsUrl(["Noto Sans Telugu", "Inter", "Inter", ""])).toBe(
      "https://fonts.googleapis.com/css2?family=Noto+Sans+Telugu:wght@400;700&family=Inter:wght@400;700&display=swap",
    );
  });
  it("splits lines", () => {
    expect(linesToList(" a \n\n b\nc", 2)).toEqual(["a", "b"]);
  });
});
