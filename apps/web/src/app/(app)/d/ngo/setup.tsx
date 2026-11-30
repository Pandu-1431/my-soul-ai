"use client";

import { type FormEvent, useState } from "react";

import { Markdown } from "@/components/markdown";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner } from "@/components/ui";
import { api, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { STATE_CLASS } from "./logic";
import { badge, FORM_LABELS, LEGAL_FORMS, type LegalForm, message, ngo, sourceNote } from "./types";

const CRITERIA = [
  { key: "credibility", label: "Credibility with CSR funders" },
  { key: "cost", label: "Low setup cost" },
  { key: "flexibility", label: "Governance flexibility" },
  { key: "change", label: "Easy to change later" },
  { key: "compliance", label: "Light compliance" },
] as const;
type Weights = Record<(typeof CRITERIA)[number]["key"], number>;
const ID_TYPES = ["PAN", "TAN", "REG", "12A", "80G", "DARPAN", "CSR1", "FCRA", "GST"] as const;

type StepData = {
  step_key: string;
  phase: string;
  authority: string;
  documents: string[];
  depends_on: string[];
  filed_on: string | null;
  reference_no: string | null;
  source_url: string | null;
  description: string | null;
};

function FormScore({ onSaved }: { onSaved: () => void }) {
  const [weights, setWeights] = useState<Weights>({ credibility: 3, cost: 2, flexibility: 1, change: 1, compliance: 2 });
  const [result, setResult] = useState<Schemas["NgoFormScoreOut"] | null>(null);
  const [error, setError] = useState("");

  async function score(save: boolean) {
    setError("");
    try {
      setResult(await unwrap(api.POST("/api/d/ngo/setup/form-score", { body: { weights, save } })));
      if (save) onSaved();
    } catch (err) {
      setError(message(err, "Could not score the legal forms"));
    }
  }

  return (
    <Card title="Which legal form?">
      <p className="mb-2 text-xs text-muted">How much does each matter to you? (0 = not at all, 5 = a lot)</p>
      <div className="flex flex-col gap-2">
        {CRITERIA.map((c) => (
          <label key={c.key} className="flex items-center gap-2 text-sm">
            <span className="min-w-0 flex-1">{c.label}</span>
            <input
              type="range"
              min={0}
              max={5}
              value={weights[c.key]}
              onChange={(e) => setWeights((w) => ({ ...w, [c.key]: Number(e.target.value) }))}
              className="w-28 accent-[var(--accent)]"
              aria-label={c.label}
            />
            <span className="w-4 text-right tabular-nums">{weights[c.key]}</span>
          </label>
        ))}
      </div>
      <div className="mt-3 flex gap-2">
        <Button onClick={() => void score(false)}>Score</Button>
        <Button variant="ghost" onClick={() => void score(true)}>
          Save choice
        </Button>
      </div>
      <ErrorText>{error}</ErrorText>
      {result && (
        <ul className="mt-3 flex flex-col gap-1 text-sm">
          {LEGAL_FORMS.map((f) => (
            <li key={f} className={cx("flex justify-between rounded-lg px-2 py-1", result.best.includes(f) && "bg-accent-soft font-semibold")}>
              <span>{FORM_LABELS[f]}</span>
              <span className="tabular-nums">{result.scores[f]}</span>
            </li>
          ))}
          {result.saved && <li className="text-xs text-success">Saved: {result.saved.title}</li>}
        </ul>
      )}
      <p className="mt-2 text-xs text-muted">Not legal advice: confirm with a CA/CS before registering.</p>
    </Card>
  );
}

function StepRow({ state, onChanged }: { state: Schemas["NgoStepState"]; onChanged: () => void }) {
  const step = state.step;
  const data = step.data as unknown as StepData;
  const [open, setOpen] = useState(false);
  const [filedOn, setFiledOn] = useState(data.filed_on ?? "");
  const [ref, setRef] = useState(data.reference_no ?? "");
  const [explain, setExplain] = useState<Schemas["NgoText"] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await ngo.update(step.id, { data: { filed_on: filedOn || null, reference_no: ref.trim() || null } });
      onChanged();
    } catch (err) {
      setError(message(err, "Could not save the step"));
    }
  }

  async function ask() {
    setBusy(true);
    setError("");
    try {
      setExplain(await unwrap(api.POST("/api/d/ngo/setup/steps/{step_id}/explain", { params: { path: { step_id: step.id } } })));
    } catch (err) {
      setError(message(err, "Could not explain the step"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="py-2">
      <button type="button" className="flex w-full items-start gap-2 text-left" onClick={() => setOpen((o) => !o)} aria-expanded={open}>
        <span className="min-w-0 flex-1">
          <span className="block text-sm font-medium break-words">{step.title}</span>
          <span className="block text-xs text-muted">
            {data.phase} · {data.authority}
            {state.blocked_by.length > 0 && ` · waits for ${state.blocked_by.join(", ")}`}
          </span>
        </span>
        <span className={cx(badge, "bg-background", STATE_CLASS[state.state])}>{state.state}</span>
      </button>
      {open && (
        <div className="mt-2 flex flex-col gap-2 rounded-lg bg-background p-3 text-sm">
          {data.description && <p>{data.description}</p>}
          {data.documents.length > 0 && (
            <ul className="list-disc pl-5 text-xs text-muted">
              {data.documents.map((d) => (
                <li key={d}>{d}</li>
              ))}
            </ul>
          )}
          {data.source_url && (
            <a className="text-xs text-accent break-all" href={data.source_url} target="_blank" rel="noreferrer">
              {data.source_url}
            </a>
          )}
          <form onSubmit={save} className="grid gap-2 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
            <Field label="Filed / done on">
              <Input type="date" value={filedOn} onChange={(e) => setFiledOn(e.target.value)} />
            </Field>
            <Field label="Reference no.">
              <Input maxLength={100} value={ref} onChange={(e) => setRef(e.target.value)} />
            </Field>
            <Button type="submit">Save</Button>
          </form>
          <Button variant="ghost" disabled={busy} onClick={() => void ask()}>
            {busy ? "Explaining…" : "Explain this step"}
          </Button>
          {explain && (
            <div>
              <p className="mb-1 text-xs text-warning">{sourceNote(explain.source)}</p>
              <Markdown>{explain.text}</Markdown>
            </div>
          )}
          <ErrorText>{error}</ErrorText>
        </div>
      )}
    </li>
  );
}

function StatutoryIds({ rows, onChanged }: { rows: Schemas["NgoStatutoryState"][]; onChanged: () => void }) {
  const [idType, setIdType] = useState<(typeof ID_TYPES)[number]>("PAN");
  const [number, setNumber] = useState("");
  const [validUntil, setValidUntil] = useState("");
  const [error, setError] = useState("");

  async function add(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await ngo.create({
        kind: "statutory_id",
        title: idType,
        data: { id_type: idType, number, valid_until: validUntil || null },
      });
      setNumber("");
      setValidUntil("");
      onChanged();
    } catch (err) {
      setError(message(err, "Could not save the ID"));
    }
  }

  return (
    <Card title="Statutory IDs">
      {rows.length === 0 && <Empty>No IDs recorded yet.</Empty>}
      <ul className="flex flex-col divide-y divide-border text-sm">
        {rows.map((r) => {
          const d = r.item.data as { id_type: string; number: string; valid_until: string | null };
          return (
            <li key={r.item.id} className="flex items-center gap-2 py-2">
              <span className="min-w-0 flex-1">
                <span className="font-medium">{d.id_type}</span> <span className="break-all">{d.number}</span>
                <span className="block text-xs text-muted">
                  {d.valid_until ? `valid until ${d.valid_until}` : "no expiry"}
                  {r.renew_by && ` · renew by ${r.renew_by}`}
                </span>
              </span>
              <span className={cx("text-xs", STATE_CLASS[r.state])}>{r.state.replace("_", " ")}</span>
              <Button
                variant="danger"
                className="px-2 py-1 text-xs"
                onClick={() => void ngo.remove(r.item.id).then(onChanged)}
                aria-label={`Remove ${d.id_type}`}
              >
                ✕
              </Button>
            </li>
          );
        })}
      </ul>
      <form onSubmit={add} className="mt-3 grid grid-cols-2 gap-2">
        <Field label="Type">
          <select className={inputClass} value={idType} onChange={(e) => setIdType(e.target.value as (typeof ID_TYPES)[number])}>
            {ID_TYPES.map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
        </Field>
        <Field label="Number">
          <Input required maxLength={60} value={number} onChange={(e) => setNumber(e.target.value)} />
        </Field>
        <Field label="Valid until (optional)">
          <Input type="date" value={validUntil} onChange={(e) => setValidUntil(e.target.value)} />
        </Field>
        <Button type="submit" className="self-end">
          Add ID
        </Button>
      </form>
      <ErrorText>{error}</ErrorText>
    </Card>
  );
}

export function SetupPanel() {
  const roadmap = useApi(() => unwrap(api.GET("/api/d/ngo/setup/roadmap")));
  const [form, setForm] = useState<LegalForm>("trust");
  const [error, setError] = useState("");
  const r = roadmap.data;

  async function seed() {
    setError("");
    try {
      await unwrap(api.POST("/api/d/ngo/setup/seed", { params: { query: { form } } }));
      roadmap.reload();
    } catch (err) {
      setError(message(err, "Could not create the roadmap"));
    }
  }

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_22rem]">
      <Card title={r ? `Registration roadmap · ${r.progress_pct}% (${r.done}/${r.total})` : "Registration roadmap"}>
        <ErrorText>{roadmap.error || error}</ErrorText>
        {roadmap.loading && !r && <Spinner label="Loading roadmap" />}
        {r && r.total > 0 && (
          <div className="mb-2 h-2 rounded-full bg-background" aria-hidden>
            <div className="h-2 rounded-full bg-accent" style={{ width: `${r.progress_pct}%` }} />
          </div>
        )}
        {r && r.total === 0 && <Empty>No steps yet. Pick a legal form below to create the checklist.</Empty>}
        {r && (
          <ul className="flex flex-col divide-y divide-border">
            {r.steps.map((s) => (
              <StepRow key={s.step.id} state={s} onChanged={roadmap.reload} />
            ))}
          </ul>
        )}
        <div className="mt-3 flex flex-col gap-2 sm:flex-row sm:items-end">
          <Field label="Add steps for">
            <select className={inputClass} value={form} onChange={(e) => setForm(e.target.value as LegalForm)}>
              {LEGAL_FORMS.map((f) => (
                <option key={f} value={f}>
                  {FORM_LABELS[f]}
                </option>
              ))}
            </select>
          </Field>
          <Button onClick={() => void seed()}>Create checklist</Button>
        </div>
        <p className="mt-2 text-xs text-muted">Fees are left blank on purpose: check the official portal. Not legal advice.</p>
      </Card>
      <div className="flex flex-col gap-4">
        <FormScore onSaved={roadmap.reload} />
        {r && <StatutoryIds rows={r.statutory_ids} onChanged={roadmap.reload} />}
      </div>
    </div>
  );
}
