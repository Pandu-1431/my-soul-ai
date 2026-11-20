/** Pure helpers for the Creative Studio screen. */

export const FORMATS = [
  { value: "caption", label: "Caption" },
  { value: "poster_text", label: "Poster text" },
  { value: "certificate", label: "Certificate" },
  { value: "presentation_outline", label: "Presentation outline" },
  { value: "poem", label: "Poem" },
  { value: "email_copy", label: "Email copy" },
] as const;

export const TONES = [
  { value: "friendly", label: "Friendly" },
  { value: "formal", label: "Formal" },
  { value: "inspiring", label: "Inspiring" },
  { value: "playful", label: "Playful" },
] as const;

export type Format = (typeof FORMATS)[number]["value"];
export type Tone = (typeof TONES)[number]["value"];

export const MAX_BRIEF = 1500;
export const MAX_LINE = 200;

export type Certificate = {
  recipient: string;
  title: string;
  event: string;
  date: string;
  signatory: string;
};

export type DraftData = {
  format: Format;
  tone: Tone;
  brief: string;
  certificate?: Certificate | null;
};

export const CERTIFICATE_FIELDS: { key: keyof Certificate; label: string; placeholder: string }[] = [
  { key: "recipient", label: "Recipient", placeholder: "Asha Rao" },
  { key: "title", label: "Certificate title", placeholder: "Certificate of Excellence" },
  { key: "event", label: "Event or reason", placeholder: "Science Fair 2026" },
  { key: "date", label: "Date", placeholder: "19 November 2026" },
  { key: "signatory", label: "Signatory", placeholder: "Principal" },
];

export function formatLabel(format: string): string {
  return FORMATS.find((f) => f.value === format)?.label ?? format;
}

/** Every certificate field present (missing ones become ""), whatever was stored. */
export function certificateOf(data: Partial<DraftData> | null | undefined): Certificate {
  const stored = data?.certificate ?? null;
  return {
    recipient: stored?.recipient ?? "",
    title: stored?.title ?? "",
    event: stored?.event ?? "",
    date: stored?.date ?? "",
    signatory: stored?.signatory ?? "",
  };
}

/** What the printed card shows: the owner's fields, or a clear placeholder. */
export function certificateCard(cert: Certificate): Certificate {
  return {
    recipient: cert.recipient.trim() || "[Recipient name]",
    title: cert.title.trim() || "Certificate of Achievement",
    event: cert.event.trim() || "[Event or reason]",
    date: cert.date.trim() || "[Date]",
    signatory: cert.signatory.trim() || "[Signatory]",
  };
}

/** Characters left in the brief (negative when over the limit). */
export function briefLeft(brief: string): number {
  return MAX_BRIEF - brief.length;
}

/** A short title for a draft saved by hand. */
export function draftTitle(format: string, brief: string): string {
  const first = brief.trim().split("\n")[0]?.trim() ?? "";
  const topic = first.length > 60 ? `${first.slice(0, 59).trimEnd()}…` : first;
  return `${formatLabel(format)}: ${topic || "untitled"}`;
}

/** The form values a result was generated from (kept with the result). */
export type GenerateRequest = { format: Format; tone: Tone; brief: string };

/**
 * The draft to save for a generated result: built from the request that produced
 * the text, never from the form as it is now (the owner may have edited it since).
 */
export function draftFromResult(request: GenerateRequest, text: string) {
  return {
    kind: "draft",
    title: draftTitle(request.format, request.brief),
    body: text,
    data: { format: request.format, tone: request.tone, brief: request.brief.trim() } satisfies DraftData,
  };
}
