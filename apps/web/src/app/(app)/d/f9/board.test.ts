import { describe, expect, it } from "vitest";

import { label, neighbour, nextInvoiceNumber } from "./board";

describe("neighbour", () => {
  it("moves between kanban columns and stops at the ends", () => {
    expect(neighbour("todo", 1)).toBe("doing");
    expect(neighbour("doing", 1)).toBe("done");
    expect(neighbour("doing", -1)).toBe("todo");
    expect(neighbour("todo", -1)).toBeNull();
    expect(neighbour("done", 1)).toBeNull();
  });
});

describe("nextInvoiceNumber", () => {
  it("continues the highest number for the year", () => {
    expect(nextInvoiceNumber([], 2026)).toBe("F9-2026-001");
    expect(nextInvoiceNumber(["F9-2026-002", "F9-2026-010", "F9-2025-050", "custom"], 2026)).toBe("F9-2026-011");
  });
});

describe("label", () => {
  it("humanises enum values", () => {
    expect(label("on_hold")).toBe("On hold");
  });
});
