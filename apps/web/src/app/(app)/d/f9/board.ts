export const COLUMNS = ["todo", "doing", "done"] as const;
export type Column = (typeof COLUMNS)[number];

export const COLUMN_LABELS: Record<Column, string> = { todo: "To do", doing: "Doing", done: "Done" };

/** The column a task moves to with ← (-1) or → (+1); null at either end. */
export function neighbour(column: Column, step: -1 | 1): Column | null {
  const index = COLUMNS.indexOf(column) + step;
  return index >= 0 && index < COLUMNS.length ? COLUMNS[index] : null;
}

export const PROJECT_STATUSES = ["lead", "active", "on_hold", "done"] as const;
export type ProjectStatus = (typeof PROJECT_STATUSES)[number];

export const INVOICE_STATUSES = ["draft", "sent", "paid"] as const;
export type InvoiceStatus = (typeof INVOICE_STATUSES)[number];

export function label(value: string): string {
  const text = value.replace(/_/g, " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** Next unused invoice number like "F9-2026-007" for the given year. */
export function nextInvoiceNumber(existing: string[], year: number): string {
  const prefix = `F9-${year}-`;
  const used = existing
    .filter((n) => n.startsWith(prefix))
    .map((n) => Number(n.slice(prefix.length)))
    .filter((n) => Number.isInteger(n) && n > 0);
  const next = (used.length ? Math.max(...used) : 0) + 1;
  return `${prefix}${String(next).padStart(3, "0")}`;
}
