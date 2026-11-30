"use client";

import { useState } from "react";
import { createPortal } from "react-dom";

import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner } from "@/components/ui";
import { api, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { roleColors } from "./brand";
import { FIELD_LIMITS, LAYOUTS, liveChecks, renderSvg, SIZES, svgDataUrl, TEMPLATES } from "./poster";
import {
  type BrandKitItem,
  type BriefData,
  chip,
  creative,
  type DesignData,
  type DesignFieldsData,
  type DesignItem,
  message,
  type Role,
} from "./types";
import { Select } from "./writing";

const FIELD_LABELS: Record<keyof DesignFieldsData, string> = {
  headline: "Headline",
  subhead: "Subhead",
  body: "Body",
  date: "Date",
  venue: "Venue",
  cta: "Call to action",
  footer: "Footer",
};

function printCss(size: DesignData["size"]): string {
  const page = size === "a4_landscape" ? "A4 landscape" : "A4 portrait";
  return `
.design-print-root { display: none; }
@media print {
  @page { size: ${page}; margin: 0; }
  body > *:not(.design-print-root) { display: none !important; }
  .design-print-root { display: flex !important; align-items: center; justify-content: center; height: 100vh; }
  .design-print-root img { max-width: 100%; max-height: 100vh; }
}`;
}

function blankDesign(kit: BrandKitItem): DesignData {
  return {
    template: "event_poster",
    size: "a4_portrait",
    brand_id: kit.id,
    fields: { headline: "", subhead: "", body: "", date: "", venue: "", cta: "", footer: kit.data.tagline },
    image_asset_id: null,
    color_overrides: {},
    ai_generated: false,
    alt_text: "",
  };
}

/** Render the SVG onto a canvas and download it as PNG (1× or 2×). */
async function downloadPng(svg: string, width: number, height: number, scale: number, name: string) {
  const url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
  try {
    const img = new Image();
    await new Promise<void>((resolve, reject) => {
      img.onload = () => resolve();
      img.onerror = () => reject(new Error("render failed"));
      img.src = url;
    });
    const canvas = document.createElement("canvas");
    canvas.width = width * scale;
    canvas.height = height * scale;
    const ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("no canvas");
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/png"));
    if (!blob) throw new Error("export failed");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${name.replace(/[^\w-]+/g, "_") || "design"}@${scale}x.png`;
    a.click();
    URL.revokeObjectURL(a.href);
  } finally {
    URL.revokeObjectURL(url);
  }
}

function Editor({ kit, item, onDone }: { kit: BrandKitItem; item: DesignItem | null; onDone: () => void }) {
  const [title, setTitle] = useState(item?.title ?? "");
  const [design, setDesign] = useState<DesignData>(item?.data ?? blankDesign(kit));
  const [saved, setSaved] = useState<DesignItem | null>(item);
  const [issues, setIssues] = useState<Schemas["CheckOut"] | null>(null);
  const [briefId, setBriefId] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [printing, setPrinting] = useState(false);
  const briefs = useApi(() => creative.list<BriefData>({ kind: "brief" }));
  const svg = renderSvg(design, kit.data);
  const src = svgDataUrl(svg);
  const layout = LAYOUTS[design.size];
  const live = liveChecks(design, kit.data);
  const colors = roleColors(kit.data.palette, design.color_overrides);
  const set = (changes: Partial<DesignData>) => {
    setDesign((d) => ({ ...d, ...changes }));
    setIssues(null);
  };
  const setField = (key: keyof DesignFieldsData, value: string) => set({ fields: { ...design.fields, [key]: value } });

  async function save(): Promise<DesignItem | null> {
    setBusy(true);
    setError("");
    try {
      const name = title.trim() || design.fields.headline.trim().slice(0, 60) || "Untitled design";
      const out = (
        saved
          ? await creative.update<DesignData>(saved.id, { title: name, data: design })
          : await creative.create<DesignData>({ kind: "design", title: name, data: design })
      ) as DesignItem;
      setSaved(out);
      return out;
    } catch (err) {
      setError(message(err, "Could not save the design"));
      return null;
    } finally {
      setBusy(false);
    }
  }

  async function check() {
    const out = await save();
    if (!out) return;
    try {
      setIssues(await unwrap(api.POST("/api/d/creative/designs/{item_id}/check", { params: { path: { item_id: out.id } } })));
    } catch (err) {
      setError(message(err, "Could not run the checks"));
    }
  }

  async function fill() {
    if (!briefId) return;
    setNote("");
    setError("");
    try {
      const out = await unwrap(api.POST("/api/d/creative/designs/fill", { body: { brief_id: Number(briefId), template: design.template } }));
      set({ fields: { ...design.fields, ...out.fields } as DesignFieldsData });
      setNote(out.connected ? "Filled by AI — check every fact." : out.note || "Filled from the brief with [placeholders].");
    } catch (err) {
      setError(message(err, "Could not fill from the brief"));
    }
  }

  function print() {
    setPrinting(true);
    window.setTimeout(() => {
      window.print();
      setPrinting(false);
    }, 50);
  }

  const kitBriefs = (briefs.data ?? []).filter((b) => b.data.brand_id === kit.id);

  return (
    <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <Card title={saved ? `Design: ${saved.title}` : "New design"} className="min-w-0">
        <div className="flex flex-col gap-3">
          <Field label="Name">
            <Input value={title} maxLength={300} onChange={(e) => setTitle(e.target.value)} />
          </Field>
          <div className="grid gap-3 sm:grid-cols-2">
            <Select
              label="Template"
              value={design.template}
              options={TEMPLATES}
              onChange={(template) => set({ template, size: TEMPLATES.find((t) => t.value === template)?.size ?? design.size })}
            />
            <Select label="Size" value={design.size} options={SIZES} onChange={(size) => set({ size })} />
          </div>
          {kitBriefs.length > 0 && (
            <div className="flex flex-wrap items-end gap-2">
              <div className="min-w-40 flex-1">
                <Field label="Fill from brief">
                  <select className={inputClass} value={briefId} onChange={(e) => setBriefId(e.target.value)}>
                    <option value="">Choose a brief…</option>
                    {kitBriefs.map((b) => (
                      <option key={b.id} value={b.id}>
                        {b.title}
                      </option>
                    ))}
                  </select>
                </Field>
              </div>
              <Button type="button" variant="ghost" disabled={!briefId} onClick={() => void fill()}>
                Fill
              </Button>
            </div>
          )}
          {note && <p className="text-xs text-warning">{note}</p>}
          {(Object.keys(FIELD_LABELS) as (keyof DesignFieldsData)[]).map((key) => (
            <Field key={key} label={`${FIELD_LABELS[key]} (${FIELD_LIMITS[key] - design.fields[key].length} left)`}>
              {key === "body" ? (
                <textarea rows={3} className={inputClass} maxLength={FIELD_LIMITS[key]} value={design.fields[key]} onChange={(e) => setField(key, e.target.value)} />
              ) : (
                <Input maxLength={FIELD_LIMITS[key]} value={design.fields[key]} onChange={(e) => setField(key, e.target.value)} />
              )}
            </Field>
          ))}
          <Field label="Alt text (what the image shows, for screen readers)">
            <textarea rows={2} className={inputClass} maxLength={300} value={design.alt_text} onChange={(e) => set({ alt_text: e.target.value })} />
          </Field>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={design.ai_generated} onChange={(e) => set({ ai_generated: e.target.checked })} />
            Contains AI-generated imagery (add an &quot;AI-generated&quot; label, e.g. in the footer)
          </label>
          <div className="flex flex-wrap gap-3 text-sm">
            {(["background", "primary", "accent"] as Role[]).map((role) => (
              <label key={role} className="flex items-center gap-1">
                <input
                  type="color"
                  aria-label={`${role} colour`}
                  value={colors[role]}
                  onChange={(e) => set({ color_overrides: { ...design.color_overrides, [role]: e.target.value.toUpperCase() } })}
                />
                {role}
              </label>
            ))}
            {Object.keys(design.color_overrides).length > 0 && (
              <button type="button" className="text-xs text-accent underline" onClick={() => set({ color_overrides: {} })}>
                Reset to brand colours
              </button>
            )}
          </div>
          <ErrorText>{error}</ErrorText>
          <div className="flex flex-wrap gap-2">
            <Button type="button" disabled={busy} onClick={() => void save().then((d) => d && onDone())}>
              {busy ? "Saving…" : "Save"}
            </Button>
            <Button type="button" variant="ghost" disabled={busy} onClick={() => void check()}>
              Save & check
            </Button>
            <Button type="button" variant="ghost" onClick={onDone}>
              Close
            </Button>
          </div>
        </div>
      </Card>
      <div className="flex min-w-0 flex-col gap-4">
        <Card title="Preview">
          {/* eslint-disable-next-line @next/next/no-img-element -- a local data: URI, not an optimisable image */}
          <img src={src} alt={design.alt_text || "Design preview"} className="h-auto w-full rounded border border-border" />
          <p className="mt-1 text-xs text-muted">
            {layout.width}×{layout.height} px. Exports use system fonts where brand web fonts cannot be embedded.
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            {[1, 2].map((scale) => (
              <Button
                key={scale}
                type="button"
                variant="ghost"
                onClick={() =>
                  void downloadPng(svg, layout.width, layout.height, scale, title || "design").catch(() => setError("Could not export PNG"))
                }
              >
                PNG {scale}×
              </Button>
            ))}
            <Button type="button" variant="ghost" onClick={print}>
              Print / PDF
            </Button>
          </div>
          {printing &&
            createPortal(
              <div className="design-print-root">
                <style>{printCss(design.size)}</style>
                {/* eslint-disable-next-line @next/next/no-img-element -- print copy of the local preview */}
                <img src={src} alt={design.alt_text} />
              </div>,
              document.body,
            )}
        </Card>
        <Card title="Checks">
          <ul className="flex flex-col gap-1 text-sm">
            <li className={live.contrast >= live.minimum ? "text-success" : "text-danger"}>
              Headline contrast {live.contrast}:1 (needs {live.minimum}:1)
            </li>
            <li className={live.fit.fits ? "text-success" : "text-danger"}>
              Headline needs {live.fit.lines} of {live.fit.maxLines} lines
            </li>
          </ul>
          {issues && (
            <div className="mt-2">
              {issues.issues.length === 0 ? (
                <p className="text-sm text-success">All checks pass. Ready for review.</p>
              ) : (
                <ul className="flex flex-col gap-1 text-sm">
                  {issues.issues.map((i) => (
                    <li key={i.code} className={i.severity === "error" ? "text-danger" : "text-warning"}>
                      {i.message}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
          {!issues && <p className="mt-2 text-xs text-muted">“Save & check” also checks alt text, licence, AI label and consent.</p>}
        </Card>
      </div>
    </div>
  );
}

export function DesignsPanel({ kit }: { kit: BrandKitItem }) {
  const designs = useApi(() => creative.list<DesignData>({ kind: "design" }));
  const [editing, setEditing] = useState<DesignItem | "new" | null>(null);
  const mine = (designs.data ?? []).filter((d) => d.data.brand_id === kit.id) as DesignItem[];

  if (editing) {
    return (
      <Editor
        key={editing === "new" ? "new" : editing.id}
        kit={kit}
        item={editing === "new" ? null : editing}
        onDone={() => {
          setEditing(null);
          designs.reload();
        }}
      />
    );
  }

  async function remove(d: DesignItem) {
    if (!window.confirm(`Delete "${d.title}"?`)) return;
    await creative.remove(d.id).catch(() => undefined);
    designs.reload();
  }

  return (
    <Card
      title={`Designs for ${kit.title}`}
      action={
        <Button type="button" onClick={() => setEditing("new")}>
          + Design
        </Button>
      }
    >
      <ErrorText>{designs.error}</ErrorText>
      {designs.loading && !designs.data && <Spinner />}
      {designs.data && mine.length === 0 && <Empty>No designs yet. Start from a template.</Empty>}
      <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
        {mine.map((d) => (
          <li key={d.id} className="flex min-w-0 flex-col gap-1">
            <button type="button" onClick={() => setEditing(d)} className="text-left">
              {/* eslint-disable-next-line @next/next/no-img-element -- local data: URI thumbnail */}
              <img src={svgDataUrl(renderSvg(d.data, kit.data))} alt={d.data.alt_text || d.title} className="w-full rounded border border-border" />
              <span className="mt-1 block truncate text-sm font-medium">{d.title}</span>
            </button>
            <div className="flex items-center justify-between gap-1">
              <span className={cx(chip, "bg-accent-soft text-accent")}>{TEMPLATES.find((t) => t.value === d.data.template)?.label}</span>
              <Button type="button" variant="danger" onClick={() => void remove(d)} aria-label={`Delete ${d.title}`}>
                ✕
              </Button>
            </div>
          </li>
        ))}
      </ul>
    </Card>
  );
}
