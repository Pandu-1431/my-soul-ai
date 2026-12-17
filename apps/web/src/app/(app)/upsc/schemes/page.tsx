"use client";

import { useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Markdown } from "@/components/markdown";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner } from "@/components/ui";
import { api, apiFetch, ApiError, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { EMPTY_FORM, FACT_FIELDS, FACT_LABELS, LEVELS, type FactField, type SchemeData, type SchemeForm, toForm, toSchemeData } from "./schemes-lib";

type Item = { id: number; title: string; data: SchemeData };
type Review = Schemas["SchemeReview"];
type Link = Schemas["SchemeLink"];
type Split = Schemas["FundingSplit"];

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function Area({ label, value, onChange, rows = 3 }: { label: string; value: string; onChange: (v: string) => void; rows?: number }) {
  return (
    <Field label={label}>
      <textarea className={cx(inputClass, "min-h-12")} rows={rows} value={value} onChange={(e) => onChange(e.target.value)} />
    </Field>
  );
}

export default function SchemesPage() {
  const registry = useApi(() => unwrap(api.GET("/api/d/upsc/schemes/registry")));
  const items = useApi(() => apiFetch<Item[]>("GET", "/api/d/upsc/items?kind=scheme&limit=200"));
  const [id, setId] = useState<number | null>(null);
  const [form, setForm] = useState<SchemeForm>(EMPTY_FORM);
  const [review, setReview] = useState<Review | null>(null);
  const [links, setLinks] = useState<Link[]>([]);
  const [split, setSplit] = useState<Split | null>(null);
  const [critique, setCritique] = useState<string | null>(null);
  const [pasted, setPasted] = useState("");
  const [draftNote, setDraftNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const set = <K extends keyof SchemeForm>(key: K, value: SchemeForm[K]) => setForm((f) => ({ ...f, [key]: value }));
  const setProv = (key: FactField, patch: Partial<SchemeForm["provenance"][FactField]>) =>
    setForm((f) => ({ ...f, provenance: { ...f.provenance, [key]: { ...f.provenance[key], ...patch } } }));

  function open(item: Item | null) {
    setId(item?.id ?? null);
    setForm(item ? toForm(item.title, item.data) : EMPTY_FORM);
    setReview(null);
    setLinks([]);
    setSplit(null);
    setCritique(null);
    setDraftNote("");
    setError("");
  }

  async function save(): Promise<number | null> {
    if (!form.title.trim()) {
      setError("Give the scheme a name");
      return null;
    }
    const data = toSchemeData(form);
    const saved = id
      ? await apiFetch<Item>("PATCH", `/api/d/upsc/items/${id}`, { title: form.title.trim(), data })
      : await apiFetch<Item>("POST", "/api/d/upsc/items", { kind: "scheme", title: form.title.trim(), data });
    setId(saved.id);
    items.reload();
    registry.reload();
    return saved.id;
  }

  async function run(action: "save" | "review") {
    setBusy(true);
    setError("");
    try {
      const savedId = await save();
      if (savedId && action === "review") {
        const path = { params: { path: { item_id: savedId } } };
        setReview(await unwrap(api.GET("/api/d/upsc/schemes/{item_id}/review", path)));
        setLinks(await unwrap(api.GET("/api/d/upsc/schemes/{item_id}/links", path)));
        setSplit(await unwrap(api.GET("/api/d/upsc/schemes/{item_id}/funding", path)).catch(() => null));
        const view = await unwrap(api.POST("/api/d/upsc/schemes/{item_id}/critique", path));
        setCritique(view.ai_feedback ?? null);
      }
    } catch (e) {
      setError(message(e, action === "save" ? "Could not save" : "Could not review"));
    } finally {
      setBusy(false);
    }
  }

  async function draft() {
    setBusy(true);
    setError("");
    try {
      const result = await unwrap(api.POST("/api/d/upsc/schemes/draft", { body: { text: pasted, source: "Pasted text (AI draft)" } }));
      setForm({ ...toForm(result.title, result.data as unknown as SchemeData) });
      setDraftNote(result.note);
    } catch (e) {
      setError(message(e, "Could not draft"));
    } finally {
      setBusy(false);
    }
  }

  function toggleCode(code: string) {
    const codes = form.syllabus_codes.split(/[\s,]+/).filter(Boolean);
    set("syllabus_codes", (codes.includes(code) ? codes.filter((c) => c !== code) : [...codes, code]).join(", "));
  }

  return (
    <>
      <PageHeader title="Scheme registry" subtitle="Scheme cards for GS2 and GS3. Every number carries a source." />
      <div className="grid grid-cols-[minmax(0,1fr)] gap-4 px-4 pb-8 md:px-8 lg:grid-cols-[16rem_minmax(0,1fr)]">
        <Card title="Your schemes" className="self-start" action={<Button variant="ghost" onClick={() => open(null)}>New</Button>}>
          {items.loading && !items.data && <Spinner />}
          {registry.data && registry.data.total > 0 && (
            <p className="mb-2 text-xs text-muted">
              {registry.data.total} cards, {registry.data.fully_verified} fully verified
            </p>
          )}
          {items.data?.length === 0 && <Empty>No schemes yet. Nothing is pre-filled: add each one from an official source.</Empty>}
          <ul className="flex flex-col divide-y divide-border">
            {items.data?.map((s) => {
              const row = registry.data?.rows.find((r) => r.id === s.id);
              return (
                <li key={s.id}>
                  <button className={cx("flex w-full items-center justify-between gap-2 py-2 text-left text-sm hover:text-accent", s.id === id && "text-accent")} onClick={() => open(s)}>
                    <span className="min-w-0 flex-1 truncate">{s.title}</span>
                    {row && <span className="shrink-0 text-xs text-muted">{row.unverified > 0 ? `${row.unverified} unverified` : "verified"}</span>}
                  </button>
                </li>
              );
            })}
          </ul>
        </Card>
        <div className="flex flex-col gap-3">
          <Card title="Draft from PIB text (optional)">
            <Area label="Paste the release" value={pasted} onChange={setPasted} rows={4} />
            <div className="mt-2">
              <Button variant="ghost" onClick={() => void draft()} disabled={busy || !pasted.trim()}>
                Draft a card
              </Button>
              {draftNote && <p className="mt-2 text-xs text-muted">{draftNote}</p>}
            </div>
          </Card>
          <Card>
            <Field label="Scheme name">
              <Input value={form.title} maxLength={300} placeholder="Name as in the official source" onChange={(e) => set("title", e.target.value)} />
            </Field>
            <div className="mt-3 flex flex-col gap-3">
              <Area label="Objective" value={form.objective} onChange={(v) => set("objective", v)} rows={2} />
              <Area label="Beneficiaries" value={form.beneficiaries} onChange={(v) => set("beneficiaries", v)} rows={2} />
              <Field label="Outlay period (e.g. 2024-25)">
                <Input value={form.outlay_period} maxLength={300} onChange={(e) => set("outlay_period", e.target.value)} />
              </Field>
            </div>
          </Card>
          <Card title="Facts and their sources">
            <p className="mb-2 text-xs text-muted">Tick “verified” only after you checked the value against the source named. Unverified numbers are shown as unverified.</p>
            <div className="flex flex-col gap-3">
              {FACT_FIELDS.map((key) => (
                <div key={key} className="rounded-lg bg-background p-3">
                  <Field label={FACT_LABELS[key]}>
                    {key === "scheme_type" ? (
                      <select className={inputClass} value={form.scheme_type} onChange={(e) => set("scheme_type", e.target.value)}>
                        <option value="">Not set</option>
                        <option value="CS">CS (Central Sector)</option>
                        <option value="CSS">CSS (Centrally Sponsored)</option>
                        <option value="other">Other</option>
                      </select>
                    ) : (
                      <Input inputMode={key === "ministry" ? "text" : "decimal"} value={form[key]} onChange={(e) => set(key, e.target.value)} />
                    )}
                  </Field>
                  <div className="mt-2 grid gap-2 sm:grid-cols-2">
                    <Field label="Source">
                      <Input value={form.provenance[key].source} maxLength={300} onChange={(e) => setProv(key, { source: e.target.value })} />
                    </Field>
                    <Field label="Source link">
                      <Input value={form.provenance[key].source_url} maxLength={500} onChange={(e) => setProv(key, { source_url: e.target.value })} />
                    </Field>
                  </div>
                  <label className="mt-2 flex items-center gap-2 text-sm">
                    <input type="checkbox" checked={form.provenance[key].verified} onChange={(e) => setProv(key, { verified: e.target.checked })} />
                    I verified this against the source
                  </label>
                </div>
              ))}
            </div>
          </Card>
          <Card title="Outcomes and criticism">
            <div className="flex flex-col gap-3">
              <Area label="Outcome indicators (one per line, at least two)" value={form.outcome_indicators} onChange={(v) => set("outcome_indicators", v)} />
              <Area label="Criticisms (one per line)" value={form.criticisms} onChange={(v) => set("criticisms", v)} />
            </div>
          </Card>
          <Card title="Logframe">
            <div className="grid gap-3 sm:grid-cols-2">
              {LEVELS.map((l) => (
                <Area key={l} label={l[0].toUpperCase() + l.slice(1)} value={form.logframe[l]} onChange={(v) => set("logframe", { ...form.logframe, [l]: v })} rows={2} />
              ))}
            </div>
          </Card>
          <Card title="GS2 / GS3 syllabus links">
            <Field label="Syllabus codes (comma separated)">
              <Input value={form.syllabus_codes} onChange={(e) => set("syllabus_codes", e.target.value)} placeholder="e.g. GS2.2.1" />
            </Field>
            {links.length > 0 && (
              <ul className="mt-2 flex flex-col gap-1.5 text-sm">
                {links.map((l) => {
                  const on = form.syllabus_codes.split(/[\s,]+/).includes(l.code);
                  return (
                    <li key={l.code}>
                      <button type="button" aria-pressed={on} onClick={() => toggleCode(l.code)} className={cx("w-full rounded-lg border px-2.5 py-1.5 text-left text-xs", on ? "border-accent bg-accent-soft text-accent" : "border-border text-muted")}>
                        {l.code}: {l.official_text}
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </Card>
          <ErrorText>{error}</ErrorText>
          <div className="flex flex-wrap gap-2">
            <Button onClick={() => void run("review")} disabled={busy}>
              {busy ? "Working…" : "Save and review"}
            </Button>
            <Button variant="ghost" onClick={() => void run("save")} disabled={busy}>
              Save only
            </Button>
          </div>
          {review && (
            <Card title={`Review: ${Math.round(review.score * 100)}% of the checks`}>
              <ul className="flex flex-col gap-1 text-sm">
                {review.checks.map((c) => (
                  <li key={c.name} className="flex gap-2">
                    <span aria-hidden className={c.passed ? "text-success" : "text-danger"}>
                      {c.passed ? "✓" : "✗"}
                    </span>
                    <span>
                      {c.name}
                      {!c.passed && <span className="text-muted"> — {c.tip}</span>}
                    </span>
                  </li>
                ))}
              </ul>
              {split && (
                <p className="mt-3 text-sm">
                  Funding split of Rs {split.outlay_crore} crore: Centre Rs {split.centre_crore} crore ({split.centre_pct}%), States Rs {split.state_crore} crore ({split.state_pct}%)
                  {split.verified ? "" : " (inputs unverified)"}.
                </p>
              )}
              {critique && (
                <div className="mt-3 rounded-lg bg-background p-3">
                  <div className="mb-1 text-xs text-muted">Mentor view (AI; verify facts yourself)</div>
                  <Markdown>{critique}</Markdown>
                </div>
              )}
            </Card>
          )}
        </div>
      </div>
    </>
  );
}
