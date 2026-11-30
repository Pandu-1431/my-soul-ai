"use client";

import { useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Card, cx, Empty, ErrorText, inputClass, Spinner } from "@/components/ui";
import { useApi } from "@/lib/use-api";

import { brandLabel, newKit } from "./brand";
import { BrandPanel } from "./brand-panel";
import { BriefsPanel } from "./briefs-panel";
import { CalendarPanel } from "./calendar-panel";
import { DesignsPanel } from "./designs-panel";
import { type BrandKitData, type BrandKitItem, creative } from "./types";
import { WritingPanel } from "./writing";

const TABS = [
  { id: "calendar", label: "Calendar" },
  { id: "briefs", label: "Briefs" },
  { id: "designs", label: "Designs" },
  { id: "brand", label: "Brand kit" },
  { id: "writing", label: "Writing" },
] as const;
type Tab = (typeof TABS)[number]["id"];
const NEEDS_BRAND: Tab[] = ["calendar", "briefs", "designs"];
const ACTIVE_KEY = "creative.activeBrand";

function storedBrand(): number | null {
  try {
    const value = typeof window === "undefined" ? null : window.localStorage.getItem(ACTIVE_KEY);
    return value ? Number(value) : null;
  } catch {
    return null;
  }
}

function remember(id: number | null) {
  try {
    if (id === null) window.localStorage.removeItem(ACTIVE_KEY);
    else window.localStorage.setItem(ACTIVE_KEY, String(id));
  } catch {
    // storage unavailable (private mode): the choice just isn't remembered
  }
}

export default function CreativePage() {
  const kits = useApi(() => creative.list<BrandKitData>({ kind: "brand_kit" }));
  const [chosen, setChosen] = useState<number | "new" | null>(storedBrand);
  const [tab, setTab] = useState<Tab>("calendar");
  const list = (kits.data ?? []) as BrandKitItem[];
  const active = chosen === "new" ? null : (list.find((k) => k.id === chosen) ?? list[0] ?? null);
  const creating = chosen === "new" || (kits.data !== undefined && list.length === 0);

  function choose(value: string) {
    if (value === "new") {
      setChosen("new");
      setTab("brand");
      return;
    }
    setChosen(Number(value));
    remember(Number(value));
  }

  return (
    <>
      <PageHeader
        title="Creative Studio"
        subtitle="Brand kits, briefs, on-brand designs and the content calendar for F9 Tech, the NGO and your personal brand."
      />
      <div className="flex flex-col gap-4 px-4 pb-8 md:px-8">
        <div className="flex flex-wrap items-center gap-2">
          <label className="flex min-w-0 items-center gap-2 text-sm">
            <span className="text-muted">Brand</span>
            <select
              className={cx(inputClass, "w-auto")}
              value={creating ? "new" : (active?.id ?? "")}
              onChange={(e) => choose(e.target.value)}
              aria-label="Active brand"
            >
              {list.map((k) => (
                <option key={k.id} value={k.id}>
                  {k.title} ({brandLabel(k.data.brand)})
                </option>
              ))}
              <option value="new">+ New brand kit</option>
            </select>
          </label>
          {active && !creating && (
            <span className="flex gap-1">
              {active.data.palette.slice(0, 5).map((p, i) => (
                <span key={i} className="h-5 w-5 rounded-full border border-border" style={{ background: p.hex }} title={p.name} />
              ))}
            </span>
          )}
        </div>
        <nav className="flex gap-1 overflow-x-auto border-b border-border" aria-label="Creative Studio sections">
          {TABS.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id)}
              className={cx(
                "shrink-0 border-b-2 px-3 py-2 text-sm font-medium",
                tab === t.id ? "border-accent text-accent" : "border-transparent text-muted hover:text-foreground",
              )}
              aria-current={tab === t.id ? "page" : undefined}
            >
              {t.label}
            </button>
          ))}
        </nav>
        <ErrorText>{kits.error}</ErrorText>
        {kits.loading && !kits.data && <Spinner label="Loading brand kits" />}
        {kits.data && tab === "writing" && <WritingPanel />}
        {kits.data && tab === "brand" && (
          <BrandPanel
            key={creating ? "new" : active?.id}
            item={creating ? null : active}
            initial={creating || !active ? newKit() : active.data}
            onSaved={(item) => {
              kits.reload();
              setChosen(item?.id ?? null);
              remember(item?.id ?? null);
            }}
          />
        )}
        {kits.data && NEEDS_BRAND.includes(tab) && (creating || !active) && (
          <Card>
            <Empty>Create a brand kit first: colours, fonts, voice, pillars and cadence. Open the Brand kit tab.</Empty>
          </Card>
        )}
        {kits.data && !creating && active && tab === "calendar" && <CalendarPanel kit={active} />}
        {kits.data && !creating && active && tab === "briefs" && <BriefsPanel kit={active} />}
        {kits.data && !creating && active && tab === "designs" && <DesignsPanel kit={active} />}
      </div>
    </>
  );
}
