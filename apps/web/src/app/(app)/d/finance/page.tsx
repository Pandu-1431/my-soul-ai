"use client";

import { type FormEvent, useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Markdown } from "@/components/markdown";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { ApiError } from "@/lib/api";
import { deptApi, type DeptItem } from "@/lib/dept";
import { shortTime } from "@/lib/format";
import { useApi } from "@/lib/use-api";

import { Decisions } from "./decisions";
import {
  buildBody,
  CALCULATORS,
  type CalcId,
  type CalcSpec,
  checkField,
  DISCLAIMER,
  formatMoney,
  formatPercent,
} from "./finance";
import { MarketTile, Portfolio } from "./portfolio";
import { Ventures } from "./ventures";

const finance = deptApi("finance");

type Watch = { symbol: string; name: string; thesis: string; risks: string };
type Note = { topic: string };
type CalcResult = Record<string, unknown> & { formula: string };

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function initialValues(spec: CalcSpec): Record<string, string> {
  const values: Record<string, string> = Object.fromEntries(spec.fields.map((f) => [f.name, f.initial]));
  if (spec.choice) values[spec.choice.name] = spec.choice.initial;
  return values;
}

function Calculator({ spec }: { spec: CalcSpec }) {
  const [values, setValues] = useState(() => initialValues(spec));
  const [result, setResult] = useState<CalcResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const choice = spec.choice;

  async function run(event: FormEvent) {
    event.preventDefault();
    const problem = spec.fields.map((f) => checkField(f, values[f.name] ?? "")).find(Boolean);
    if (problem) {
      setError(problem);
      return;
    }
    setBusy(true);
    setError("");
    try {
      setResult(await finance.call<CalcResult>("POST", `/calc/${spec.id}`, buildBody(spec, values)));
    } catch (err) {
      setResult(null);
      setError(message(err, "Could not calculate"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid gap-4 md:grid-cols-2">
      <form onSubmit={run} className="flex flex-col gap-3">
        <p className="text-sm text-muted">{spec.blurb}</p>
        {spec.fields.map((f) => (
          <Field key={f.name} label={f.label}>
            <Input
              inputMode="decimal"
              value={values[f.name] ?? ""}
              onChange={(e) => setValues({ ...values, [f.name]: e.target.value })}
            />
          </Field>
        ))}
        {choice && (
          <Field label={choice.label}>
            <select
              className={inputClass}
              value={values[choice.name]}
              onChange={(e) => setValues({ ...values, [choice.name]: e.target.value })}
            >
              {choice.options.map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>
          </Field>
        )}
        <ErrorText>{error}</ErrorText>
        <Button type="submit" disabled={busy}>
          {busy ? "Calculating…" : "Calculate"}
        </Button>
      </form>
      <div className="flex flex-col gap-3" aria-live="polite">
        {result ? (
          <>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 md:grid-cols-1 lg:grid-cols-2">
              {spec.rows.map((row) => (
                <Stat
                  key={row.key}
                  label={row.label}
                  value={
                    <span className="text-xl break-all">
                      {row.unit === "money" ? formatMoney(String(result[row.key])) : formatPercent(String(result[row.key]))}
                    </span>
                  }
                />
              ))}
            </div>
            <p className="text-xs text-muted">
              Formula: {result.formula}. Exact decimal maths, rounded half-up to 2 places.
            </p>
          </>
        ) : (
          <Empty>Enter values and press Calculate.</Empty>
        )}
        <p className="text-xs text-warning">{DISCLAIMER} Real returns vary and are not guaranteed.</p>
      </div>
    </div>
  );
}

function Calculators() {
  const [tab, setTab] = useState<CalcId>("sip");
  const spec = CALCULATORS.find((c) => c.id === tab) ?? CALCULATORS[0];
  return (
    <Card title="Calculators">
      <div role="tablist" aria-label="Calculators" className="mb-4 flex flex-wrap gap-1">
        {CALCULATORS.map((c) => (
          <button
            key={c.id}
            role="tab"
            aria-selected={tab === c.id}
            onClick={() => setTab(c.id)}
            className={cx(
              "rounded-lg px-3 py-1.5 text-sm",
              tab === c.id ? "bg-accent-soft font-medium text-accent" : "text-muted hover:bg-background",
            )}
          >
            {c.label}
          </button>
        ))}
      </div>
      {/* key: each calculator keeps its own inputs and result */}
      <Calculator key={spec.id} spec={spec} />
    </Card>
  );
}

function WatchForm({
  initial,
  onSave,
  onCancel,
}: {
  initial?: DeptItem<Watch>;
  onSave: (title: string, data: Watch) => Promise<unknown>;
  onCancel?: () => void;
}) {
  const [symbol, setSymbol] = useState(initial?.data.symbol ?? "");
  const [name, setName] = useState(initial?.data.name ?? "");
  const [thesis, setThesis] = useState(initial?.data.thesis ?? "");
  const [risks, setRisks] = useState(initial?.data.risks ?? "");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const clean = symbol.trim().toUpperCase();
      await onSave(name.trim() || clean, { symbol: clean, name: name.trim(), thesis, risks });
      if (!initial) {
        setSymbol("");
        setName("");
        setThesis("");
        setRisks("");
      }
    } catch (err) {
      setError(message(err, "Could not save"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-3">
      <div className="grid grid-cols-2 gap-3">
        <Field label="Symbol">
          <Input required maxLength={20} value={symbol} onChange={(e) => setSymbol(e.target.value)} placeholder="INFY" />
        </Field>
        <Field label="Name">
          <Input maxLength={200} value={name} onChange={(e) => setName(e.target.value)} placeholder="Infosys" />
        </Field>
      </div>
      <Field label="Thesis: why you are studying it">
        <textarea rows={2} maxLength={5000} className={inputClass} value={thesis} onChange={(e) => setThesis(e.target.value)} />
      </Field>
      <Field label="Risks: what could go wrong">
        <textarea rows={2} maxLength={5000} className={inputClass} value={risks} onChange={(e) => setRisks(e.target.value)} />
      </Field>
      <ErrorText>{error}</ErrorText>
      <div className="flex gap-2">
        <Button type="submit" disabled={busy} className="flex-1">
          {busy ? "Saving…" : initial ? "Save changes" : "Add to watchlist"}
        </Button>
        {onCancel && (
          <Button type="button" variant="ghost" onClick={onCancel}>
            Cancel
          </Button>
        )}
      </div>
    </form>
  );
}

function Watchlist() {
  const list = useApi(() => finance.list<Watch>({ kind: "watch" }));
  const [editing, setEditing] = useState<number | null>(null);
  const [error, setError] = useState("");

  async function remove(item: DeptItem<Watch>) {
    if (!window.confirm(`Remove ${item.data.symbol} from the watchlist?`)) return;
    setError("");
    try {
      await finance.remove(item.id);
    } catch (err) {
      setError(message(err, "Could not delete"));
    }
    list.reload();
  }

  return (
    <Card title="Watchlist">
      <p className="mb-3 rounded-lg bg-background p-3 text-xs text-muted">
        Your own research notes. End-of-day prices for NSE symbols in your ledger and watchlist are fetched with the
        portfolio refresh (free AMFI/NSE files, weekly by default); there are no live or intraday prices.
      </p>
      <WatchForm
        onSave={async (title, data) => {
          await finance.create({ kind: "watch", title, data });
          list.reload();
        }}
      />
      <div className="mt-4">
        <ErrorText>{list.error || error}</ErrorText>
        {list.loading && !list.data && <Spinner />}
        {list.data?.length === 0 && <Empty>Nothing on your watchlist yet.</Empty>}
        <ul className="flex flex-col divide-y divide-border">
          {list.data?.map((item) =>
            editing === item.id ? (
              <li key={item.id} className="py-3">
                <WatchForm
                  initial={item}
                  onSave={async (title, data) => {
                    await finance.update(item.id, { title, data });
                    setEditing(null);
                    list.reload();
                  }}
                  onCancel={() => setEditing(null)}
                />
              </li>
            ) : (
              <li key={item.id} className="flex items-start gap-3 py-3">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-baseline gap-2">
                    <span className="font-mono font-semibold">{item.data.symbol}</span>
                    {item.data.name && <span className="text-sm text-muted">{item.data.name}</span>}
                  </div>
                  {item.data.thesis && (
                    <p className="mt-1 text-sm break-words whitespace-pre-wrap">
                      <span className="font-medium text-success">Thesis: </span>
                      {item.data.thesis}
                    </p>
                  )}
                  {item.data.risks && (
                    <p className="mt-1 text-sm break-words whitespace-pre-wrap">
                      <span className="font-medium text-danger">Risks: </span>
                      {item.data.risks}
                    </p>
                  )}
                  <div className="mt-1 text-xs text-muted">updated {shortTime(item.updated_at)}</div>
                </div>
                <div className="flex shrink-0 flex-col items-end gap-1">
                  <Button variant="ghost" onClick={() => setEditing(item.id)} aria-label={`Edit ${item.data.symbol}`}>
                    Edit
                  </Button>
                  <Button variant="danger" onClick={() => void remove(item)} aria-label={`Delete ${item.data.symbol}`}>
                    Delete
                  </Button>
                </div>
              </li>
            ),
          )}
        </ul>
      </div>
    </Card>
  );
}

function Notes() {
  const list = useApi(() => finance.list<Note>({ kind: "note" }));
  const [topic, setTopic] = useState("");
  const [text, setText] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function add(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await finance.create({ kind: "note", title: topic.trim(), body: text, data: { topic: topic.trim() } });
      setTopic("");
      setText("");
      list.reload();
    } catch (err) {
      setError(message(err, "Could not save"));
    } finally {
      setBusy(false);
    }
  }

  async function remove(item: DeptItem<Note>) {
    if (!window.confirm(`Delete the note "${item.title}"?`)) return;
    setError("");
    try {
      await finance.remove(item.id);
    } catch (err) {
      setError(message(err, "Could not delete"));
    }
    list.reload();
  }

  return (
    <Card title="Learning notes">
      <form onSubmit={add} className="flex flex-col gap-3">
        <Field label="Topic">
          <Input required maxLength={200} value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="Index funds" />
        </Field>
        <Field label="Note">
          <textarea rows={3} maxLength={20000} className={inputClass} value={text} onChange={(e) => setText(e.target.value)} />
        </Field>
        <Button type="submit" disabled={busy}>
          {busy ? "Saving…" : "Save note"}
        </Button>
      </form>
      <div className="mt-4">
        <ErrorText>{list.error || error}</ErrorText>
        {list.loading && !list.data && <Spinner />}
        {list.data?.length === 0 && <Empty>No notes yet.</Empty>}
        <ul className="flex flex-col divide-y divide-border">
          {list.data?.map((item) => (
            <li key={item.id} className="flex items-start gap-3 py-3">
              <div className="min-w-0 flex-1">
                <div className="font-medium">{item.data.topic}</div>
                {item.body && <p className="mt-1 text-sm break-words whitespace-pre-wrap text-muted">{item.body}</p>}
                <div className="mt-1 text-xs text-muted">{shortTime(item.created_at)}</div>
              </div>
              <Button variant="danger" onClick={() => void remove(item)} aria-label={`Delete ${item.title}`}>
                Delete
              </Button>
            </li>
          ))}
        </ul>
      </div>
    </Card>
  );
}

function Explain() {
  const [topic, setTopic] = useState("");
  const [answer, setAnswer] = useState<{ text: string; connected: boolean } | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function ask(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      setAnswer(await finance.call<{ text: string; connected: boolean }>("POST", "/explain", { topic }));
    } catch (err) {
      setError(message(err, "Could not get an explanation"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title="Explain a concept">
      <form onSubmit={ask} className="flex flex-col gap-2 sm:flex-row">
        <Input
          required
          maxLength={300}
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          placeholder="What is an expense ratio?"
          aria-label="Topic to explain"
        />
        <Button type="submit" disabled={busy} className="sm:w-32">
          {busy ? "Thinking…" : "Explain"}
        </Button>
      </form>
      <div className="mt-3">
        <ErrorText>{error}</ErrorText>
        {busy && <Spinner label="Asking the AI" />}
        {answer && (
          <div className={cx("rounded-lg p-3", answer.connected ? "bg-background" : "bg-accent-soft")}>
            {!answer.connected && (
              <div className="mb-2 text-xs font-semibold text-warning">Mock AI / AI unavailable: no explanation generated</div>
            )}
            <Markdown>{answer.text}</Markdown>
          </div>
        )}
      </div>
    </Card>
  );
}

const SECTIONS = [
  { id: "learn", label: "Learn" },
  { id: "portfolio", label: "Portfolio" },
  { id: "decisions", label: "Decisions" },
  { id: "ventures", label: "Ventures" },
] as const;
type SectionId = (typeof SECTIONS)[number]["id"];

export default function FinancePage() {
  const [section, setSection] = useState<SectionId>("learn");
  return (
    <>
      <PageHeader
        title="Investment & Financial Research"
        subtitle="Learn with exact calculators, keep your own ledger, decision journal and venture models. Education only, never advice."
      />
      <div className="flex flex-col gap-4 px-4 pb-8 md:px-8">
        <div role="tablist" aria-label="Finance sections" className="flex flex-wrap gap-1">
          {SECTIONS.map((s) => (
            <button
              key={s.id}
              role="tab"
              aria-selected={section === s.id}
              onClick={() => setSection(s.id)}
              className={cx(
                "rounded-lg px-3 py-1.5 text-sm",
                section === s.id ? "bg-accent-soft font-medium text-accent" : "text-muted hover:bg-surface",
              )}
            >
              {s.label}
            </button>
          ))}
        </div>
        {section === "learn" && (
          <>
            <Calculators />
            <div className="grid gap-4 lg:grid-cols-2">
              <Watchlist />
              <div className="flex flex-col gap-4">
                <Explain />
                <Notes />
              </div>
            </div>
          </>
        )}
        {section === "portfolio" && (
          <>
            <MarketTile />
            <Portfolio />
          </>
        )}
        {section === "decisions" && <Decisions />}
        {section === "ventures" && <Ventures />}
      </div>
    </>
  );
}
