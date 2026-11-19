"use client";

import { useState } from "react";

import { api, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { Card, cx } from "./ui";

type SettingKey = keyof Schemas["UserSettings"];

/** An on/off switch bound to one of the owner's settings (/api/settings). */
export function SettingSwitch({
  setting,
  title,
  on: onText,
  off: offText,
}: {
  setting: SettingKey;
  title: string;
  on: string;
  off: string;
}) {
  const settings = useApi(() => unwrap(api.GET("/api/settings")));
  const [saving, setSaving] = useState(false);
  const value = settings.data?.[setting] ?? false;

  async function toggle() {
    setSaving(true);
    await api.PATCH("/api/settings", { body: { [setting]: !value } });
    settings.reload();
    setSaving(false);
  }

  return (
    <Card>
      <div className="flex items-center gap-4">
        <div className="flex-1 text-sm">
          <div className="font-medium">{title}</div>
          <p className="mt-0.5 text-muted">{value ? onText : offText}</p>
        </div>
        <button
          role="switch"
          aria-checked={value}
          aria-label={title}
          disabled={saving || settings.loading}
          onClick={() => void toggle()}
          className={cx(
            "relative h-7 w-12 shrink-0 rounded-full transition-colors disabled:opacity-50",
            value ? "bg-accent" : "bg-border",
          )}
        >
          <span className={cx("absolute top-1 h-5 w-5 rounded-full bg-white transition-all", value ? "left-6" : "left-1")} />
        </button>
      </div>
    </Card>
  );
}

export function MemorySharingSwitch() {
  return (
    <SettingSwitch
      setting="share_memories_with_ai"
      title="Share memories with the AI"
      on="On: relevant memories are sent to the AI provider (Gemini) with your question."
      off="Off: memories stay in MY SOUL AI. Chat still shows which ones matched, but the AI never sees them."
    />
  );
}

export function AiRoutingSwitch() {
  return (
    <SettingSwitch
      setting="ai_routing"
      title="Let the AI choose the department"
      on="On: when no keyword matches, the AI picks the department (one extra AI request, only with real AI)."
      off="Off: questions without a matching keyword go to the Central Brain."
    />
  );
}
