import { ApiError } from "@/lib/api";
import { deptApi, type DeptItem } from "@/lib/dept";

import type { EventType, ProposalStatus } from "./logic";

export const ngo = deptApi("ngo");

export type Stage = "applied" | "onboarded" | "active" | "inactive" | "exited";
export const STAGES: Stage[] = ["applied", "onboarded", "active", "inactive", "exited"];
export const BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"] as const;

export type VolunteerData = {
  name: string;
  phone: string | null;
  skills: string[];
  available_weekends: boolean;
  // Consent and safety (optional; older records have none of these)
  email?: string | null;
  dob?: string | null;
  guardian_name?: string | null;
  guardian_consent_on?: string | null;
  emergency_contact?: string | null;
  blood_group?: string | null;
  last_donation_on?: string | null;
  sex?: "f" | "m" | "x" | null;
  stage?: Stage;
  consent_version?: string | null;
  consent_on?: string | null;
  safeguarding_trained_on?: string | null;
};
export type EventData = {
  type: EventType;
  location: string;
  starts_at: string;
  hours: string;
  needed: number;
  volunteer_ids: number[];
  programme_id?: number | null;
  outputs?: Record<string, string | number | null> | null;
  permissions?: { authority: string; status: string; ref?: string | null }[];
  checklist?: { item: string; done: boolean }[];
  lat?: number | null;
  lon?: number | null;
};
export type ProposalData = { company: string; ask_amount: string; purpose: string; proposal_status: ProposalStatus };

export type VolunteerItem = DeptItem<VolunteerData>;
export type EventItem = DeptItem<EventData>;
export type ProposalItem = DeptItem<ProposalData>;

export function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

export const badge = "rounded-full px-2 py-0.5 text-[11px] font-medium";

export const LEGAL_FORMS = ["trust", "society", "section8"] as const;
export type LegalForm = (typeof LEGAL_FORMS)[number];
export const FORM_LABELS: Record<LegalForm, string> = {
  trust: "Public trust",
  society: "Society",
  section8: "Section 8 company",
};

export const sourceNote = (source: string) =>
  source === "ai" ? "Written by AI: check before use" : "Built-in text (AI not connected)";
