import { describe, expect, it } from "vitest";

import {
  briefLeft,
  certificateCard,
  certificateOf,
  draftFromResult,
  draftTitle,
  formatLabel,
  MAX_BRIEF,
} from "./creative";

describe("certificateOf", () => {
  it("fills every field even when nothing was stored", () => {
    expect(certificateOf(undefined)).toEqual({ recipient: "", title: "", event: "", date: "", signatory: "" });
    expect(certificateOf({ format: "certificate", certificate: null })).toEqual(certificateOf(undefined));
  });

  it("keeps stored values", () => {
    const cert = { recipient: "Asha", title: "Gold", event: "Fair", date: "1 Jan", signatory: "Head" };
    expect(certificateOf({ format: "certificate", tone: "formal", brief: "", certificate: cert })).toEqual(cert);
  });
});

describe("certificateCard", () => {
  it("uses placeholders for blank fields only", () => {
    const card = certificateCard({ recipient: "  Ravi ", title: "", event: "Quiz", date: " ", signatory: "" });
    expect(card).toEqual({
      recipient: "Ravi",
      title: "Certificate of Achievement",
      event: "Quiz",
      date: "[Date]",
      signatory: "[Signatory]",
    });
  });
});

describe("briefLeft", () => {
  it("counts down from the limit and goes negative when over", () => {
    expect(briefLeft("")).toBe(MAX_BRIEF);
    expect(briefLeft("a".repeat(1500))).toBe(0);
    expect(briefLeft("a".repeat(1501))).toBe(-1);
  });
});

describe("draftTitle and formatLabel", () => {
  it("builds readable titles", () => {
    expect(formatLabel("poster_text")).toBe("Poster text");
    expect(formatLabel("unknown")).toBe("unknown");
    expect(draftTitle("poem", "  Monsoon rain \nmore")).toBe("Poem: Monsoon rain");
    expect(draftTitle("caption", "")).toBe("Caption: untitled");
    expect(draftTitle("poem", "x".repeat(70))).toBe(`Poem: ${"x".repeat(59)}…`);
  });
});

describe("draftFromResult", () => {
  it("uses the request that generated the text, not later form values", () => {
    const request = { format: "poem", tone: "playful", brief: "  Monsoon rain " } as const;
    expect(draftFromResult(request, "Rain falls")).toEqual({
      kind: "draft",
      title: "Poem: Monsoon rain",
      body: "Rain falls",
      data: { format: "poem", tone: "playful", brief: "Monsoon rain" },
    });
  });

  it("titles a certificate draft from its own brief", () => {
    const saved = draftFromResult({ format: "certificate", tone: "formal", brief: "Science fair winner" }, "x");
    expect(saved.title).toBe("Certificate: Science fair winner");
    expect(saved.data).toEqual({ format: "certificate", tone: "formal", brief: "Science fair winner" });
  });
});
