/**
 * Record shapes stored in department items (mirrors app/depts/creative/schemas.py).
 * Items are generic JSON in the API schema, so these are written by hand.
 */

import { ApiError } from "@/lib/api";
import { deptApi, type DeptItem } from "@/lib/dept";

export const creative = deptApi("creative");

export type BrandName = "f9tech" | "ngo" | "personal" | "other";
export type Role = "primary" | "secondary" | "accent" | "text" | "background";
export type Channel = "instagram" | "linkedin" | "x" | "youtube_shorts" | "facebook" | "whatsapp_status";
export type PaletteColor = { name: string; hex: string; role: Role };

export type BrandKitData = {
  brand: BrandName;
  palette: PaletteColor[];
  fonts: { heading: string; body: string; indic: string };
  type_scale_ratio: number;
  voice: { adjectives: string[]; do: string[]; dont: string[] };
  tagline: string;
  logo_svg: string;
  handles: Record<string, string>;
  pillars: { name: string; target_share: number }[];
  cadence: Partial<Record<Channel, number>>;
};

export type Objective = "awareness" | "engagement" | "signups" | "donations" | "attendance";
export type BriefData = {
  brand_id: number;
  objective: Objective;
  audience: string;
  key_message: string;
  proof_points: string[];
  mandatories: string[];
  channels: Channel[];
  cta: string;
  success_metric: string;
};

export type TemplateName =
  | "event_poster"
  | "quote_card"
  | "announcement"
  | "carousel_slide"
  | "yt_thumbnail"
  | "story"
  | "certificate";
export type Size =
  | "ig_square_1080x1080"
  | "ig_portrait_1080x1350"
  | "story_1080x1920"
  | "yt_thumb_1280x720"
  | "a4_portrait"
  | "a4_landscape"
  | "linkedin_1200x627";
export type DesignFieldsData = {
  headline: string;
  subhead: string;
  body: string;
  date: string;
  venue: string;
  cta: string;
  footer: string;
};
export type DesignData = {
  template: TemplateName;
  size: Size;
  brand_id: number | null;
  fields: DesignFieldsData;
  image_asset_id: number | null;
  color_overrides: Partial<Record<Role, string>>;
  ai_generated: boolean;
  alt_text: string;
};

export type Stage = "idea" | "brief" | "draft" | "design" | "review" | "scheduled" | "published";
export type PostFormat = "poster" | "video" | "carousel" | "caption" | "certificate_batch";
export type PostData = {
  brand_id: number | null;
  channel: Channel;
  format: PostFormat;
  pillar: string;
  stage: Stage;
  brief_id: number | null;
  draft_id: number | null;
  design_id: number | null;
  caption: string;
  hashtags: string[];
  alt_text: string;
  ai_generated: boolean;
  post_url: string;
  metrics: Record<string, number>;
};
export type ObservanceData = { date: string; brands: BrandName[] };

export type BrandKitItem = DeptItem<BrandKitData>;
export type BriefItem = DeptItem<BriefData>;
export type DesignItem = DeptItem<DesignData>;
export type PostItem = DeptItem<PostData>;

export function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

export const chip = "rounded-full px-2 py-0.5 text-[11px] font-medium";
