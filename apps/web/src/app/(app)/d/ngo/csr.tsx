"use client";

import { type FormEvent, useState } from "react";

import { Markdown } from "@/components/markdown";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass } from "@/components/ui";
import { api, type Schemas, unwrap } from "@/lib/api";

import { inr, PROPOSAL_STATUSES, type ProposalStatus } from "./logic";
import { badge, message, ngo, type ProposalData, type ProposalItem } from "./types";

type Source = Schemas["NgoCsrDraftOut"]["source"];

const SOURCE_NOTE: Record<Source, string> = {
  ai: "Written by the connected AI from your details. Check every fact and fill any [BLANKS] before sending.",
  template_mock:
    "Mock AI: no real AI is connected, so this is a fill-in-the-blanks template built from your details and impact numbers. Replace each [BLANK].",
  template_unavailable:
    "The AI was unavailable, so this is a fill-in-the-blanks template instead. Replace each [BLANK], or try again later.",
};

function statusTone(status: string): string {
  if (status === "approved") return "bg-accent-soft text-success";
  if (status === "declined") return "bg-accent-soft text-danger";
  if (status === "submitted") return "bg-accent-soft text-warning";
  return "bg-background text-muted";
}

function Generator({ onDrafted }: { onDrafted: (id: number, source: Source) => void }) {
  const [company, setCompany] = useState("");
  const [amount, setAmount] = useState("");
  const [purpose, setPurpose] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function draft(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const result = await unwrap(
        api.POST("/api/d/ngo/csr/draft", { body: { company, ask_amount: amount, purpose } }),
      );
      setCompany("");
      setAmount("");
      setPurpose("");
      onDrafted(result.proposal.id, result.source);
    } catch (err) {
      setError(message(err, "Could not draft the proposal"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={draft} className="flex flex-col gap-3">
      <Field label="Company">
        <Input required maxLength={200} value={company} onChange={(e) => setCompany(e.target.value)} placeholder="Vizag Port Ltd" />
      </Field>
      <Field label="Amount to ask (₹)">
        <Input
          required
          inputMode="decimal"
          pattern="\d+(\.\d{1,2})?"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          placeholder="500000"
        />
      </Field>
      {amount && /^\d+(\.\d{1,2})?$/.test(amount) && <p className="-mt-2 text-xs text-muted">{inr(amount)}</p>}
      <Field label="Purpose">
        <textarea
          required
          rows={3}
          maxLength={2000}
          className={inputClass}
          value={purpose}
          onChange={(e) => setPurpose(e.target.value)}
          placeholder="Monthly beach clean-ups at RK Beach with 100 volunteers"
        />
      </Field>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" disabled={busy}>
        {busy ? "Drafting…" : "Draft proposal"}
      </Button>
      <p className="text-xs text-muted">Drafts are saved here only. Nothing is sent to the company.</p>
    </form>
  );
}

function ProposalView({
  proposal,
  source,
  onChanged,
}: {
  proposal: ProposalItem;
  source?: Source;
  onChanged: () => void;
}) {
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(proposal.body);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  const hasBlanks = /\[[A-Z][A-Z ,./()&-]+\]/.test(proposal.body);

  async function save(change: { body?: string; data?: Partial<ProposalData> }) {
    setBusy(true);
    setError("");
    try {
      await ngo.update<Partial<ProposalData>>(proposal.id, change);
      setEditing(false);
      onChanged();
    } catch (err) {
      setError(message(err, "Could not save"));
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (!window.confirm(`Delete "${proposal.title}"?`)) return;
    try {
      await ngo.remove(proposal.id);
      onChanged();
    } catch (err) {
      setError(message(err, "Could not delete"));
    }
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(proposal.body);
      setCopied(true);
    } catch {
      setError("Copy failed; select the text instead.");
    }
  }

  return (
    <Card
      title={proposal.title}
      action={
        <select
          aria-label="Proposal status"
          className={cx(inputClass, "w-auto py-1")}
          value={proposal.data.proposal_status}
          disabled={busy}
          onChange={(e) => void save({ data: { proposal_status: e.target.value as ProposalStatus } })}
        >
          {PROPOSAL_STATUSES.map((s) => (
            <option key={s} value={s}>
              {s[0].toUpperCase() + s.slice(1)}
            </option>
          ))}
        </select>
      }
    >
      <p className="text-sm text-muted">
        {proposal.data.company} · asking {inr(proposal.data.ask_amount)}
      </p>
      {source && (
        <p
          className={cx(
            "mt-3 rounded-lg p-2 text-xs",
            source === "ai" ? "bg-accent-soft text-accent" : "bg-accent-soft text-warning",
          )}
        >
          {SOURCE_NOTE[source]}
        </p>
      )}
      {!source && hasBlanks && (
        <p className="mt-3 rounded-lg bg-accent-soft p-2 text-xs text-warning">
          This draft still has [BLANKS] to fill in (it may be a template from the mock AI).
        </p>
      )}
      <ErrorText>{error}</ErrorText>
      {editing ? (
        <div className="mt-3 flex flex-col gap-2">
          <textarea
            aria-label="Proposal text (Markdown)"
            rows={18}
            maxLength={20000}
            className={cx(inputClass, "font-mono text-xs")}
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
          <div className="flex gap-2">
            <Button disabled={busy} onClick={() => void save({ body: text })}>
              Save text
            </Button>
            <Button
              variant="ghost"
              onClick={() => {
                setText(proposal.body);
                setEditing(false);
              }}
            >
              Cancel
            </Button>
          </div>
        </div>
      ) : (
        <div className="mt-3 max-h-[32rem] overflow-y-auto rounded-lg border border-border p-3 break-words">
          {proposal.body ? <Markdown>{proposal.body}</Markdown> : <p className="text-sm text-muted">No text yet.</p>}
        </div>
      )}
      {!editing && (
        <div className="mt-3 flex flex-wrap gap-2">
          <Button variant="ghost" onClick={() => setEditing(true)}>
            Edit text
          </Button>
          <Button variant="ghost" onClick={() => void copy()}>
            {copied ? "Copied" : "Copy Markdown"}
          </Button>
          <Button variant="danger" onClick={() => void remove()}>
            Delete
          </Button>
        </div>
      )}
    </Card>
  );
}

export function CsrPanel({ proposals, onChanged }: { proposals: ProposalItem[]; onChanged: () => void }) {
  const [selected, setSelected] = useState<number | null>(null);
  const [fresh, setFresh] = useState<{ id: number; source: Source } | null>(null);
  const current = proposals.find((p) => p.id === selected) ?? proposals[0];

  return (
    <div className="grid gap-4 lg:grid-cols-[20rem_1fr]">
      <div className="flex flex-col gap-4">
        <Card title="Draft a CSR proposal">
          <Generator
            onDrafted={(id, source) => {
              setSelected(id);
              setFresh({ id, source });
              onChanged();
            }}
          />
        </Card>
        <Card title={`Proposals (${proposals.length})`}>
          {proposals.length === 0 && <Empty>No proposals yet.</Empty>}
          <ul className="flex flex-col gap-1">
            {proposals.map((p) => (
              <li key={p.id}>
                <button
                  type="button"
                  onClick={() => setSelected(p.id)}
                  aria-current={current?.id === p.id}
                  className={cx(
                    "w-full rounded-lg px-3 py-2 text-left text-sm hover:bg-background",
                    current?.id === p.id && "bg-accent-soft",
                  )}
                >
                  <div className="flex items-center gap-2">
                    <span className="min-w-0 flex-1 truncate font-medium">{p.data.company}</span>
                    <span className={cx(badge, statusTone(p.data.proposal_status))}>{p.data.proposal_status}</span>
                  </div>
                  <div className="text-xs text-muted tabular-nums">{inr(p.data.ask_amount)}</div>
                </button>
              </li>
            ))}
          </ul>
        </Card>
      </div>
      {current ? (
        <ProposalView
          key={`${current.id}|${current.updated_at}`}
          proposal={current}
          source={fresh?.id === current.id ? fresh.source : undefined}
          onChanged={onChanged}
        />
      ) : (
        <Card>
          <Empty>Draft a proposal to see it here.</Empty>
        </Card>
      )}
    </div>
  );
}
