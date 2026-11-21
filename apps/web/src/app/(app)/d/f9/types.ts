import { ApiError } from "@/lib/api";
import { deptApi, type DeptItem } from "@/lib/dept";

import type { Column, InvoiceStatus, ProjectStatus } from "./board";
import type { Stage, Supply } from "./pro";

export const f9 = deptApi("f9");

export type ClientData = {
  contact_name: string;
  email: string | null;
  phone: string | null;
  gstin?: string | null;
  state_code?: string | null;
  address?: string;
  pincode?: string | null;
  payment_terms_days?: number;
  tds_percent?: string;
  country?: string;
};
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
  gst_rate?: number | null;
  supply_type?: Supply | null;
  sac?: string;
  due_on?: string | null;
  currency?: string;
  fx_rate?: string | null;
};

export type DealData = {
  client_id: number;
  service: string;
  value: string;
  stage: Stage;
  probability: number | null;
  expected_close: string | null;
  next_action: string;
  next_action_on: string | null;
  source: string;
  lost_reason: string | null;
  bant: { budget: boolean; authority: boolean; need: boolean; timeline: boolean };
  project_id: number | null;
};
export type MilestoneData = { name: string; percent: number; due: string | null };
export type ProposalData = {
  deal_id: number;
  milestones: MilestoneData[];
  pricing: "fixed" | "tm" | "retainer";
  payment_terms_days: number;
  valid_until: string | null;
  version: number;
};
export type ProfileData = {
  legal_name: string;
  gstin: string | null;
  state_code: string;
  address: string;
  lut_arn: string | null;
  bank_name: string;
  bank_account: string | null;
  bank_ifsc: string | null;
  invoice_prefix: string;
  gst_scheme: "monthly" | "qrmp";
  has_employees_pf: boolean;
  tds_deductor: boolean;
  advance_tax: boolean;
  professional_tax: boolean;
  monthly_revenue_target: string | null;
};
export type ExpenseData = {
  category: string;
  amount: string;
  frequency: string;
  next_on: string;
  vendor: string;
  gst_input: string;
};
export type CashBalanceData = { as_of: string; amount: string };
export type DealItem = DeptItem<DealData>;
export type ProposalItem = DeptItem<ProposalData>;
export type ProfileItem = DeptItem<ProfileData>;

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

/** Copy text to the clipboard; false when the browser refuses. */
export async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}

export function statusTone(status: string): string {
  if (status === "overdue" || status === "lost" || status === "90+" || status === "61-90") return "bg-accent-soft text-danger";
  if (status === "due_soon" || status === "31-60") return "bg-accent-soft text-warning";
  if (status === "active" || status === "paid" || status === "filed" || status === "won" || status === "current")
    return "bg-accent-soft text-success";
  if (status === "sent" || status === "on_hold") return "bg-accent-soft text-warning";
  if (status === "done") return "bg-background text-muted";
  return "bg-accent-soft text-accent";
}
