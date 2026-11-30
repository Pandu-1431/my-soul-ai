import { ApiError } from "@/lib/api";
import { deptApi, type DeptItem } from "@/lib/dept";

import type { Column, InvoiceStatus, ProjectStatus } from "./board";

export const f9 = deptApi("f9");

export type ClientData = { contact_name: string; email: string | null; phone: string | null };
export type ProjectData = { client_id: number; status: ProjectStatus; budget: string | null };
export type TaskData = { project_id: number; column: Column };
export type LineData = { description: string; quantity: string; rate: string };
export type InvoiceData = {
  client_id: number;
  number: string;
  issued_on: string;
  items: LineData[];
  tax_percent: string;
  invoice_status: InvoiceStatus;
  paid_on: string | null;
};

export type ClientItem = DeptItem<ClientData>;
export type ProjectItem = DeptItem<ProjectData>;
export type TaskItem = DeptItem<TaskData>;
export type InvoiceItem = DeptItem<InvoiceData>;

export function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

/** Today's date in India as "YYYY-MM-DD" (for <input type="date"> defaults). */
export function indiaToday(now: Date = new Date()): string {
  return now.toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
}

export const badge = "rounded-full px-2 py-0.5 text-[11px] font-medium";

export function statusTone(status: string): string {
  if (status === "active" || status === "paid") return "bg-accent-soft text-success";
  if (status === "sent" || status === "on_hold") return "bg-accent-soft text-warning";
  if (status === "done") return "bg-background text-muted";
  return "bg-accent-soft text-accent";
}
