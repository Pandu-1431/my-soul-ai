import { describe, expect, it } from "vitest";

import {
  appendTranscript,
  clampRate,
  latexToSpeech,
  recognitionErrorMessage,
  splitForSpeech,
  toSpeechText,
} from "./speech-text";

describe("latexToSpeech", () => {
  it("reads fractions, powers and operators as words", () => {
    expect(latexToSpeech("\\frac{a}{b} = c^2")).toBe("a over b equals c squared");
    expect(latexToSpeech("x^{n} \\times y_1")).toBe("x to the power n times y 1");
  });

  it("unwraps nested fractions and roots", () => {
    expect(latexToSpeech("\\sqrt{\\frac{1}{4}}")).toBe("square root of 1 over 4");
  });

  it("reads percent and drops unknown commands", () => {
    expect(latexToSpeech("15\\% \\text{of} 240")).toBe("15 percent of 240");
    expect(latexToSpeech("\\mathbf{v}")).toBe("v");
  });
});

describe("toSpeechText", () => {
  it("removes emphasis, headings and list markers", () => {
    const md = "## Key points\n\n- **Article 21** protects *life*\n1. _Liberty_ too";
    expect(toSpeechText(md)).toBe("Key points.\nArticle 21 protects life\nLiberty too");
  });

  it("keeps link text, drops URLs and research citations", () => {
    expect(toSpeechText("See [the PIB note](https://pib.gov.in/x) [S1, S2].")).toBe(
      "See the PIB note .",
    );
    expect(toSpeechText("Source: https://example.org/a?b=1")).toBe("Source: link");
  });

  it("speaks inline and display maths", () => {
    expect(toSpeechText("Area is $\\pi r^2$.")).toBe("Area is pi r squared.");
    expect(toSpeechText("$$\\frac{3}{4}$$")).toBe("3 over 4");
  });

  it("does not treat prices as maths", () => {
    expect(toSpeechText("It costs $5 and $10 now")).toBe("It costs $5 and $10 now");
  });

  it("omits code blocks and unwraps inline code", () => {
    expect(toSpeechText("Run `make check`:\n```bash\nmake check\n```\nDone")).toBe(
      "Run make check:\n(code omitted)\nDone",
    );
  });

  it("turns table rows into comma lists and drops separators", () => {
    const table = "| State | Capital |\n|---|---|\n| Kerala | Thiruvananthapuram |";
    expect(toSpeechText(table)).toBe("State, Capital\nKerala, Thiruvananthapuram");
  });

  it("drops quotes, rules, HTML and task boxes; keeps image alt text", () => {
    const md = "> Quoted\n\n---\n\n<br>![Map of India](m.png)\n- [x] Done task";
    expect(toSpeechText(md)).toBe("Quoted\nMap of India\nDone task");
  });

  it("leaves snake_case words and multiplication stars alone", () => {
    expect(toSpeechText("use share_memories_with_ai and 2 * 3")).toBe(
      "use share_memories_with_ai and 2 * 3",
    );
  });

  it("returns an empty string for formatting-only input", () => {
    expect(toSpeechText("")).toBe("");
    expect(toSpeechText("---\n\n   \n")).toBe("");
  });
});

describe("splitForSpeech", () => {
  it("keeps short text as one chunk", () => {
    expect(splitForSpeech("Hello there. How are you?")).toEqual(["Hello there. How are you?"]);
  });

  it("packs whole sentences up to the limit", () => {
    // "One two." (8) + " Three four." (12) = 20 <= 20; " Five." would make 26.
    expect(splitForSpeech("One two. Three four. Five.", 20)).toEqual(["One two. Three four.", "Five."]);
  });

  it("splits an over-long sentence at spaces", () => {
    expect(splitForSpeech("aaaa bbbb cccc dddd", 10)).toEqual(["aaaa bbbb", "cccc dddd"]);
  });

  it("hard-cuts a single word longer than the limit", () => {
    expect(splitForSpeech("abcdefghij", 4)).toEqual(["abcd", "efgh", "ij"]);
  });

  it("never returns empty chunks", () => {
    expect(splitForSpeech("")).toEqual([]);
    expect(splitForSpeech("   \n ")).toEqual([]);
  });

  it("never exceeds the limit", () => {
    const text = "Lorem ipsum dolor sit amet. ".repeat(40);
    const chunks = splitForSpeech(text, 50);
    expect(chunks.every((c) => c.length > 0 && c.length <= 50)).toBe(true);
    expect(chunks.join(" ")).toBe(text.trim());
  });
});

describe("clampRate", () => {
  it.each([
    [1, 1],
    [0.5, 0.5],
    [2, 2],
    [0.1, 0.5],
    [3.7, 2],
    [1.26, 1.3],
    [Number.NaN, 1],
    [Number.POSITIVE_INFINITY, 1],
  ])("clampRate(%s) = %s", (input, expected) => {
    expect(clampRate(input)).toBe(expected);
  });
});

describe("appendTranscript", () => {
  it.each([
    ["", "hello world", "hello world"],
    ["Plan my day", "and add gym", "Plan my day and add gym"],
    ["Plan my day ", "and add gym", "Plan my day and add gym"],
    ["Line one\n", "two", "Line one\ntwo"],
    ["Keep", "   ", "Keep"],
    ["   ", "  spaced   out  ", "spaced out"],
  ])("appendTranscript(%j, %j) = %j", (draft, spoken, expected) => {
    expect(appendTranscript(draft, spoken)).toBe(expected);
  });
});

describe("recognitionErrorMessage", () => {
  it("is silent for a deliberate stop", () => {
    expect(recognitionErrorMessage("aborted")).toBe("");
  });

  it("explains blocked permission and unknown codes", () => {
    expect(recognitionErrorMessage("not-allowed")).toMatch(/blocked/);
    expect(recognitionErrorMessage("service-not-allowed")).toBe(recognitionErrorMessage("not-allowed"));
    expect(recognitionErrorMessage("bad-grammar")).toBe("Speech recognition stopped (bad-grammar).");
    expect(recognitionErrorMessage("")).toBe("Speech recognition stopped (unknown error).");
  });
});
