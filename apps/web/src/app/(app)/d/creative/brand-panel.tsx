"use client";

import { type FormEvent, useState } from "react";

import { Button, Card, cx, ErrorText, Field, Input, inputClass } from "@/components/ui";
import { api, unwrap } from "@/lib/api";

import {
  BRANDS,
  CHANNELS,
  contrast,
  googleFontsUrl,
  isHex,
  linesToList,
  pillarsOk,
  pillarTotal,
  ROLES,
  typeScale,
} from "./brand";
import { Select } from "./writing";
import { type BrandKitData, type BrandKitItem, type Channel, creative, message, type Role } from "./types";

const SAMPLE = "Aa Bb 123 · తెలుగు నమూనా · हिंदी नमूना";

function ContrastChecker() {
  const [fg, setFg] = useState("#FFFFFF");
  const [bg, setBg] = useState("#0047AB");
  const ok = isHex(fg) && isHex(bg);
  const result = ok ? contrast(fg, bg) : null;
  return (
    <Card title="Contrast checker">
      <div className="grid grid-cols-2 gap-3">
        <Field label="Text colour">
          <Input value={fg} maxLength={7} onChange={(e) => setFg(e.target.value)} />
        </Field>
        <Field label="Background">
          <Input value={bg} maxLength={7} onChange={(e) => setBg(e.target.value)} />
        </Field>
      </div>
      {result ? (
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <span className="rounded-lg px-4 py-2 text-lg font-semibold" style={{ color: fg, background: bg }}>
            Sample text
          </span>
          <span className="text-2xl font-semibold tabular-nums">{result.ratio}:1</span>
          <span className="flex flex-wrap gap-1 text-xs">
            <Pass ok={result.aa_normal} label="AA text" />
            <Pass ok={result.aa_large} label="AA large" />
            <Pass ok={result.aaa_normal} label="AAA" />
          </span>
        </div>
      ) : (
        <p className="mt-2 text-sm text-danger">Use #RRGGBB colours.</p>
      )}
    </Card>
  );
}

function Pass({ ok, label }: { ok: boolean; label: string }) {
  return (
    <span className={cx("rounded-full px-2 py-0.5 font-medium", ok ? "bg-success/15 text-success" : "bg-danger/15 text-danger")}>
      {ok ? "✓" : "✗"} {label}
    </span>
  );
}

/** Every palette colour as text on every other one (computed live; same maths as the API). */
function Matrix({ kit }: { kit: BrandKitData }) {
  const colors = kit.palette.filter((p) => isHex(p.hex));
  if (colors.length < 2) return <p className="text-sm text-muted">Add two or more colours to see the matrix.</p>;
  return (
    <div className="overflow-x-auto">
      <table className="text-xs">
        <thead>
          <tr>
            <th className="p-1 text-left text-muted">text ↓ / bg →</th>
            {colors.map((bg, i) => (
              <th key={i} className="p-1 font-medium break-words">
                {bg.name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {colors.map((fg, i) => (
            <tr key={i}>
              <th className="p-1 text-left font-medium">{fg.name}</th>
              {colors.map((bg, j) => {
                if (i === j) return <td key={j} className="p-1 text-center text-muted">—</td>;
                const c = contrast(fg.hex, bg.hex);
                return (
                  <td key={j} className="p-1">
                    <span
                      className={cx(
                        "block rounded px-1.5 py-1 text-center tabular-nums ring-2",
                        c.aa_normal ? "ring-success" : c.aa_large ? "ring-warning" : "ring-danger",
                      )}
                      style={{ color: fg.hex, background: bg.hex }}
                      title={c.aa_normal ? "AA pass" : c.aa_large ? "Large text only" : "Fails"}
                    >
                      {c.ratio}
                    </span>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-1 text-xs text-muted">Green ring: AA for body text (≥ 4.5). Amber: large text only (≥ 3). Red: fails.</p>
    </div>
  );
}

function VoiceSuggest({ kitId, onUse }: { kitId: number; onUse: (v: BrandKitData["voice"]) => void }) {
  const [samples, setSamples] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function suggest() {
    setBusy(true);
    setError("");
    setNote("");
    try {
      const list = samples.split(/\n-{3,}\n/).map((s) => s.trim()).filter(Boolean).slice(0, 3);
      const out = await unwrap(
        api.POST("/api/d/creative/brand/{item_id}/voice", { params: { path: { item_id: kitId } }, body: { samples: list } }),
      );
      if (out.connected) onUse({ adjectives: out.adjectives ?? [], do: out.do ?? [], dont: out.dont ?? [] });
      setNote(out.connected ? "Suggestion applied to the form below. Review, then save." : out.note || "No suggestion.");
    } catch (err) {
      setError(message(err, "Could not suggest a voice"));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="flex flex-col gap-2">
      <Field label="Suggest from up to 3 sample posts (separate them with a line of ---)">
        <textarea rows={4} className={inputClass} value={samples} maxLength={6800} onChange={(e) => setSamples(e.target.value)} />
      </Field>
      <ErrorText>{error}</ErrorText>
      {note && <p className="text-xs text-warning">{note}</p>}
      <Button type="button" variant="ghost" disabled={busy || !samples.trim()} onClick={() => void suggest()}>
        {busy ? "Thinking…" : "Suggest voice"}
      </Button>
    </div>
  );
}

export function BrandPanel({
  item,
  initial,
  onSaved,
}: {
  item: BrandKitItem | null;
  initial: BrandKitData;
  onSaved: (item: BrandKitItem | null) => void;
}) {
  const [kit, setKit] = useState<BrandKitData>(initial);
  const [title, setTitle] = useState(item?.title ?? "");
  const [doText, setDoText] = useState(initial.voice.do.join("\n"));
  const [dontText, setDontText] = useState(initial.voice.dont.join("\n"));
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (changes: Partial<BrandKitData>) => setKit((k) => ({ ...k, ...changes }));
  const scale = typeScale(16, kit.type_scale_ratio);
  const fontsUrl = googleFontsUrl([kit.fonts.heading, kit.fonts.body, kit.fonts.indic]);
  const sharesOk = pillarsOk(kit.pillars);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const data: BrandKitData = { ...kit, voice: { ...kit.voice, do: linesToList(doText, 6), dont: linesToList(dontText, 6) } };
    const name = title.trim() || BRANDS.find((b) => b.value === kit.brand)?.label || kit.brand;
    try {
      const saved = item
        ? await creative.update<BrandKitData>(item.id, { title: name, data })
        : await creative.create<BrandKitData>({ kind: "brand_kit", title: name, data });
      onSaved(saved as BrandKitItem);
    } catch (err) {
      setError(message(err, "Could not save the brand kit"));
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (!item || !window.confirm(`Delete the brand kit "${item.title}"?`)) return;
    try {
      await creative.remove(item.id);
      onSaved(null);
    } catch (err) {
      setError(message(err, "Could not delete"));
    }
  }

  function setPalette(i: number, changes: Partial<BrandKitData["palette"][number]>) {
    set({ palette: kit.palette.map((p, j) => (j === i ? { ...p, ...changes } : p)) });
  }

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_1fr]">
      <form onSubmit={save} className="flex min-w-0 flex-col gap-4">
        <Card title={item ? `Brand kit: ${item.title}` : "New brand kit"}>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Name">
              <Input value={title} maxLength={300} placeholder="F9 Tech" onChange={(e) => setTitle(e.target.value)} />
            </Field>
            <Select label="Brand" value={kit.brand} options={BRANDS} onChange={(brand) => set({ brand })} />
          </div>
          <div className="mt-3">
            <Field label="Tagline">
              <Input value={kit.tagline} maxLength={120} onChange={(e) => set({ tagline: e.target.value })} />
            </Field>
          </div>
        </Card>

        <Card
          title="Palette"
          action={
            <Button
              type="button"
              variant="ghost"
              disabled={kit.palette.length >= 8}
              onClick={() => set({ palette: [...kit.palette, { name: "New colour", hex: "#888888", role: "accent" }] })}
            >
              + Colour
            </Button>
          }
        >
          <ul className="flex flex-col gap-2">
            {kit.palette.map((p, i) => (
              <li key={i} className="grid grid-cols-[2.5rem_1fr_6.5rem] items-center gap-2 sm:grid-cols-[2.5rem_1fr_6.5rem_7rem_auto]">
                <input
                  type="color"
                  aria-label={`${p.name} colour`}
                  className="h-10 w-10 rounded border border-border"
                  value={isHex(p.hex) ? p.hex : "#000000"}
                  onChange={(e) => setPalette(i, { hex: e.target.value.toUpperCase() })}
                />
                <Input aria-label="Colour name" value={p.name} maxLength={40} onChange={(e) => setPalette(i, { name: e.target.value })} />
                <Input
                  aria-label="Hex"
                  value={p.hex}
                  maxLength={7}
                  className={cx(!isHex(p.hex) && "border-danger")}
                  onChange={(e) => setPalette(i, { hex: e.target.value })}
                />
                <select
                  aria-label="Role"
                  className={inputClass}
                  value={p.role}
                  onChange={(e) => setPalette(i, { role: e.target.value as Role })}
                >
                  {ROLES.map((r) => (
                    <option key={r}>{r}</option>
                  ))}
                </select>
                <Button
                  type="button"
                  variant="danger"
                  disabled={kit.palette.length <= 1}
                  onClick={() => set({ palette: kit.palette.filter((_, j) => j !== i) })}
                >
                  Remove
                </Button>
              </li>
            ))}
          </ul>
        </Card>

        <Card title="Type">
          <link rel="stylesheet" href={fontsUrl} precedence="default" />
          <div className="grid gap-3 sm:grid-cols-3">
            {(["heading", "body", "indic"] as const).map((key) => (
              <Field key={key} label={`${key[0].toUpperCase()}${key.slice(1)} font`}>
                <Input
                  value={kit.fonts[key]}
                  maxLength={60}
                  onChange={(e) => set({ fonts: { ...kit.fonts, [key]: e.target.value } })}
                />
              </Field>
            ))}
          </div>
          <div className="mt-3 flex flex-col gap-1">
            <p style={{ fontFamily: `'${kit.fonts.heading}', sans-serif` }} className="text-2xl font-bold break-words">
              {kit.tagline || "Heading preview"}
            </p>
            <p style={{ fontFamily: `'${kit.fonts.body}', sans-serif` }} className="text-sm break-words">
              The quick brown fox jumps over the lazy dog.
            </p>
            <p style={{ fontFamily: `'${kit.fonts.indic}', sans-serif` }} className="text-base break-words">
              {SAMPLE}
            </p>
          </div>
          <div className="mt-3 grid gap-3 sm:grid-cols-[10rem_1fr]">
            <Field label="Type scale ratio">
              <Input
                type="number"
                min={1.1}
                max={1.62}
                step={0.01}
                value={kit.type_scale_ratio}
                onChange={(e) => set({ type_scale_ratio: Number(e.target.value) })}
              />
            </Field>
            <p className="self-end text-xs text-muted">Sizes from 16 px: {scale.join(" · ")} px</p>
          </div>
        </Card>

        <Card title="Voice">
          <Field label="Three adjectives (comma-separated)">
            <Input
              value={kit.voice.adjectives.join(", ")}
              onChange={(e) =>
                set({ voice: { ...kit.voice, adjectives: e.target.value.split(",").map((a) => a.trim()).filter(Boolean).slice(0, 3) } })
              }
            />
          </Field>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            <Field label="Do (one per line, up to 6)">
              <textarea rows={4} className={inputClass} value={doText} onChange={(e) => setDoText(e.target.value)} />
            </Field>
            <Field label="Don't (one per line, up to 6)">
              <textarea rows={4} className={inputClass} value={dontText} onChange={(e) => setDontText(e.target.value)} />
            </Field>
          </div>
          {item && (
            <div className="mt-3">
              <VoiceSuggest
                kitId={item.id}
                onUse={(v) => {
                  set({ voice: { ...kit.voice, adjectives: v.adjectives.slice(0, 3) } });
                  setDoText(v.do.join("\n"));
                  setDontText(v.dont.join("\n"));
                }}
              />
            </div>
          )}
        </Card>

        <Card
          title="Content pillars & cadence"
          action={
            <Button
              type="button"
              variant="ghost"
              disabled={kit.pillars.length >= 8}
              onClick={() => set({ pillars: [...kit.pillars, { name: "", target_share: 0 }] })}
            >
              + Pillar
            </Button>
          }
        >
          <ul className="flex flex-col gap-2">
            {kit.pillars.map((p, i) => (
              <li key={i} className="grid grid-cols-[1fr_5rem_auto] gap-2">
                <Input
                  aria-label="Pillar"
                  placeholder="UPSC learning"
                  maxLength={40}
                  value={p.name}
                  onChange={(e) => set({ pillars: kit.pillars.map((q, j) => (j === i ? { ...q, name: e.target.value } : q)) })}
                />
                <Input
                  aria-label="Target %"
                  type="number"
                  min={0}
                  max={100}
                  value={p.target_share}
                  onChange={(e) =>
                    set({ pillars: kit.pillars.map((q, j) => (j === i ? { ...q, target_share: Number(e.target.value) } : q)) })
                  }
                />
                <Button type="button" variant="danger" onClick={() => set({ pillars: kit.pillars.filter((_, j) => j !== i) })}>
                  ✕
                </Button>
              </li>
            ))}
          </ul>
          {kit.pillars.length > 0 && (
            <p className={cx("mt-2 text-xs", sharesOk ? "text-success" : "text-danger")}>
              Targets add up to {pillarTotal(kit.pillars)}% {sharesOk ? "" : "(must be 100%)"}
            </p>
          )}
          <h3 className="mt-4 mb-2 text-xs font-semibold text-muted">Posts per week</h3>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
            {CHANNELS.map((c) => (
              <Field key={c.value} label={c.label}>
                <Input
                  type="number"
                  min={0}
                  max={21}
                  value={kit.cadence[c.value] ?? 0}
                  onChange={(e) => {
                    const n = Number(e.target.value);
                    const cadence: Partial<Record<Channel, number>> = { ...kit.cadence, [c.value]: n };
                    if (!n) delete cadence[c.value];
                    set({ cadence });
                  }}
                />
              </Field>
            ))}
          </div>
        </Card>

        <Card title="Logo and handles">
          <Field label="Logo SVG (paste the file's text, up to 50 KB)">
            <textarea
              rows={3}
              className={cx(inputClass, "font-mono text-xs")}
              maxLength={50000}
              value={kit.logo_svg}
              onChange={(e) => set({ logo_svg: e.target.value })}
            />
          </Field>
          <div className="mt-3 grid gap-2 sm:grid-cols-2">
            {["instagram", "linkedin", "x", "youtube"].map((h) => (
              <Field key={h} label={h}>
                <Input
                  maxLength={100}
                  value={kit.handles[h] ?? ""}
                  onChange={(e) => {
                    const handles = { ...kit.handles, [h]: e.target.value };
                    if (!e.target.value) delete handles[h];
                    set({ handles });
                  }}
                />
              </Field>
            ))}
          </div>
        </Card>

        <ErrorText>{error}</ErrorText>
        <div className="flex gap-2">
          <Button type="submit" className="flex-1" disabled={busy || !sharesOk || !kit.palette.every((p) => isHex(p.hex))}>
            {busy ? "Saving…" : item ? "Save brand kit" : "Create brand kit"}
          </Button>
          {item && (
            <Button type="button" variant="danger" onClick={() => void remove()}>
              Delete
            </Button>
          )}
        </div>
      </form>
      <div className="flex min-w-0 flex-col gap-4">
        <Card title="Contrast matrix">
          <Matrix kit={kit} />
        </Card>
        <ContrastChecker />
        <Card title="Swatches">
          <div className="flex flex-wrap gap-2">
            {kit.palette.map((p, i) => (
              <div key={i} className="w-20 text-center text-[11px]">
                <div className="h-14 rounded-lg border border-border" style={{ background: isHex(p.hex) ? p.hex : "transparent" }} />
                <div className="mt-1 truncate font-medium">{p.name}</div>
                <div className="text-muted">
                  {p.hex} · {p.role}
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
