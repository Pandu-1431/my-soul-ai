/**
 * Pure text helpers for read-aloud: turn an AI reply (Markdown with $...$ maths)
 * into plain sentences a speech engine can say, and split long text into chunks
 * (some browsers stop speaking a single utterance after ~15 seconds).
 */

const GREEK = [
  "alpha", "beta", "gamma", "delta", "epsilon", "theta", "lambda", "mu", "pi",
  "rho", "sigma", "tau", "phi", "omega",
];

/** LaTeX commands read as words. */
const LATEX_WORDS: Record<string, string> = {
  times: " times ",
  cdot: " times ",
  div: " divided by ",
  pm: " plus or minus ",
  le: " less than or equal to ",
  leq: " less than or equal to ",
  ge: " greater than or equal to ",
  geq: " greater than or equal to ",
  neq: " not equal to ",
  ne: " not equal to ",
  approx: " approximately ",
  infty: " infinity ",
  rightarrow: " gives ",
  to: " to ",
  percent: " percent",
  degree: " degrees",
  circ: " degrees",
  ...Object.fromEntries(GREEK.map((g) => [g, ` ${g} `])),
};

/** Speak one LaTeX expression (without its $ delimiters). */
export function latexToSpeech(tex: string): string {
  let s = tex;
  // Innermost first so nested fractions and roots unwrap correctly.
  for (let i = 0; i < 5; i++) {
    s = s
      .replace(/\\[dt]?frac\{([^{}]*)\}\{([^{}]*)\}/g, " $1 over $2 ")
      .replace(/\\sqrt\{([^{}]*)\}/g, " square root of $1 ");
  }
  s = s
    .replace(/\\text\{([^{}]*)\}/g, " $1 ")
    .replace(/\\%/g, " percent")
    .replace(/\^\{?2\}?/g, " squared")
    .replace(/\^\{?3\}?/g, " cubed")
    .replace(/\^\{([^{}]*)\}/g, " to the power $1")
    .replace(/\^(\w)/g, " to the power $1")
    .replace(/_\{([^{}]*)\}/g, " $1")
    .replace(/_(\w)/g, " $1")
    .replace(/\\([a-zA-Z]+)/g, (_, name: string) => LATEX_WORDS[name] ?? " ")
    .replace(/\\[,;:! ]/g, " ")
    .replace(/[{}]/g, "")
    .replace(/=/g, " equals ")
    .replace(/\s+/g, " ");
  return s.trim();
}

/** Markdown + LaTeX -> plain text for speech. Keeps words, drops formatting. */
export function toSpeechText(markdown: string): string {
  let s = markdown.replace(/\r\n?/g, "\n");

  // Code blocks are not read character by character.
  s = s.replace(/```[\s\S]*?(```|$)/g, "\n(code omitted)\n");
  // Maths: display, then inline. \( \) and \[ \] too.
  s = s.replace(/\$\$([\s\S]+?)\$\$/g, (_, tex: string) => ` ${latexToSpeech(tex)} `);
  s = s.replace(/\\\[([\s\S]+?)\\\]/g, (_, tex: string) => ` ${latexToSpeech(tex)} `);
  s = s.replace(/\\\(([\s\S]+?)\\\)/g, (_, tex: string) => ` ${latexToSpeech(tex)} `);
  // Inline $...$ (not prices like "$5 and $10": the closing $ must follow a non-space).
  s = s.replace(/\$([^$\n]*?[^\s$\\])\$/g, (_, tex: string) => latexToSpeech(tex));

  s = s
    .replace(/<[^>\n]+>/g, "") // HTML tags
    .replace(/!\[([^\]]*)\]\([^)]*\)/g, "$1") // images -> alt text
    .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1") // links -> link text
    .replace(/\[(?:S\d+(?:,\s*)?)+\]/g, "") // research citations like [S1] or [S1, S2]
    .replace(/https?:\/\/\S+/g, "link")
    .replace(/`([^`]*)`/g, "$1")
    .replace(/^ {0,3}#{1,6}[ \t]+(.*?)[ \t]*#*$/gm, "$1.") // headings become sentences
    .replace(/^ {0,3}>\s?/gm, "") // blockquotes
    .replace(/^[ \t]*(?:[-*_][ \t]*){3,}$/gm, "") // horizontal rules
    .replace(/^[ \t]*\|?[ \t]*:?-{3,}:?[ \t]*(\|[ \t]*:?-{3,}:?[ \t]*)*\|?[ \t]*$/gm, "") // table separators
    .replace(/^[ \t]*\|(.*)\|[ \t]*$/gm, (_, row: string) => row.split("|").map((c) => c.trim()).join(", "))
    .replace(/^[ \t]*(?:[-*+]|\d+[.)])[ \t]+(\[[ xX]\][ \t]+)?/gm, "") // list markers and task boxes
    .replace(/(\*\*|__)(.+?)\1/g, "$2") // bold
    .replace(/(^|[^\w*])\*(?!\s)([^*\n]+?)\*(?!\w)/g, "$1$2") // italic *x*
    .replace(/(^|[^\w])_(?!\s)([^_\n]+?)_(?!\w)/g, "$1$2") // italic _x_
    .replace(/~~(.+?)~~/g, "$1")
    .replace(/&nbsp;/g, " ")
    .replace(/&amp;/g, "&");

  return s
    .split("\n")
    .map((line) => line.replace(/[ \t]+/g, " ").trim())
    .filter(Boolean)
    .join("\n")
    .replace(/\.\./g, ".");
}

/**
 * Split text into chunks of at most `max` characters, preferring sentence ends,
 * then spaces. Never returns empty chunks.
 */
export function splitForSpeech(text: string, max = 220): string[] {
  const chunks: string[] = [];
  const sentences = text.replace(/\s+/g, " ").trim().match(/[^.!?\n]+(?:[.!?]+|$)/g) ?? [];
  let current = "";
  const push = () => {
    if (current.trim()) chunks.push(current.trim());
    current = "";
  };
  for (const raw of sentences) {
    const sentence = raw.trim();
    if (!sentence) continue;
    if ((current + " " + sentence).trim().length <= max) {
      current = (current + " " + sentence).trim();
      continue;
    }
    push();
    let rest = sentence;
    while (rest.length > max) {
      const cut = rest.lastIndexOf(" ", max);
      const at = cut > 0 ? cut : max;
      chunks.push(rest.slice(0, at).trim());
      rest = rest.slice(at).trim();
    }
    current = rest;
  }
  push();
  return chunks;
}

/** Recognition languages the app offers (must match the API's VoicePref). */
export const VOICE_LANGS = [
  { code: "en-IN", label: "English (India)" },
  { code: "hi-IN", label: "हिन्दी (Hindi)" },
  { code: "en-US", label: "English (US)" },
] as const;
export type VoiceLang = (typeof VOICE_LANGS)[number]["code"];

/** Clamp a speech rate into the supported 0.5-2.0 range (1 for junk input). */
export function clampRate(rate: number): number {
  if (!Number.isFinite(rate)) return 1;
  return Math.min(2, Math.max(0.5, Math.round(rate * 10) / 10));
}

/** Add recognised speech to an existing draft, with exactly one space between them. */
export function appendTranscript(draft: string, spoken: string): string {
  const addition = spoken.replace(/\s+/g, " ").trim();
  if (!addition) return draft;
  if (!draft.trim()) return addition;
  return /\s$/.test(draft) ? draft + addition : `${draft} ${addition}`;
}

/** Friendly text for a SpeechRecognition error code ("" for a deliberate stop). */
export function recognitionErrorMessage(code: string): string {
  switch (code) {
    case "aborted":
      return "";
    case "no-speech":
      return "No speech was heard. Try again a little closer to the microphone.";
    case "audio-capture":
      return "No microphone was found. Check that one is connected and not used by another app.";
    case "not-allowed":
    case "service-not-allowed":
      return "Microphone access is blocked. Allow it for this site in the browser's settings (it also needs HTTPS or localhost).";
    case "network":
      return "Speech recognition needs an internet connection: the browser sends the audio to its own speech service.";
    case "language-not-supported":
      return "This browser cannot recognise the chosen language. Try English (India).";
    default:
      return `Speech recognition stopped (${code || "unknown error"}).`;
  }
}
