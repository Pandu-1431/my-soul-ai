"use client";

import { type FormEvent, useState } from "react";

import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { deptApi } from "@/lib/dept";
import { useApi } from "@/lib/use-api";

import { formatMoney } from "./finance";
import { barPercent, checkVentureModel, show, STAGES, VENTURE_FIELDS, VENTURE_TYPES, ventureModelBody } from "./invest";

const finance = deptApi("finance");

type Venture = Schemas["Venture"];

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function Results({ r }: { r: Schemas["VentureCalcOut"] }) {
  const rows: [string, string, string][] = [
    ["Contribution margin", `${formatMoney(r.contribution_margin)} (${r.contribution_margin_percent}%)`, r.formulas.contribution_margin],
    ["Break-even units / month", show(r.break_even_units), r.formulas.break_even_units],
    ["LTV", r.ltv === null ? "∞ (set churn)" : formatMoney(r.ltv), r.formulas.ltv],
    ["LTV : CAC", show(r.ltv_to_cac), r.formulas.ltv_to_cac],
    ["CAC payback", show(r.cac_payback_months, " months"), r.formulas.cac_payback_months],
    ["Net burn / month", formatMoney(r.net_burn), r.formulas.net_burn],
    ["Runway", r.default_alive ? "Default alive" : show(r.runway_months, " months"), r.formulas.runway_months],
  ];
  return (
    <div className="flex flex-col gap-2">
      <ul className="flex flex-col divide-y divide-border text-sm">
        {rows.map(([label, value, formula]) => (
          <li key={label} className="py-1.5">
            <div className="flex justify-between gap-2">
              <span>{label}</span>
              <span className="text-right font-semibold break-all">{value}</span>
            </div>
            <div className="text-xs text-muted">{formula}</div>
          </li>
        ))}
      </ul>
      {r.notes.map((n) => (
        <p key={n} className="text-xs text-warning">
          {n}
        </p>
      ))}
    </div>
  );
}

function ModelForm({ ventureId, initial, onSaved }: { ventureId: number; initial?: Record<string, string>; onSaved: () => void }) {
  const [values, setValues] = useState<Record<string, string>>(
    () => initial ?? Object.fromEntries(VENTURE_FIELDS.map((f) => [f.name, f.initial])),
  );
  const [preview, setPreview] = useState<Schemas["VentureCalcOut"] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(save: boolean) {
    const problem = checkVentureModel(values);
    if (problem) {
      setError(problem);
      return;
    }
    setBusy(true);
    setError("");
    try {
      const body = ventureModelBody(values);
      if (save) {
        await finance.create({ kind: "venture_model", title: `Model for venture ${ventureId}`, data: { ...body, venture_id: ventureId } });
        onSaved();
      } else {
        setPreview(await unwrap(api.POST("/api/d/finance/venture/calc", { body: body as Schemas["VentureModelIn-Input"] })));
      }
    } catch (err) {
      setError(message(err, "Could not calculate"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      onSubmit={(e: FormEvent) => {
        e.preventDefault();
        void run(false);
      }}
      className="flex flex-col gap-3"
    >
      <div className="grid grid-cols-2 gap-3">
        {VENTURE_FIELDS.map((f) => (
          <Field key={f.name} label={f.label}>
            <Input inputMode="decimal" value={values[f.name] ?? ""} onChange={(e) => setValues({ ...values, [f.name]: e.target.value })} />
          </Field>
        ))}
      </div>
      <ErrorText>{error}</ErrorText>
      <div className="flex gap-2">
        <Button type="submit" variant="ghost" disabled={busy} className="flex-1">
          Preview
        </Button>
        <Button type="button" disabled={busy} className="flex-1" onClick={() => void run(true)}>
          Save model
        </Button>
      </div>
      {preview && <Results r={preview} />}
    </form>
  );
}

function Experiments({ ventureId, items, onChange }: { ventureId: number; items: Record<string, unknown>[]; onChange: () => void }) {
  const [hypothesis, setHypothesis] = useState("");
  const [metric, setMetric] = useState("");
  const [target, setTarget] = useState("");
  const [cost, setCost] = useState("0");
  const [error, setError] = useState("");

  async function add(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await finance.create({
        kind: "experiment",
        title: hypothesis.trim().slice(0, 300) || "Experiment",
        data: { venture_id: ventureId, hypothesis, metric, target: target.trim() || "0", cost: cost.trim() || "0" },
      });
      setHypothesis("");
      setMetric("");
      setTarget("");
      setCost("0");
      onChange();
    } catch (err) {
      setError(message(err, "Could not save"));
    }
  }

  async function decide(id: number, decision: string) {
    try {
      await finance.update(id, { data: { decision } });
      onChange();
    } catch (err) {
      setError(message(err, "Could not update"));
    }
  }

  return (
    <div className="flex flex-col gap-2">
      {items.length === 0 && <Empty>No experiments yet: test the riskiest assumption cheaply.</Empty>}
      <ul className="flex flex-col divide-y divide-border text-sm">
        {items.map((e) => (
          <li key={String(e.id)} className="py-2">
            <div className="break-words">{String(e.hypothesis)}</div>
            <div className="text-xs text-muted">
              {String(e.metric)} target {String(e.target)} · result {show(e.result as string | null)} · cost {formatMoney(String(e.cost))}
            </div>
            <div className="mt-1 flex flex-wrap gap-1">
              {["keep", "pivot", "kill"].map((d) => (
                <button
                  key={d}
                  onClick={() => void decide(Number(e.id), d)}
                  className={cx("rounded-lg px-2 py-0.5 text-xs", e.decision === d ? "bg-accent-soft font-medium text-accent" : "text-muted")}
                >
                  {d}
                </button>
              ))}
            </div>
          </li>
        ))}
      </ul>
      <form onSubmit={add} className="grid grid-cols-2 gap-2">
        <div className="col-span-2">
          <Input required maxLength={2000} value={hypothesis} onChange={(e) => setHypothesis(e.target.value)} placeholder="Hypothesis" aria-label="Hypothesis" />
        </div>
        <Input maxLength={200} value={metric} onChange={(e) => setMetric(e.target.value)} placeholder="Metric" aria-label="Metric" />
        <Input inputMode="decimal" value={target} onChange={(e) => setTarget(e.target.value)} placeholder="Target" aria-label="Target" />
        <Input inputMode="decimal" value={cost} onChange={(e) => setCost(e.target.value)} placeholder="Cost ₹" aria-label="Cost" />
        <Button type="submit" variant="ghost">
          Add experiment
        </Button>
      </form>
      <ErrorText>{error}</ErrorText>
    </div>
  );
}

function Critique({ ventureId }: { ventureId: number }) {
  const [answer, setAnswer] = useState<Schemas["CritiqueOut"] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function ask() {
    setBusy(true);
    setError("");
    try {
      setAnswer(await unwrap(api.POST("/api/d/finance/ventures/{item_id}/critique", { params: { path: { item_id: ventureId } } })));
    } catch (err) {
      setError(message(err, "Could not critique"));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="flex flex-col gap-2">
      <Button variant="ghost" onClick={() => void ask()} disabled={busy}>
        {busy ? "Thinking…" : "Riskiest assumptions (AI)"}
      </Button>
      <ErrorText>{error}</ErrorText>
      {answer && (
        <div className={cx("rounded-lg p-3 text-sm", answer.connected ? "bg-background" : "bg-accent-soft")}>
          {!answer.connected && <div className="mb-1 text-xs font-semibold text-warning">Mock AI: a fixed checklist for this type</div>}
          <ul className="flex flex-col gap-1">
            {answer.items.map((i) => (
              <li key={i.assumption}>
                <span className="font-medium">{i.assumption}</span>
                <div className="text-xs text-muted">Cheapest test: {i.cheapest_test}</div>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function Detail({ id, onClose }: { id: number; onClose: () => void }) {
  const [version, setVersion] = useState(0);
  const reload = () => setVersion((v) => v + 1);
  const data = useApi(
    () => unwrap(api.GET("/api/d/finance/ventures/{item_id}/summary", { params: { path: { item_id: id } } })),
    `${id}#${version}`,
  );
  const s = data.data;
  const initial = s?.model
    ? Object.fromEntries(VENTURE_FIELDS.map((f) => [f.name, String((s.model?.inputs as Record<string, unknown>)[f.name] ?? "")]))
    : undefined;
  return (
    <Card title={s ? s.title : "Venture"} action={<Button variant="ghost" onClick={onClose}>Close</Button>}>
      <ErrorText>{data.error}</ErrorText>
      {data.loading && !s && <Spinner />}
      {s && (
        <div className="grid gap-4 md:grid-cols-2">
          <div className="flex flex-col gap-2 text-sm">
            <div className="text-xs text-muted">
              {s.venture.vtype} · {s.venture.stage}
              {s.venture.legal_form ? ` · ${s.venture.legal_form}` : ""}
            </div>
            {(
              [
                ["Problem", s.venture.problem],
                ["Customer", s.venture.customer],
                ["Unique value", s.venture.uvp],
                ["Riskiest assumption", s.venture.riskiest_assumption],
                ["Kill criteria", s.venture.kill_criteria],
              ] as const
            ).map(([label, text]) =>
              text ? (
                <p key={label} className="break-words whitespace-pre-wrap">
                  <span className="font-medium">{label}: </span>
                  {text}
                </p>
              ) : null,
            )}
            <Stat
              label="Capital used"
              value={`${s.capital_used_percent}%`}
              hint={`${formatMoney(s.spend)} of ${formatMoney(s.venture.capital_cap)} cap`}
            />
            <p className="text-xs text-muted">{s.spend_note}</p>
            <Critique ventureId={id} />
          </div>
          <div className="flex flex-col gap-3">
            <h3 className="text-sm font-semibold">Unit economics and runway</h3>
            {s.model ? <Results r={s.model} /> : <Empty>No saved model yet.</Empty>}
            <details>
              <summary className="cursor-pointer text-sm text-muted">{s.model ? "Update the model" : "Add a model"}</summary>
              <div className="mt-2">
                <ModelForm key={`${s.model_item_id}`} ventureId={id} initial={initial} onSaved={reload} />
              </div>
            </details>
            <h3 className="text-sm font-semibold">Experiment log</h3>
            <Experiments ventureId={id} items={s.experiments} onChange={reload} />
          </div>
        </div>
      )}
    </Card>
  );
}

function NewVenture({ onSaved }: { onSaved: () => void }) {
  const [title, setTitle] = useState("");
  const [vtype, setVtype] = useState<Venture["vtype"]>("app");
  const [cap, setCap] = useState("");
  const [problem, setProblem] = useState("");
  const [customer, setCustomer] = useState("");
  const [uvp, setUvp] = useState("");
  const [risk, setRisk] = useState("");
  const [kill, setKill] = useState("");
  const [error, setError] = useState("");

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!/^\d+(\.\d{1,2})?$/.test(cap.trim()) || Number(cap) <= 0) {
      setError("Capital cap: the most you are willing to lose (₹, more than 0)");
      return;
    }
    setError("");
    try {
      await finance.create({
        kind: "venture",
        title: title.trim(),
        data: { vtype, capital_cap: cap.trim(), problem, customer, uvp, riskiest_assumption: risk, kill_criteria: kill },
      });
      setTitle("");
      setCap("");
      setProblem("");
      setCustomer("");
      setUvp("");
      setRisk("");
      setKill("");
      onSaved();
    } catch (err) {
      setError(message(err, "Could not save"));
    }
  }

  const area = (label: string, value: string, set: (v: string) => void) => (
    <Field label={label}>
      <textarea rows={2} maxLength={5000} className={inputClass} value={value} onChange={(e) => set(e.target.value)} />
    </Field>
  );

  return (
    <form onSubmit={submit} className="flex flex-col gap-3">
      <div className="grid grid-cols-2 gap-3">
        <Field label="Name">
          <Input required maxLength={300} value={title} onChange={(e) => setTitle(e.target.value)} />
        </Field>
        <Field label="Type">
          <select className={inputClass} value={vtype} onChange={(e) => setVtype(e.target.value as Venture["vtype"])}>
            {VENTURE_TYPES.map((t) => (
              <option key={t.value} value={t.value}>
                {t.label}
              </option>
            ))}
          </select>
        </Field>
      </div>
      <Field label="Capital cap (₹): most you can lose">
        <Input inputMode="decimal" value={cap} onChange={(e) => setCap(e.target.value)} />
      </Field>
      {area("Problem", problem, setProblem)}
      {area("Customer", customer, setCustomer)}
      {area("Unique value proposition", uvp, setUvp)}
      {area("Riskiest assumption", risk, setRisk)}
      {area("Kill criteria: what result stops the spending?", kill, setKill)}
      <ErrorText>{error}</ErrorText>
      <Button type="submit">Add venture</Button>
    </form>
  );
}

export function Ventures() {
  const [version, setVersion] = useState(0);
  const list = useApi(() => finance.list<Venture>({ kind: "venture" }), String(version));
  const [open, setOpen] = useState<number | null>(null);
  const [error, setError] = useState("");

  async function setStage(id: number, stage: string) {
    try {
      await finance.update(id, { data: { stage } });
      setVersion((v) => v + 1);
    } catch (err) {
      setError(message(err, "Could not update"));
    }
  }

  return (
    <div className="flex flex-col gap-4">
      {open !== null && <Detail key={open} id={open} onClose={() => setOpen(null)} />}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Ventures">
          <ErrorText>{list.error || error}</ErrorText>
          {list.loading && !list.data && <Spinner />}
          {list.data?.length === 0 && <Empty>No ventures yet. Write the one-pager before spending money.</Empty>}
          <ul className="flex flex-col gap-2">
            {list.data?.map((v) => (
              <li key={v.id} className="rounded-lg border border-border p-3 text-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <button className="min-w-0 text-left font-medium break-words text-accent" onClick={() => setOpen(v.id)}>
                    {v.title}
                  </button>
                  <select
                    aria-label={`Stage of ${v.title}`}
                    className="rounded-full bg-accent-soft px-2 py-0.5 text-xs text-accent"
                    value={v.data.stage ?? "idea"}
                    onChange={(e) => void setStage(v.id, e.target.value)}
                  >
                    {STAGES.map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="mt-1 text-xs text-muted">
                  {VENTURE_TYPES.find((t) => t.value === v.data.vtype)?.label} · cap {formatMoney(v.data.capital_cap)}
                </div>
                <VentureBar id={v.id} version={version} />
              </li>
            ))}
          </ul>
        </Card>
        <Card title="New venture one-pager">
          <NewVenture onSaved={() => setVersion((v) => v + 1)} />
        </Card>
      </div>
    </div>
  );
}

function VentureBar({ id, version }: { id: number; version: number }) {
  const data = useApi(
    () => unwrap(api.GET("/api/d/finance/ventures/{item_id}/summary", { params: { path: { item_id: id } } })),
    `${id}#${version}`,
  );
  const s = data.data;
  if (!s) return null;
  const pct = barPercent(s.capital_used_percent);
  return (
    <div className="mt-2">
      <div className="flex justify-between text-xs text-muted">
        <span>Capital used {s.capital_used_percent}%</span>
        <span>
          {s.model ? (s.model.default_alive ? "Default alive" : `Runway ${show(s.model.runway_months, " mo")}`) : "No model"}
        </span>
      </div>
      <div className="mt-1 h-1.5 rounded-full bg-background" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
        <div className={cx("h-1.5 rounded-full", pct >= 80 ? "bg-danger" : "bg-accent")} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
