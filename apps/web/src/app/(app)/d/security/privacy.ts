/** Pure helpers for the Security & Privacy workspace. */

/** Must match DeleteEverythingIn.confirm in apps/api/app/depts/security/router.py. */
export const CONFIRM_PHRASE = "DELETE MY DATA";

/** Labels for the counts returned by /overview and /delete-everything, in display order. */
export const COUNT_LABELS: readonly (readonly [string, string])[] = [
  ["memories", "Memories"],
  ["conversations", "Conversations"],
  ["messages", "Chat messages"],
  ["upsc_topics", "UPSC topics"],
  ["upsc_practice", "UPSC practice answers"],
  ["upsc_revisions", "UPSC revisions"],
  ["research_reports", "Research reports"],
  ["research_sources", "Research sources"],
  ["research_claims", "Research claims"],
  ["department_items", "Department records"],
  ["approvals", "Approvals"],
  ["pending_approvals", "Waiting approvals cancelled"],
  ["audit_entries", "Audit log entries"],
];

/** Counts that are bookkeeping rather than your content. */
const NOT_CONTENT = new Set(["approvals", "pending_approvals", "audit_entries"]);

/** Total pieces of your content (memories, chats, messages, UPSC, research, records). */
export function totalItems(counts: Record<string, number>): number {
  return Object.entries(counts).reduce((sum, [key, n]) => (NOT_CONTENT.has(key) ? sum : sum + n), 0);
}

/** File name from a Content-Disposition header, safe to save; a dated default otherwise. */
export function exportFilename(disposition: string | null, today: Date = new Date()): string {
  const match = disposition?.match(/filename="?([^";]+)"?/i);
  const name = match?.[1]?.trim() ?? "";
  if (/^[\w.-]+\.json$/.test(name)) return name;
  const pad = (n: number) => String(n).padStart(2, "0");
  return `mysoul-export-${today.getFullYear()}-${pad(today.getMonth() + 1)}-${pad(today.getDate())}.json`;
}
