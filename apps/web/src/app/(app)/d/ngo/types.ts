import { ApiError } from "@/lib/api";
import { deptApi, type DeptItem } from "@/lib/dept";

import type { EventType, ProposalStatus } from "./logic";

export const ngo = deptApi("ngo");

export type VolunteerData = { name: string; phone: string | null; skills: string[]; available_weekends: boolean };
export type EventData = {
  type: EventType;
  location: string;
  starts_at: string;
  hours: string;
  needed: number;
  volunteer_ids: number[];
};
export type ProposalData = { company: string; ask_amount: string; purpose: string; proposal_status: ProposalStatus };

export type VolunteerItem = DeptItem<VolunteerData>;
export type EventItem = DeptItem<EventData>;
export type ProposalItem = DeptItem<ProposalData>;

export function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

export const badge = "rounded-full px-2 py-0.5 text-[11px] font-medium";
