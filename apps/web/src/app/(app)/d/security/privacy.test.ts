import { describe, expect, it } from "vitest";

import { COUNT_LABELS, exportFilename, totalItems } from "./privacy";

describe("totalItems", () => {
  it("adds content counts and ignores approvals and audit entries", () => {
    const counts = {
      memories: 2,
      conversations: 1,
      messages: 6,
      upsc_topics: 3,
      department_items: 4,
      approvals: 5,
      pending_approvals: 1,
      audit_entries: 9,
    };
    // 2 + 1 + 6 + 3 + 4 = 16
    expect(totalItems(counts)).toBe(16);
  });

  it("is 0 for nothing", () => {
    expect(totalItems({})).toBe(0);
    expect(totalItems({ audit_entries: 12 })).toBe(0);
  });
});

describe("exportFilename", () => {
  const today = new Date(2026, 0, 5);

  it("uses the server's file name", () => {
    expect(exportFilename('attachment; filename="mysoul-export-2026-11-20.json"', today)).toBe(
      "mysoul-export-2026-11-20.json",
    );
    expect(exportFilename("attachment; filename=data.json", today)).toBe("data.json");
  });

  it("falls back to a dated name when missing or unsafe", () => {
    expect(exportFilename(null, today)).toBe("mysoul-export-2026-01-05.json");
    expect(exportFilename("attachment", today)).toBe("mysoul-export-2026-01-05.json");
    expect(exportFilename('attachment; filename="../../etc/passwd"', today)).toBe("mysoul-export-2026-01-05.json");
    expect(exportFilename('attachment; filename="report.exe"', today)).toBe("mysoul-export-2026-01-05.json");
  });
});

describe("COUNT_LABELS", () => {
  it("labels every count the API returns, once", () => {
    const apiKeys = [
      // /overview
      "memories", "conversations", "messages", "upsc_topics", "upsc_practice", "upsc_revisions",
      "research_reports", "research_sources", "research_claims", "department_items", "approvals",
      "audit_entries",
      // /delete-everything
      "pending_approvals",
    ];
    const keys = COUNT_LABELS.map(([key]) => key);
    expect(new Set(keys).size).toBe(keys.length);
    expect([...keys].sort()).toEqual([...apiKeys].sort());
  });
});
