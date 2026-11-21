"use client";

import { type FormEvent, useState } from "react";

import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner } from "@/components/ui";
import { api, type Schemas, unwrap } from "@/lib/api";
import type { DeptItem } from "@/lib/dept";
import { useApi } from "@/lib/use-api";

import { EVENT_LABELS, EVENT_TYPES, type EventType, num, pct, STATE_CLASS } from "./logic";
import { message, ngo } from "./types";

type ProgrammeData = {
  name: string;
  event_type: EventType | null;
  schedule_vii_item: string | null;
  sdgs: number[];
  problem: string | null;
  long_term_goal: string | null;
};
type IndicatorData = {
  level: string;
  statement: string;
  unit: string;
  baseline: string;
  target: string;
  target_date: string;
  source: string;
  source_field: string | null;
  means_of_verification: string | null;
};
type Draft = { level: string; statement: string; unit: string; means_of_verification: string };
const OUTPUT_SOURCES = ["waste_kg", "plastic_kg", "bags", "km_cleaned", "donors_registered", "units_collected", "participants"];

function NewProgramme({ onCreated }: { onCreated: (id: number) => void }) {
  const [name, setName] = useState("");
  const [type, setType] = useState<EventType>("beach_cleanup");
  const [problem, setProblem] = useState("");
  const [goal, setGoal] = useState("");
  const [error, setError] = useState("");

  async function save(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      const item = await ngo.create<ProgrammeData>({
        kind: "programme",
        title: name,
        data: { name, event_type: type, schedule_vii_item: null, sdgs: [], problem: problem || null, long_term_goal: goal || null },
      });
      setName("");
      onCreated(item.id);
    } catch (err) {
      setError(message(err, "Could not create the programme"));
    }
  }

  return (
    <form onSubmit={save} className="flex flex-col gap-2">
      <Field label="Programme name">
        <Input required maxLength={200} value={name} onChange={(e) => setName(e.target.value)} placeholder="Clean Vizag beaches" />
      </Field>
      <Field label="Event type it runs">
        <select className={inputClass} value={type} onChange={(e) => setType(e.target.value as EventType)}>
          {EVENT_TYPES.map((t) => (
            <option key={t} value={t}>
              {EVENT_LABELS[t]}
            </option>
          ))}
        </select>
      </Field>
      <Field label="Problem">
        <Input maxLength={2000} value={problem} onChange={(e) => setProblem(e.target.value)} />
      </Field>
      <Field label="Long-term goal">
        <Input maxLength={2000} value={goal} onChange={(e) => setGoal(e.target.value)} />
      </Field>
      <ErrorText>{error}</ErrorText>
      <Button type="submit">Create programme</Button>
    </form>
  );
}

function IndicatorForm({ programmeId, draft, onSaved }: { programmeId: number; draft: Draft | null; onSaved: () => void }) {
  const [level, setLevel] = useState(draft?.level ?? "output");
  const [statement, setStatement] = useState(draft?.statement ?? "");
  const [unit, setUnit] = useState(draft?.unit ?? "");
  const [baseline, setBaseline] = useState("0");
  const [target, setTarget] = useState("");
  const [targetDate, setTargetDate] = useState("");
  const [sourceField, setSourceField] = useState("");
  const [error, setError] = useState("");

  async function save(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await ngo.create({
        kind: "indicator",
        title: statement.slice(0, 300),
        data: {
          programme_id: programmeId,
          level,
          statement,
          unit,
          baseline,
          target,
          target_date: targetDate,
          means_of_verification: draft?.means_of_verification || null,
          source: sourceField ? "event_outputs" : "manual",
          source_field: sourceField || null,
        },
      });
      setStatement("");
      setTarget("");
      onSaved();
    } catch (err) {
      setError(message(err, "Could not save the indicator"));
    }
  }

  return (
    <form onSubmit={save} className="flex flex-col gap-2">
      <div className="grid grid-cols-2 gap-2">
        <Field label="Level">
          <select className={inputClass} value={level} onChange={(e) => setLevel(e.target.value)}>
            <option value="goal">Goal</option>
            <option value="outcome">Outcome</option>
            <option value="output">Output</option>
          </select>
        </Field>
        <Field label="Unit">
          <Input maxLength={40} value={unit} onChange={(e) => setUnit(e.target.value)} placeholder="kg" />
        </Field>
      </div>
      <Field label="Indicator (SMART)">
        <Input required maxLength={500} value={statement} onChange={(e) => setStatement(e.target.value)} />
      </Field>
      <div className="grid grid-cols-3 gap-2">
        <Field label="Baseline">
          <Input required type="number" step="0.01" value={baseline} onChange={(e) => setBaseline(e.target.value)} />
        </Field>
        <Field label="Target">
          <Input required type="number" step="0.01" value={target} onChange={(e) => setTarget(e.target.value)} />
        </Field>
        <Field label="By">
          <Input required type="date" value={targetDate} onChange={(e) => setTargetDate(e.target.value)} />
        </Field>
      </div>
      <Field label="Actual comes from">
        <select className={inputClass} value={sourceField} onChange={(e) => setSourceField(e.target.value)}>
          <option value="">Readings I enter</option>
          {OUTPUT_SOURCES.map((f) => (
            <option key={f} value={f}>
              Sum of event outputs: {f.replace("_", " ")}
            </option>
          ))}
        </select>
      </Field>
      <ErrorText>{error}</ErrorText>
      <Button type="submit">Add indicator</Button>
    </form>
  );
}

function ReadingButton({ row, onSaved }: { row: Schemas["NgoIndicatorRow"]; onSaved: () => void }) {
  const [value, setValue] = useState("");
  const [error, setError] = useState("");
  const today = new Date().toISOString().slice(0, 10);
  if ((row.indicator.data as IndicatorData).source !== "manual") return null;

  async function save() {
    setError("");
    try {
      await ngo.create({ kind: "indicator_reading", title: "Reading", data: { indicator_id: row.indicator.id, value, on: today } });
      setValue("");
      onSaved();
    } catch (err) {
      setError(message(err, "Could not save the reading"));
    }
  }

  return (
    <div className="mt-1 flex gap-2">
      <Input type="number" step="0.01" placeholder="New reading" value={value} onChange={(e) => setValue(e.target.value)} aria-label="New reading" />
      <Button variant="ghost" disabled={!value} onClick={() => void save()}>
        Add
      </Button>
      <ErrorText>{error}</ErrorText>
    </div>
  );
}

function Logframe({ programme }: { programme: DeptItem<ProgrammeData> }) {
  const frame = useApi(
    () => unwrap(api.GET("/api/d/ngo/programmes/{programme_id}/logframe", { params: { path: { programme_id: programme.id } } })),
    String(programme.id),
  );
  const [draft, setDraft] = useState<Schemas["NgoTocDraftOut"] | null>(null);
  const [picked, setPicked] = useState<Draft | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function makeDraft() {
    setBusy(true);
    setError("");
    try {
      setDraft(
        await unwrap(api.POST("/api/d/ngo/programmes/{programme_id}/toc-draft", { params: { path: { programme_id: programme.id } } })),
      );
    } catch (err) {
      setError(message(err, "Could not draft"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <Card title={`Logframe: ${programme.data.name}`}>
        <ErrorText>{frame.error || error}</ErrorText>
        {frame.loading && !frame.data && <Spinner label="Loading logframe" />}
        {frame.data && frame.data.rows.length === 0 && <Empty>No indicators yet.</Empty>}
        <ul className="flex flex-col divide-y divide-border">
          {frame.data?.rows.map((r) => {
            const d = r.indicator.data as IndicatorData;
            return (
              <li key={r.indicator.id} className="py-2 text-sm">
                <div className="flex items-start gap-2">
                  <span className="min-w-0 flex-1">
                    <span className="text-xs text-muted uppercase">{d.level}</span>
                    <span className="block font-medium break-words">{d.statement}</span>
                    <span className="block text-xs text-muted">
                      {num(d.baseline)} → {num(d.target)} {d.unit} by {d.target_date} · actual {num(r.actual)} {d.unit}
                    </span>
                  </span>
                  <span className={cx("shrink-0 text-right text-xs", r.rag && STATE_CLASS[r.rag])}>
                    {pct(r.progress_display_pct)}
                    <span className="block text-muted">pace {pct(r.expected_pct)}</span>
                  </span>
                </div>
                <div className="mt-1 h-1.5 rounded-full bg-background" aria-hidden>
                  <div
                    className={cx("h-1.5 rounded-full", r.rag === "red" ? "bg-danger" : r.rag === "amber" ? "bg-warning" : "bg-success")}
                    style={{ width: `${Number(r.progress_display_pct ?? 0)}%` }}
                  />
                </div>
                <ReadingButton row={r} onSaved={frame.reload} />
              </li>
            );
          })}
        </ul>
      </Card>
      <Card title="Add an indicator">
        <IndicatorForm key={picked?.statement ?? "new"} programmeId={programme.id} draft={picked} onSaved={frame.reload} />
      </Card>
      <Card title="Theory of Change draft">
        <Button variant="ghost" disabled={busy} onClick={() => void makeDraft()}>
          {busy ? "Drafting…" : "Draft outcomes and indicators"}
        </Button>
        {draft && (
          <div className="mt-2 text-sm">
            <p className={cx("mb-2 text-xs", draft.source === "ai" ? "text-accent" : "text-warning")}>{draft.note}</p>
            <h3 className="font-semibold">Outcomes</h3>
            <ul className="mb-2 list-disc pl-5">
              {draft.draft.outcomes.map((o) => (
                <li key={o}>{o}</li>
              ))}
            </ul>
            <h3 className="font-semibold">Indicators (tap to use)</h3>
            <ul className="flex flex-col gap-1">
              {draft.draft.indicators.map((i) => (
                <li key={i.statement}>
                  <button
                    type="button"
                    className="w-full rounded-lg px-2 py-1 text-left hover:bg-background"
                    onClick={() => setPicked({ level: i.level, statement: i.statement, unit: i.unit ?? "", means_of_verification: i.means_of_verification ?? "" })}
                  >
                    <span className="text-xs text-muted uppercase">{i.level}</span> {i.statement}
                  </button>
                </li>
              ))}
            </ul>
            {(draft.draft.assumptions ?? []).length > 0 && (
              <p className="mt-2 text-xs text-muted">Assumptions: {(draft.draft.assumptions ?? []).join("; ")}</p>
            )}
          </div>
        )}
      </Card>
    </div>
  );
}

export function ProgrammesPanel() {
  const programmes = useApi(() => ngo.list<ProgrammeData>({ kind: "programme" }));
  const [selected, setSelected] = useState<number | null>(null);
  const list = programmes.data ?? [];
  const current = list.find((p) => p.id === selected) ?? list[0];

  return (
    <div className="grid gap-4 lg:grid-cols-[20rem_1fr]">
      <div className="flex flex-col gap-4">
        <Card title={`Programmes (${list.length})`}>
          <ErrorText>{programmes.error}</ErrorText>
          {list.length === 0 && <Empty>No programmes yet.</Empty>}
          <ul className="flex flex-col gap-1">
            {list.map((p) => (
              <li key={p.id}>
                <button
                  type="button"
                  onClick={() => setSelected(p.id)}
                  aria-current={current?.id === p.id}
                  className={cx("w-full rounded-lg px-3 py-2 text-left text-sm hover:bg-background", current?.id === p.id && "bg-accent-soft")}
                >
                  <span className="font-medium">{p.data.name}</span>
                  {p.data.event_type && <span className="block text-xs text-muted">{EVENT_LABELS[p.data.event_type]}</span>}
                </button>
              </li>
            ))}
          </ul>
        </Card>
        <Card title="New programme">
          <NewProgramme
            onCreated={(id) => {
              setSelected(id);
              programmes.reload();
            }}
          />
        </Card>
      </div>
      {current ? <Logframe key={current.id} programme={current} /> : <Card><Empty>Create a programme to build its logframe.</Empty></Card>}
    </div>
  );
}
