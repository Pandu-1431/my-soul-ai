"use client";

import { type FormEvent, useState } from "react";

import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner } from "@/components/ui";
import { api, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { channelLabel, CHANNELS, linesToList } from "./brand";
import { FORMATS, type Format } from "./creative";
import { budgetNotes, missingMandatories, OBJECTIVES } from "./plan";
import { type BrandKitItem, type BriefData, type BriefItem, type Channel, chip, creative, message } from "./types";
import { CopyButton, Select } from "./writing";

type Variant = Schemas["Variant"];

function BriefForm({ kit, onSaved }: { kit: BrandKitItem; onSaved: () => void }) {
  const [title, setTitle] = useState("");
  const [objective, setObjective] = useState<BriefData["objective"]>("awareness");
  const [audience, setAudience] = useState("");
  const [keyMessage, setKeyMessage] = useState("");
  const [proof, setProof] = useState("");
  const [mandatories, setMandatories] = useState("");
  const [channels, setChannels] = useState<Channel[]>(["instagram"]);
  const [cta, setCta] = useState("");
  const [metric, setMetric] = useState("");
  const [deadline, setDeadline] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const data: BriefData = {
      brand_id: kit.id,
      objective,
      audience,
      key_message: keyMessage,
      proof_points: linesToList(proof, 5),
      mandatories: linesToList(mandatories, 8),
      channels,
      cta,
      success_metric: metric,
    };
    try {
      await creative.create<BriefData>({
        kind: "brief",
        title: title.trim() || keyMessage.slice(0, 60),
        data,
        due_at: deadline ? new Date(`${deadline}T18:00:00+05:30`).toISOString() : null,
      });
      setTitle("");
      setKeyMessage("");
      setProof("");
      setMandatories("");
      onSaved();
    } catch (err) {
      setError(message(err, "Could not save the brief"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title={`New brief for ${kit.title}`}>
      <form onSubmit={save} className="flex flex-col gap-3">
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Name">
            <Input value={title} maxLength={300} placeholder="Beach clean-up poster" onChange={(e) => setTitle(e.target.value)} />
          </Field>
          <Select label="Objective" value={objective} options={OBJECTIVES} onChange={setObjective} />
        </div>
        <Field label={`Key message — one idea, no "and" (${140 - keyMessage.length} left)`}>
          <Input required maxLength={140} value={keyMessage} onChange={(e) => setKeyMessage(e.target.value)} />
        </Field>
        <Field label="Audience">
          <Input maxLength={200} value={audience} onChange={(e) => setAudience(e.target.value)} />
        </Field>
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Proof points (one per line, up to 5)">
            <textarea rows={3} className={inputClass} value={proof} onChange={(e) => setProof(e.target.value)} />
          </Field>
          <Field label="Mandatories (one per line: date, logo line, 80G…)">
            <textarea rows={3} className={inputClass} value={mandatories} onChange={(e) => setMandatories(e.target.value)} />
          </Field>
        </div>
        <fieldset className="flex flex-wrap gap-3 text-sm">
          <legend className="mb-1 text-sm text-muted">Channels</legend>
          {CHANNELS.map((c) => (
            <label key={c.value} className="flex items-center gap-1">
              <input
                type="checkbox"
                checked={channels.includes(c.value)}
                onChange={(e) => setChannels(e.target.checked ? [...channels, c.value] : channels.filter((x) => x !== c.value))}
              />
              {c.label}
            </label>
          ))}
        </fieldset>
        <div className="grid gap-3 sm:grid-cols-3">
          <Field label="Call to action">
            <Input maxLength={80} value={cta} onChange={(e) => setCta(e.target.value)} />
          </Field>
          <Field label="Success metric">
            <Input maxLength={120} value={metric} onChange={(e) => setMetric(e.target.value)} />
          </Field>
          <Field label="Deadline">
            <Input type="date" value={deadline} onChange={(e) => setDeadline(e.target.value)} />
          </Field>
        </div>
        <ErrorText>{error}</ErrorText>
        <Button type="submit" disabled={busy || !keyMessage.trim()}>
          {busy ? "Saving…" : "Save brief"}
        </Button>
      </form>
    </Card>
  );
}

function VariantCard({ variant, brief, onUse }: { variant: Variant; brief: BriefItem; onUse: () => Promise<void> }) {
  const [used, setUsed] = useState(false);
  const missing = missingMandatories(brief.data.mandatories, variant.headline ?? "", variant.body ?? "", variant.cta ?? "");
  const text = [variant.headline, variant.body, variant.cta, (variant.hashtags ?? []).join(" ")].filter(Boolean).join("\n\n");
  return (
    <li className="rounded-lg border border-border p-3">
      {variant.label && <p className="mb-1 text-[11px] font-medium text-warning">{variant.label}</p>}
      <p className="font-semibold break-words">{variant.headline}</p>
      <p className="mt-1 text-sm break-words whitespace-pre-wrap">{variant.body}</p>
      <p className="mt-1 text-sm font-medium text-accent break-words">{variant.cta}</p>
      {(variant.hashtags ?? []).length > 0 && <p className="text-xs text-muted">{variant.hashtags?.join(" ")}</p>}
      {variant.alt_text && <p className="mt-1 text-xs text-muted">Alt text: {variant.alt_text}</p>}
      <ul className="mt-2 flex flex-wrap gap-1 text-[11px]">
        {brief.data.mandatories.map((m) => (
          <li key={m} className={cx(chip, missing.includes(m) ? "bg-danger/15 text-danger" : "bg-success/15 text-success")}>
            {missing.includes(m) ? "✗" : "✓"} {m}
          </li>
        ))}
      </ul>
      <ul className="mt-1 flex flex-wrap gap-2 text-[11px] text-muted">
        {budgetNotes(text, brief.data.channels).map((b) => (
          <li key={b.channel} className={cx(b.over && "text-danger", !b.over && b.truncated && "text-warning")}>
            {channelLabel(b.channel)} {b.length} chars{b.over ? " — over the limit" : b.truncated ? " — cut before “more”" : ""}
          </li>
        ))}
      </ul>
      <div className="mt-2 flex flex-wrap gap-2">
        <CopyButton text={text} />
        {used ? (
          <span className="self-center text-xs text-success">Saved to drafts</span>
        ) : (
          <Button
            type="button"
            variant="ghost"
            onClick={() =>
              void onUse().then(() => setUsed(true), () => undefined)
            }
          >
            Use this
          </Button>
        )}
      </div>
    </li>
  );
}

function Variants({ brief }: { brief: BriefItem }) {
  const [format, setFormat] = useState<Format>("caption");
  const [result, setResult] = useState<Schemas["VariantsOut"] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function run() {
    setBusy(true);
    setError("");
    try {
      setResult(
        await unwrap(
          api.POST("/api/d/creative/briefs/{item_id}/variants", {
            params: { path: { item_id: brief.id } },
            body: { format, n: 3 },
          }),
        ),
      );
    } catch (err) {
      setError(message(err, "Could not write variants"));
    } finally {
      setBusy(false);
    }
  }

  async function use(v: Variant, n: number) {
    const body = [v.headline, v.body, v.cta, (v.hashtags ?? []).join(" ")].filter(Boolean).join("\n\n");
    try {
      await creative.create({
        kind: "draft",
        title: `${brief.title} — variant ${n}`.slice(0, 300),
        body,
        data: { format, tone: "friendly", brief: brief.data.key_message, brief_id: brief.id },
      });
    } catch (err) {
      setError(message(err, "Could not save the draft"));
      throw err;
    }
  }

  return (
    <div className="mt-3 flex flex-col gap-2">
      <div className="flex flex-wrap items-end gap-2">
        <div className="min-w-40 flex-1">
          <Select label="Format" value={format} options={FORMATS} onChange={setFormat} />
        </div>
        <Button type="button" disabled={busy} onClick={() => void run()}>
          {busy ? "Writing…" : "Write 3 variants"}
        </Button>
      </div>
      <ErrorText>{error}</ErrorText>
      {busy && <Spinner label="Writing" />}
      {result && !result.connected && (
        <p className="rounded-lg bg-accent-soft p-2 text-xs font-medium text-warning">{result.note || "Template, not AI writing."}</p>
      )}
      {result && (
        <ul className="flex flex-col gap-2">
          {result.variants.map((v, i) => (
            <VariantCard key={i} variant={v} brief={brief} onUse={() => use(v, i + 1)} />
          ))}
        </ul>
      )}
    </div>
  );
}

export function BriefsPanel({ kit }: { kit: BrandKitItem }) {
  const briefs = useApi(() => creative.list<BriefData>({ kind: "brief" }));
  const [open, setOpen] = useState<number | null>(null);
  const mine = (briefs.data ?? []).filter((b) => b.data.brand_id === kit.id) as BriefItem[];

  async function remove(b: BriefItem) {
    if (!window.confirm(`Delete the brief "${b.title}"?`)) return;
    await creative.remove(b.id).catch(() => undefined);
    briefs.reload();
  }

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_1fr]">
      <div className="min-w-0">
        <BriefForm kit={kit} onSaved={briefs.reload} />
      </div>
      <Card title="Briefs" className="min-w-0">
        <ErrorText>{briefs.error}</ErrorText>
        {briefs.loading && !briefs.data && <Spinner />}
        {briefs.data && mine.length === 0 && <Empty>No briefs for this brand yet.</Empty>}
        <ul className="flex flex-col divide-y divide-border">
          {mine.map((b) => (
            <li key={b.id} className="py-3">
              <div className="flex flex-wrap items-center gap-2">
                <button type="button" className="min-w-0 text-left font-medium break-words hover:underline" onClick={() => setOpen(open === b.id ? null : b.id)}>
                  {b.title}
                </button>
                <span className={cx(chip, "bg-accent-soft text-accent")}>{b.data.objective}</span>
                {b.due_at && <span className="text-xs text-muted">due {new Date(b.due_at).toLocaleDateString("en-IN")}</span>}
              </div>
              <p className="mt-1 text-sm break-words text-muted">{b.data.key_message}</p>
              {open === b.id ? (
                <>
                  <Variants brief={b} />
                  <Button type="button" variant="danger" className="mt-2" onClick={() => void remove(b)}>
                    Delete brief
                  </Button>
                </>
              ) : (
                <Button type="button" variant="ghost" className="mt-2" onClick={() => setOpen(b.id)}>
                  Open
                </Button>
              )}
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
