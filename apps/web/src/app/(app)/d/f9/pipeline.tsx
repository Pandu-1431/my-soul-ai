"use client";

import { type FormEvent, useState } from "react";

import { Markdown } from "@/components/markdown";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { api, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { label } from "./board";
import { inr } from "./money";
import { milestoneError, OPEN_STAGES, probabilityOf, type Stage, STAGES, weightedValue } from "./pro";
import {
  badge,
  type ClientItem,
  copyText,
  type DealData,
  type DealItem,
  f9,
  indiaToday,
  message,
  type MilestoneData,
  type ProposalData,
  type ProposalItem,
  statusTone,
} from "./types";

const SERVICES = ["web", "app", "ai_agent", "marketing", "maintenance", "other"] as const;

function DealForm({ clients, initial, onSaved, onCancel }: {
  clients: ClientItem[];
  initial?: DealItem;
  onSaved: () => void;
  onCancel?: () => void;
}) {
  const d = initial?.data;
  const [title, setTitle] = useState(initial?.title ?? "");
  const [clientId, setClientId] = useState(d ? String(d.client_id) : "");
  const [service, setService] = useState(d?.service ?? "web");
  const [value, setValue] = useState(d?.value ?? "");
  const [stage, setStage] = useState<Stage>(d?.stage ?? "lead");
  const [probability, setProbability] = useState(d?.probability == null ? "" : String(d.probability));
  const [expectedClose, setExpectedClose] = useState(d?.expected_close ?? "");
  const [nextAction, setNextAction] = useState(d?.next_action ?? "");
  const [nextOn, setNextOn] = useState(d?.next_action_on ?? "");
  const [source, setSource] = useState(d?.source ?? "");
  const [bant, setBant] = useState(d?.bant ?? { budget: false, authority: false, need: false, timeline: false });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const data: Partial<DealData> = {
      client_id: Number(clientId),
      service,
      value: value || "0",
      stage,
      probability: probability === "" ? null : Number(probability),
      expected_close: expectedClose || null,
      next_action: nextAction,
      next_action_on: nextOn || null,
      source,
      bant,
    };
    try {
      if (initial) await f9.update<Partial<DealData>>(initial.id, { title, data });
      else await f9.create<Partial<DealData>>({ kind: "deal", title, data });
      onSaved();
    } catch (err) {
      setError(message(err, "Could not save the deal"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="flex flex-col gap-3">
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Deal name">
          <Input required maxLength={300} value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Clinic website" />
        </Field>
        <Field label="Client">
          <select required className={inputClass} value={clientId} onChange={(e) => setClientId(e.target.value)}>
            <option value="">Choose…</option>
            {clients.map((c) => (
              <option key={c.id} value={c.id}>{c.title}</option>
            ))}
          </select>
        </Field>
        <Field label="Service">
          <select className={inputClass} value={service} onChange={(e) => setService(e.target.value)}>
            {SERVICES.map((s) => (
              <option key={s} value={s}>{label(s)}</option>
            ))}
          </select>
        </Field>
        <Field label="Value ₹">
          <Input inputMode="decimal" value={value} onChange={(e) => setValue(e.target.value)} placeholder="100000" />
        </Field>
        <Field label="Stage">
          <select className={inputClass} value={stage} onChange={(e) => setStage(e.target.value as Stage)}>
            {STAGES.map((s) => (
              <option key={s} value={s}>{label(s)}</option>
            ))}
          </select>
        </Field>
        <Field label={`Probability % (blank = ${probabilityOf(stage, null)})`}>
          <Input inputMode="numeric" value={probability} onChange={(e) => setProbability(e.target.value)} />
        </Field>
        <Field label="Expected close">
          <Input type="date" value={expectedClose} onChange={(e) => setExpectedClose(e.target.value)} />
        </Field>
        <Field label="Source">
          <Input maxLength={200} value={source} onChange={(e) => setSource(e.target.value)} placeholder="Referral" />
        </Field>
        <Field label="Next action">
          <Input maxLength={200} value={nextAction} onChange={(e) => setNextAction(e.target.value)} placeholder="Call to confirm scope" />
        </Field>
        <Field label="Next action on">
          <Input type="date" value={nextOn} onChange={(e) => setNextOn(e.target.value)} />
        </Field>
      </div>
      <fieldset className="flex flex-wrap gap-3 text-sm">
        <legend className="mb-1 text-xs text-muted">BANT qualification</legend>
        {(["budget", "authority", "need", "timeline"] as const).map((k) => (
          <label key={k} className="flex items-center gap-1">
            <input type="checkbox" checked={bant[k]} onChange={(e) => setBant({ ...bant, [k]: e.target.checked })} />
            {label(k)}
          </label>
        ))}
      </fieldset>
      <ErrorText>{error}</ErrorText>
      <div className="flex gap-2">
        <Button type="submit" disabled={busy}>{busy ? "Saving…" : initial ? "Save deal" : "Add deal"}</Button>
        {onCancel && <Button type="button" variant="ghost" onClick={onCancel}>Cancel</Button>}
      </div>
    </form>
  );
}

function ProposalEditor({ deal, proposal, onSaved }: { deal: DealItem; proposal?: ProposalItem; onSaved: () => void }) {
  const p = proposal?.data;
  const [scope, setScope] = useState(proposal?.body ?? "");
  const [milestones, setMilestones] = useState<MilestoneData[]>(
    p?.milestones ?? [
      { name: "Kick-off", percent: 40, due: null },
      { name: "Delivery", percent: 40, due: null },
      { name: "Go-live", percent: 20, due: null },
    ],
  );
  const [pricing, setPricing] = useState<ProposalData["pricing"]>(p?.pricing ?? "fixed");
  const [terms, setTerms] = useState(String(p?.payment_terms_days ?? 15));
  const [validUntil, setValidUntil] = useState(p?.valid_until ?? "");
  const [draft, setDraft] = useState<{ text: string; notice: string | null } | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const problem = milestoneError(milestones.map((m) => m.percent));

  function setMilestone(i: number, change: Partial<MilestoneData>) {
    setMilestones((all) => all.map((m, j) => (j === i ? { ...m, ...change } : m)));
  }

  async function save(): Promise<number | null> {
    setError("");
    const data: ProposalData = {
      deal_id: deal.id,
      milestones,
      pricing,
      payment_terms_days: Number(terms),
      valid_until: validUntil || null,
      version: (p?.version ?? 0) + (proposal ? 0 : 1),
    };
    try {
      const saved = proposal
        ? await f9.update<ProposalData>(proposal.id, { body: scope, data })
        : await f9.create<ProposalData>({ kind: "proposal", title: `${deal.title} proposal`, body: scope, data });
      onSaved();
      return saved.id;
    } catch (err) {
      setError(message(err, "Could not save the proposal"));
      return null;
    }
  }

  async function makeDraft() {
    setBusy(true);
    const id = await save();
    if (id !== null) {
      try {
        const result = await unwrap(api.POST("/api/d/f9/proposals/{proposal_id}/draft", { params: { path: { proposal_id: id } } }));
        setDraft({ text: result.text, notice: result.notice ?? null });
      } catch (err) {
        setError(message(err, "Could not draft the proposal"));
      }
    }
    setBusy(false);
  }

  return (
    <div className="flex flex-col gap-3">
      <Field label="Scope notes (Markdown)">
        <textarea className={cx(inputClass, "min-h-24")} maxLength={20000} value={scope} onChange={(e) => setScope(e.target.value)} />
      </Field>
      <div>
        <div className="mb-1 text-xs text-muted">Milestones (must add up to 100%)</div>
        <ul className="flex flex-col gap-2">
          {milestones.map((m, i) => (
            <li key={i} className="grid grid-cols-[1fr_4.5rem] gap-2 sm:grid-cols-[1fr_5rem_9rem_2.5rem]">
              <Input aria-label={`Milestone ${i + 1} name`} required value={m.name} onChange={(e) => setMilestone(i, { name: e.target.value })} />
              <Input aria-label={`Milestone ${i + 1} percent`} inputMode="numeric" value={String(m.percent)} onChange={(e) => setMilestone(i, { percent: Number(e.target.value) || 0 })} />
              <Input aria-label={`Milestone ${i + 1} due`} type="date" value={m.due ?? ""} onChange={(e) => setMilestone(i, { due: e.target.value || null })} />
              <Button type="button" variant="danger" className="px-2" aria-label={`Remove milestone ${i + 1}`} onClick={() => setMilestones((all) => all.filter((_, j) => j !== i))}>✕</Button>
              <div className="col-span-2 -mt-1 text-xs text-muted sm:col-span-4">{inr(weightedValue(deal.data.value, m.percent))}</div>
            </li>
          ))}
        </ul>
        <Button type="button" variant="ghost" className="mt-1" onClick={() => setMilestones((all) => [...all, { name: "", percent: 0, due: null }])}>+ Milestone</Button>
        {problem && <p className="text-xs text-warning">{problem}</p>}
      </div>
      <div className="grid gap-3 sm:grid-cols-3">
        <Field label="Pricing">
          <select className={inputClass} value={pricing} onChange={(e) => setPricing(e.target.value as ProposalData["pricing"])}>
            <option value="fixed">Fixed price</option>
            <option value="tm">Time & materials</option>
            <option value="retainer">Retainer</option>
          </select>
        </Field>
        <Field label="Payment terms (days)">
          <Input inputMode="numeric" value={terms} onChange={(e) => setTerms(e.target.value)} />
        </Field>
        <Field label="Valid until">
          <Input type="date" value={validUntil} onChange={(e) => setValidUntil(e.target.value)} />
        </Field>
      </div>
      <ErrorText>{error}</ErrorText>
      <div className="flex flex-wrap gap-2">
        <Button disabled={busy || !!problem} onClick={() => void save()}>Save proposal</Button>
        <Button variant="ghost" disabled={busy || !!problem} onClick={() => void makeDraft()}>{busy ? "Drafting…" : "Draft with AI"}</Button>
      </div>
      {draft && (
        <div className="rounded-lg border border-border p-3">
          {draft.notice && <p className="mb-2 text-xs text-warning">{draft.notice}</p>}
          <Markdown>{draft.text}</Markdown>
          <div className="mt-2 flex gap-2">
            <Button variant="ghost" onClick={() => void copyText(draft.text)}>Copy text</Button>
            <Button variant="ghost" onClick={() => setScope(draft.text)}>Use as scope</Button>
          </div>
          <p className="mt-2 text-xs text-muted">Draft only: nothing is sent. Emailing proposals will come through Approvals.</p>
        </div>
      )}
    </div>
  );
}

function DealDetail({ deal, clients, proposals, onChanged }: {
  deal: DealItem;
  clients: ClientItem[];
  proposals: ProposalItem[];
  onChanged: () => void;
}) {
  const [editing, setEditing] = useState(false);
  const [error, setError] = useState("");
  const mine = proposals.filter((p) => p.data.deal_id === deal.id);
  const d = deal.data;
  const open = OPEN_STAGES.includes(d.stage);

  async function won() {
    setError("");
    try {
      await unwrap(api.POST("/api/d/f9/deals/{deal_id}/won", { params: { path: { deal_id: deal.id } } }));
      onChanged();
    } catch (err) {
      setError(message(err, "Could not mark the deal won"));
    }
  }

  async function lost() {
    const reason = window.prompt("Why was it lost?") ?? "";
    try {
      await f9.update<Partial<DealData>>(deal.id, { data: { stage: "lost", lost_reason: reason.trim() || null } });
      onChanged();
    } catch (err) {
      setError(message(err, "Could not update the deal"));
    }
  }

  if (editing) {
    return (
      <Card title={`Edit ${deal.title}`}>
        <DealForm clients={clients} initial={deal} onCancel={() => setEditing(false)} onSaved={() => { setEditing(false); onChanged(); }} />
      </Card>
    );
  }
  return (
    <Card title={deal.title} action={<span className={cx(badge, statusTone(d.stage))}>{label(d.stage)}</span>}>
      <p className="text-sm text-muted">
        {clients.find((c) => c.id === d.client_id)?.title ?? "Unknown client"} · {inr(d.value)} ·{" "}
        {probabilityOf(d.stage, d.probability)}% · weighted {inr(weightedValue(d.value, probabilityOf(d.stage, d.probability)))}
      </p>
      {d.next_action && <p className="mt-1 text-sm">Next: {d.next_action}{d.next_action_on && ` (${d.next_action_on})`}</p>}
      {d.lost_reason && <p className="mt-1 text-sm text-muted">Lost: {d.lost_reason}</p>}
      <ErrorText>{error}</ErrorText>
      <div className="mt-3 flex flex-wrap gap-2">
        {open && <Button onClick={() => void won()}>Won → project</Button>}
        {open && <Button variant="ghost" onClick={() => void lost()}>Lost</Button>}
        <Button variant="ghost" onClick={() => setEditing(true)}>Edit</Button>
      </div>
      <h3 className="mt-4 mb-2 text-sm font-semibold">Proposal {mine[0] ? `v${mine[0].data.version}` : ""}</h3>
      <ProposalEditor key={mine[0]?.id ?? "new"} deal={deal} proposal={mine[0]} onSaved={onChanged} />
    </Card>
  );
}

export function PipelinePanel({ clients }: { clients: ClientItem[] }) {
  const summary = useApi(() => unwrap(api.GET("/api/d/f9/pipeline")));
  const deals = useApi(() => f9.list<DealData>({ kind: "deal" }));
  const proposals = useApi(() => f9.list<ProposalData>({ kind: "proposal" }));
  const [selected, setSelected] = useState<number | null>(null);
  const [adding, setAdding] = useState(false);
  const reload = () => {
    summary.reload();
    deals.reload();
    proposals.reload();
  };
  const s = summary.data;
  const current = deals.data?.find((d) => d.id === selected);

  if (clients.length === 0) return <Card><Empty>Add a client first; every deal belongs to one.</Empty></Card>;
  return (
    <div className="flex flex-col gap-4">
      <Card>
        <ErrorText>{summary.error || deals.error}</ErrorText>
        {!s && <Spinner label="Loading pipeline" />}
        {s && (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <Stat label="Weighted pipeline (estimate)" value={inr(s.weighted_total)} hint={`Open value ${inr(s.open_value)}`} />
            <Stat label="Win rate (180 days)" value={s.win_rate === null ? "—" : `${Math.round(Number(s.win_rate) * 100)}%`} hint={`${s.won} won · ${s.lost} lost`} />
            <Stat label="Going cold" value={s.stale.length} hint="Overdue next action or 14 days quiet" />
          </div>
        )}
      </Card>
      {s && s.stale.length > 0 && (
        <Card title="Overdue next actions">
          <ul className="flex flex-col divide-y divide-border text-sm">
            {s.stale.map((d) => (
              <li key={d.deal_id} className="py-2">
                <button type="button" className="text-left" onClick={() => setSelected(d.deal_id)}>
                  <span className="font-medium">{d.title}</span> · {inr(d.value)}
                  <div className="text-xs text-danger">{d.reason}{d.next_action && ` · ${d.next_action}`}</div>
                </button>
              </li>
            ))}
          </ul>
        </Card>
      )}
      <div className="grid gap-4 lg:grid-cols-[1fr_1fr]">
        <Card title="Stages" action={<Button className="px-2 py-1" onClick={() => setAdding(true)}>+ Deal</Button>}>
          {adding && (
            <div className="mb-4 border-b border-border pb-4">
              <DealForm clients={clients} onCancel={() => setAdding(false)} onSaved={() => { setAdding(false); reload(); }} />
            </div>
          )}
          {deals.data?.length === 0 && <Empty>No deals yet.</Empty>}
          <div className="flex flex-col gap-3">
            {STAGES.map((stage) => {
              const inStage = deals.data?.filter((d) => d.data.stage === stage) ?? [];
              const total = s?.stages.find((x) => x.stage === stage);
              if (inStage.length === 0) return null;
              return (
                <section key={stage}>
                  <h3 className="flex justify-between text-xs font-semibold text-muted uppercase">
                    <span>{label(stage)} ({inStage.length})</span>
                    <span>{inr(total?.value ?? "0")}</span>
                  </h3>
                  <ul className="mt-1 flex flex-col gap-1">
                    {inStage.map((d) => (
                      <li key={d.id}>
                        <button
                          type="button"
                          onClick={() => setSelected(d.id)}
                          className={cx("w-full rounded-lg px-3 py-2 text-left text-sm hover:bg-background", selected === d.id && "bg-accent-soft")}
                        >
                          <div className="flex gap-2">
                            <span className="min-w-0 flex-1 truncate font-medium">{d.title}</span>
                            <span className="tabular-nums">{inr(d.data.value)}</span>
                          </div>
                          {d.data.next_action_on && <div className="text-xs text-muted">Next {d.data.next_action_on}</div>}
                        </button>
                      </li>
                    ))}
                  </ul>
                </section>
              );
            })}
          </div>
        </Card>
        {current ? (
          <DealDetail key={current.id} deal={current} clients={clients} proposals={proposals.data ?? []} onChanged={reload} />
        ) : (
          <Card><Empty>Pick a deal to see its proposal. Today is {indiaToday()} (India).</Empty></Card>
        )}
      </div>
    </div>
  );
}
