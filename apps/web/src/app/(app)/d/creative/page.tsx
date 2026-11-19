"use client";

import { type FormEvent, useState } from "react";
import { createPortal } from "react-dom";

import { PageHeader } from "@/components/app-shell";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner } from "@/components/ui";
import { ApiError } from "@/lib/api";
import { deptApi, type DeptItem } from "@/lib/dept";
import { shortTime } from "@/lib/format";
import { useApi } from "@/lib/use-api";

import {
  briefLeft,
  type Certificate,
  CERTIFICATE_FIELDS,
  certificateCard,
  certificateOf,
  type DraftData,
  draftFromResult,
  type GenerateRequest,
  type Format,
  formatLabel,
  FORMATS,
  MAX_BRIEF,
  MAX_LINE,
  type Tone,
  TONES,
} from "./creative";

const creative = deptApi("creative");

type Draft = DeptItem<DraftData>;
type TemplateData = { format: Format };
type Generated = { text: string; connected: boolean; note: string; item: Draft | null };
/** A result plus the form values that produced it (used when saving it later). */
type Result = Generated & { request: GenerateRequest };

/**
 * Print only the certificate, on one landscape page. A copy of the card is rendered
 * through a portal straight into <body>; in print every other child of <body> (the
 * app shell, nav and header) is removed from the layout with display:none, so
 * there are no blank pages and no fixed positioning inside the shell.
 */
const PRINT_CSS = `
.cert-print-root { display: none; }
@media print {
  @page { size: A4 landscape; margin: 10mm; }
  body > *:not(.cert-print-root) { display: none !important; }
  .cert-print-root { display: block !important; }
  .cert-print-root > * {
    break-inside: avoid;
    -webkit-print-color-adjust: exact; print-color-adjust: exact;
  }
}`;

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function CopyButton({ text, label = "Copy" }: { text: string; label?: string }) {
  const [state, setState] = useState<"idle" | "copied" | "failed">("idle");
  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setState("copied");
    } catch {
      setState("failed");
    }
    window.setTimeout(() => setState("idle"), 1500);
  }
  return (
    <Button type="button" variant="ghost" onClick={() => void copy()}>
      {state === "copied" ? "Copied" : state === "failed" ? "Copy failed" : label}
    </Button>
  );
}

function Select<T extends string>({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: T;
  options: readonly { value: T; label: string }[];
  onChange: (value: T) => void;
}) {
  return (
    <Field label={label}>
      <select className={inputClass} value={value} onChange={(e) => onChange(e.target.value as T)}>
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </Field>
  );
}

function Generator({ onSaved }: { onSaved: () => void }) {
  const [format, setFormat] = useState<Format>("caption");
  const [tone, setTone] = useState<Tone>("friendly");
  const [brief, setBrief] = useState("");
  const [save, setSave] = useState(false);
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const left = briefLeft(brief);

  async function generate(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const request: GenerateRequest = { format, tone, brief };
      const generated = await creative.call<Generated>("POST", "/generate", { ...request, save });
      setResult({ ...generated, request });
      if (generated.item) onSaved();
    } catch (err) {
      setError(message(err, "Could not generate"));
    } finally {
      setBusy(false);
    }
  }

  async function saveResult() {
    if (!result) return;
    setError("");
    try {
      const item = await creative.create<DraftData>(draftFromResult(result.request, result.text));
      setResult({ ...result, item });
      onSaved();
    } catch (err) {
      setError(message(err, "Could not save"));
    }
  }

  return (
    <Card title="Generate">
      <form onSubmit={generate} className="flex flex-col gap-3">
        <div className="grid grid-cols-2 gap-3">
          <Select label="Format" value={format} options={FORMATS} onChange={setFormat} />
          <Select label="Tone" value={tone} options={TONES} onChange={setTone} />
        </div>
        <Field label="Brief: what it is for, key details, audience">
          <textarea
            required
            rows={4}
            maxLength={MAX_BRIEF}
            className={inputClass}
            value={brief}
            onChange={(e) => setBrief(e.target.value)}
            placeholder="Instagram caption for our school's annual sports day on 5 December"
          />
        </Field>
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={save} onChange={(e) => setSave(e.target.checked)} />
            Save as a draft
          </label>
          <span className={cx(left < 100 && "text-warning")}>{left} characters left</span>
        </div>
        <ErrorText>{error}</ErrorText>
        <Button type="submit" disabled={busy || !brief.trim()}>
          {busy ? "Writing…" : "Generate"}
        </Button>
      </form>
      {busy && (
        <div className="mt-3">
          <Spinner label="Writing" />
        </div>
      )}
      {result && !busy && (
        <div className="mt-4 flex flex-col gap-2">
          {!result.connected && (
            <p className="rounded-lg bg-accent-soft p-2 text-xs font-medium text-warning">
              {result.note || "Not AI writing: this is a template."}
            </p>
          )}
          <pre className="max-h-96 overflow-auto rounded-lg bg-background p-3 font-sans text-sm break-words whitespace-pre-wrap">
            {result.text}
          </pre>
          <div className="flex flex-wrap gap-2">
            <CopyButton text={result.text} />
            {result.item ? (
              <span className="self-center text-xs text-success">Saved to drafts</span>
            ) : (
              <Button type="button" variant="ghost" onClick={() => void saveResult()}>
                Save as draft
              </Button>
            )}
          </div>
        </div>
      )}
    </Card>
  );
}

function DraftEditor({ draft, onDone }: { draft: Draft; onDone: (saved: boolean) => void }) {
  const isCertificate = draft.data.format === "certificate";
  const [title, setTitle] = useState(draft.title);
  const [body, setBody] = useState(draft.body);
  const [tone, setTone] = useState<Tone>(draft.data.tone);
  const [cert, setCert] = useState<Certificate>(certificateOf(draft.data));
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const data: Partial<DraftData> = isCertificate ? { tone, certificate: cert } : { tone };
      await creative.update<Partial<DraftData>>(draft.id, { title, body, data });
      onDone(true);
    } catch (err) {
      setError(message(err, "Could not save"));
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="flex flex-col gap-3">
      <div className="grid gap-3 sm:grid-cols-[1fr_10rem]">
        <Field label="Title">
          <Input required maxLength={300} value={title} onChange={(e) => setTitle(e.target.value)} />
        </Field>
        <Select label="Tone" value={tone} options={TONES} onChange={setTone} />
      </div>
      {isCertificate && (
        <div className="grid gap-3 sm:grid-cols-2">
          {CERTIFICATE_FIELDS.map((f) => (
            <Field key={f.key} label={f.label}>
              <Input
                maxLength={MAX_LINE}
                value={cert[f.key]}
                placeholder={f.placeholder}
                onChange={(e) => setCert({ ...cert, [f.key]: e.target.value })}
              />
            </Field>
          ))}
        </div>
      )}
      <Field label="Text">
        <textarea rows={6} maxLength={20000} className={inputClass} value={body} onChange={(e) => setBody(e.target.value)} />
      </Field>
      <ErrorText>{error}</ErrorText>
      <div className="flex gap-2">
        <Button type="submit" disabled={busy} className="flex-1">
          {busy ? "Saving…" : "Save changes"}
        </Button>
        <Button type="button" variant="ghost" onClick={() => onDone(false)}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

function CertificateCard({ card }: { card: Certificate }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-lg border-4 border-double border-[#b08d3c] bg-[#fffdf5] p-6 text-center text-[#2b2416] sm:p-10">
      <div className="text-[10px] tracking-[0.3em] text-[#8a6d2b] uppercase sm:text-xs">{card.title}</div>
      <div className="mt-4 text-sm italic sm:mt-6">This is proudly presented to</div>
      <div className="mt-2 font-serif text-2xl font-semibold break-words sm:text-4xl">{card.recipient}</div>
      <div className="mx-auto mt-2 h-px w-2/3 bg-[#b08d3c]" />
      <div className="mt-4 max-w-prose text-sm break-words sm:text-base">in recognition of {card.event}</div>
      <div className="mt-8 grid w-full grid-cols-2 gap-6 text-xs sm:mt-12 sm:text-sm">
        <div>
          <div className="border-t border-[#2b2416] pt-1 break-words">{card.date}</div>
          <div className="text-[#8a6d2b]">Date</div>
        </div>
        <div>
          <div className="border-t border-[#2b2416] pt-1 break-words">{card.signatory}</div>
          <div className="text-[#8a6d2b]">Signature</div>
        </div>
      </div>
    </div>
  );
}

/** Shown only after the owner picks a draft, so `document` always exists here. */
function CertificatePreview({ draft, onClose }: { draft: Draft; onClose: () => void }) {
  const card = certificateCard(certificateOf(draft.data));
  return (
    <Card
      title="Certificate preview"
      action={
        <div className="flex gap-2">
          <Button type="button" onClick={() => window.print()}>
            Print
          </Button>
          <Button type="button" variant="ghost" onClick={onClose}>
            Close
          </Button>
        </div>
      }
    >
      <style>{PRINT_CSS}</style>
      <CertificateCard card={card} />
      {createPortal(
        <div className="cert-print-root">
          <CertificateCard card={card} />
        </div>,
        document.body,
      )}
      <p className="mt-2 text-xs text-muted">
        Edit the draft to change these fields. Print uses a landscape page; choose &quot;Save as PDF&quot; to keep a copy.
      </p>
    </Card>
  );
}

function Drafts({
  drafts,
  onChange,
  onPreview,
}: {
  drafts: { data: Draft[] | undefined; error: string; loading: boolean };
  onChange: () => void;
  onPreview: (draft: Draft) => void;
}) {
  const [editing, setEditing] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function act(work: () => Promise<unknown>, fallback: string) {
    setError("");
    try {
      await work();
    } catch (err) {
      setError(message(err, fallback));
    }
    onChange();
  }

  async function newCertificate() {
    setBusy(true);
    await act(
      () =>
        creative.create<DraftData>({
          kind: "draft",
          title: "New certificate",
          data: { format: "certificate", tone: "formal", brief: "", certificate: certificateOf(undefined) },
        }),
      "Could not create a certificate",
    );
    setBusy(false);
  }

  function remove(draft: Draft) {
    if (!window.confirm(`Delete "${draft.title}"?`)) return;
    void act(() => creative.remove(draft.id), "Could not delete");
  }

  function saveAsTemplate(draft: Draft) {
    void act(
      () =>
        creative.create<TemplateData>({
          kind: "template",
          title: `${draft.title} (template)`.slice(0, 300),
          body: draft.body,
          data: { format: draft.data.format },
        }),
      "Could not save the template",
    );
  }

  return (
    <Card
      title="Drafts"
      action={
        <Button type="button" variant="ghost" disabled={busy} onClick={() => void newCertificate()}>
          + Certificate
        </Button>
      }
    >
      <ErrorText>{drafts.error || error}</ErrorText>
      {drafts.loading && !drafts.data && <Spinner />}
      {drafts.data?.length === 0 && <Empty>No drafts yet. Generate something and save it.</Empty>}
      <ul className="flex flex-col divide-y divide-border">
        {drafts.data?.map((d) =>
          editing === d.id ? (
            <li key={d.id} className="py-3">
              <DraftEditor
                draft={d}
                onDone={(saved) => {
                  setEditing(null);
                  if (saved) onChange();
                }}
              />
            </li>
          ) : (
            <li key={d.id} className="py-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="min-w-0 font-medium break-words">{d.title}</span>
                <span className="rounded-full bg-accent-soft px-2 py-0.5 text-[11px] text-accent">
                  {formatLabel(d.data.format)}
                </span>
                <span className="text-[11px] text-muted">{d.data.tone}</span>
              </div>
              {d.body && (
                <p className="mt-1 line-clamp-4 text-sm break-words whitespace-pre-wrap text-muted">{d.body}</p>
              )}
              <div className="mt-1 text-xs text-muted">{shortTime(d.updated_at)}</div>
              <div className="mt-2 flex flex-wrap gap-1">
                <CopyButton text={d.body} />
                <Button variant="ghost" onClick={() => setEditing(d.id)} aria-label={`Edit ${d.title}`}>
                  Edit
                </Button>
                {d.data.format === "certificate" && (
                  <Button variant="ghost" onClick={() => onPreview(d)}>
                    Preview
                  </Button>
                )}
                {d.body && (
                  <Button variant="ghost" onClick={() => saveAsTemplate(d)}>
                    Save as template
                  </Button>
                )}
                <Button variant="danger" onClick={() => remove(d)} aria-label={`Delete ${d.title}`}>
                  Delete
                </Button>
              </div>
            </li>
          ),
        )}
      </ul>
    </Card>
  );
}

function Templates({ version }: { version: number }) {
  const templates = useApi(() => creative.list<TemplateData>({ kind: "template" }), String(version));
  const [error, setError] = useState("");

  async function remove(t: DeptItem<TemplateData>) {
    if (!window.confirm(`Delete the template "${t.title}"?`)) return;
    setError("");
    try {
      await creative.remove(t.id);
    } catch (err) {
      setError(message(err, "Could not delete"));
    }
    templates.reload();
  }

  return (
    <Card title="Templates">
      <ErrorText>{templates.error || error}</ErrorText>
      {templates.loading && !templates.data && <Spinner />}
      {templates.data?.length === 0 && <Empty>Save a draft as a template to reuse it.</Empty>}
      <ul className="flex flex-col divide-y divide-border">
        {templates.data?.map((t) => (
          <li key={t.id} className="flex items-start gap-2 py-2">
            <div className="min-w-0 flex-1">
              <div className="text-sm font-medium break-words">{t.title}</div>
              <div className="text-xs text-muted">{formatLabel(t.data.format)}</div>
            </div>
            <CopyButton text={t.body} />
            <Button variant="danger" onClick={() => void remove(t)} aria-label={`Delete ${t.title}`}>
              Delete
            </Button>
          </li>
        ))}
      </ul>
    </Card>
  );
}

export default function CreativePage() {
  const drafts = useApi(() => creative.list<DraftData>({ kind: "draft" }));
  const [previewId, setPreviewId] = useState<number | null>(null);
  const [version, setVersion] = useState(0);
  const preview = drafts.data?.find((d) => d.id === previewId && d.data.format === "certificate") ?? null;

  function changed() {
    drafts.reload();
    setVersion((v) => v + 1);
  }

  return (
    <>
      <PageHeader
        title="Creative Studio"
        subtitle="Captions, posters, certificates, outlines, poems and emails. Without a real AI you get labelled templates."
      />
      <div className="grid gap-4 px-4 pb-8 md:px-8 lg:grid-cols-[1fr_1fr]">
        <div className="flex min-w-0 flex-col gap-4">
          <Generator onSaved={drafts.reload} />
          <Templates version={version} />
        </div>
        <div className="flex min-w-0 flex-col gap-4">
          {preview && <CertificatePreview draft={preview} onClose={() => setPreviewId(null)} />}
          <Drafts drafts={drafts} onChange={changed} onPreview={(d) => setPreviewId(d.id)} />
        </div>
      </div>
    </>
  );
}
