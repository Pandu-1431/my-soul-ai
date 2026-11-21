"use client";

import { type FormEvent, useState } from "react";

import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { blockProblem, CATEGORIES, type Category, percentText, share } from "./blocks";

const ITEMS = "/api/d/daily_life/items";
const ITEM = "/api/d/daily_life/items/{item_id}";

function errorText(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function indiaToday(): string {
  return new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
}

function BlockRow({ block, onChanged }: { block: Schemas["BlockOut"]; onChanged: () => void }) {
  const [actual, setActual] = useState(block.actual_min === null ? "" : String(block.actual_min));
  const [error, setError] = useState("");

  async function save(changes: Record<string, unknown>) {
    setError("");
    try {
      await unwrap(api.PATCH(ITEM, { params: { path: { item_id: block.id } }, body: { data: changes } }));
      onChanged();
    } catch (err) {
      setError(errorText(err, "Could not save"));
    }
  }

  return (
    <li className="flex flex-col gap-1 py-2">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <span className="w-24 shrink-0 tabular-nums text-muted">
          {block.start}–{block.end}
        </span>
        <span className={cx("rounded-full px-2 py-0.5 text-[11px]", block.category === "deep" || block.category === "study" ? "bg-accent-soft text-accent" : "bg-background text-muted")}>
          {block.category}
        </span>
        <span className={cx("min-w-0 flex-1 break-words", block.done && "line-through text-muted")}>{block.title}</span>
        <button className="text-xs text-muted hover:text-danger" onClick={() => void unwrap(api.DELETE(ITEM, { params: { path: { item_id: block.id } } })).then(onChanged)}>
          Delete
        </button>
      </div>
      <form
        className="flex flex-wrap items-center gap-2 pl-0 text-xs sm:pl-26"
        onSubmit={(e) => {
          e.preventDefault();
          const n = Number(actual);
          if (actual.trim() === "" || !Number.isInteger(n) || n < 0) return setError("Actual minutes: a whole number");
          void save({ actual_min: n, done: true });
        }}
      >
        <span className="text-muted">planned {block.planned_min} min · actual</span>
        <Input aria-label={`Actual minutes for ${block.title}`} className="w-20 py-1" inputMode="numeric" value={actual} onChange={(e) => setActual(e.target.value)} />
        <Button type="submit" variant="ghost" className="py-1">
          Save
        </Button>
      </form>
      <ErrorText>{error}</ErrorText>
    </li>
  );
}

export function BlocksCard() {
  const [day, setDay] = useState("");
  const blocks = useApi(() => unwrap(api.GET("/api/d/daily_life/blocks", { params: { query: day ? { date: day } : {} } })), day);
  const [title, setTitle] = useState("");
  const [start, setStart] = useState("06:00");
  const [end, setEnd] = useState("07:30");
  const [category, setCategory] = useState<Category>("deep");
  const [error, setError] = useState("");
  const [draft, setDraft] = useState<Schemas["SuggestOut"] | null>(null);
  const [busy, setBusy] = useState(false);

  async function add(event: FormEvent) {
    event.preventDefault();
    const problem = blockProblem({ start, end }, blocks.data ?? []);
    if (problem) return setError(problem);
    setError("");
    try {
      await unwrap(api.POST(ITEMS, { body: { kind: "time_block", title: title.trim() || category, data: { date: day || indiaToday(), start, end, category } } }));
      setTitle("");
      blocks.reload();
    } catch (err) {
      setError(errorText(err, "Could not add the block"));
    }
  }

  async function suggest() {
    setBusy(true);
    setError("");
    try {
      setDraft(await unwrap(api.POST("/api/d/daily_life/blocks/suggest", { body: day ? { date: day } : {} })));
    } catch (err) {
      setError(errorText(err, "Could not suggest a plan"));
    } finally {
      setBusy(false);
    }
  }

  async function saveDraft() {
    if (!draft) return;
    setBusy(true);
    setError("");
    try {
      for (const b of draft.blocks) {
        await unwrap(
          api.POST(ITEMS, { body: { kind: "time_block", title: b.title, data: { date: draft.date, start: b.start, end: b.end, category: b.category, task_id: b.task_id } } }),
        );
      }
      setDraft(null);
    } catch (err) {
      setError(errorText(err, "Could not save every block"));
    } finally {
      setBusy(false);
      blocks.reload();
    }
  }

  return (
    <Card
      title="Time blocks"
      action={<Input aria-label="Day" type="date" className="w-40 py-1" value={day} onChange={(e) => setDay(e.target.value)} />}
    >
      <ErrorText>{blocks.error}</ErrorText>
      {blocks.loading && !blocks.data && <Spinner />}
      {blocks.data?.length === 0 && <Empty>No blocks for this day.</Empty>}
      <ul className="flex flex-col divide-y divide-border">
        {(blocks.data ?? []).map((b) => (
          <BlockRow key={`${b.id}-${b.actual_min}`} block={b} onChanged={blocks.reload} />
        ))}
      </ul>
      <form onSubmit={add} className="mt-3 grid grid-cols-2 gap-2 border-t border-border pt-3 sm:grid-cols-[1fr_6rem_6rem_8rem_auto]">
        <Input aria-label="Block title" className="col-span-2 sm:col-span-1" maxLength={300} placeholder="GS2 answers" value={title} onChange={(e) => setTitle(e.target.value)} />
        <Input aria-label="Start" type="time" value={start} onChange={(e) => setStart(e.target.value)} />
        <Input aria-label="End" type="time" value={end} onChange={(e) => setEnd(e.target.value)} />
        <select aria-label="Category" className={inputClass} value={category} onChange={(e) => setCategory(e.target.value as Category)}>
          {CATEGORIES.map((c) => (
            <option key={c}>{c}</option>
          ))}
        </select>
        <Button type="submit">Add</Button>
      </form>
      <ErrorText>{error}</ErrorText>
      <div className="mt-3 flex flex-wrap gap-2">
        <Button variant="ghost" onClick={() => void suggest()} disabled={busy}>
          Suggest blocks
        </Button>
        <Button variant="ghost" disabled title="Arrives with the calendar connection (M8), through Approvals">
          Push to Google Calendar
        </Button>
      </div>
      {draft && (
        <div className="mt-3 rounded-lg bg-background p-3 text-sm">
          <p className={cx("text-xs", draft.ai ? "text-success" : "text-warning")}>{draft.summary}</p>
          {draft.blocks.length === 0 ? (
            <p className="text-muted">Nothing to place.</p>
          ) : (
            <ul className="my-2">
              {draft.blocks.map((b) => (
                <li key={`${b.start}-${b.task_id}`} className="tabular-nums">
                  {b.start}–{b.end} · {b.category} · {b.title}
                </li>
              ))}
            </ul>
          )}
          <div className="flex gap-2">
            {draft.blocks.length > 0 && (
              <Button onClick={() => void saveDraft()} disabled={busy}>
                Save these blocks
              </Button>
            )}
            <Button variant="ghost" onClick={() => setDraft(null)}>
              Discard
            </Button>
          </div>
        </div>
      )}
    </Card>
  );
}

export function AuditCard() {
  const audit = useApi(() => unwrap(api.GET("/api/d/daily_life/time-audit")));
  const energy = useApi(() => unwrap(api.GET("/api/d/daily_life/energy/weekly")));
  const [sleep, setSleep] = useState("7");
  const [quality, setQuality] = useState("3");
  const [am, setAm] = useState("3");
  const [pm, setPm] = useState("3");
  const [moderate, setModerate] = useState("0");
  const [vigorous, setVigorous] = useState("0");
  const [error, setError] = useState("");
  const a = audit.data;
  const e = energy.data;
  const max = Math.max(0, ...(a?.categories ?? []).map((c) => Math.max(c.planned_min, c.actual_min)));

  async function log(event: FormEvent) {
    event.preventDefault();
    setError("");
    const day = indiaToday();
    try {
      await unwrap(
        api.POST(ITEMS, {
          body: {
            kind: "energy_log",
            title: `Energy ${day}`,
            data: {
              date: day,
              sleep_h: Number(sleep),
              sleep_quality: Number(quality),
              energy_am: Number(am),
              energy_pm: Number(pm),
              moderate_min: Number(moderate),
              vigorous_min: Number(vigorous),
            },
          },
        }),
      );
      energy.reload();
    } catch (err) {
      setError(errorText(err, "Could not save the log"));
    }
  }

  return (
    <Card title={a ? `Week · ${a.week_start} to ${a.week_end}` : "Time audit"}>
      <ErrorText>{audit.error || energy.error}</ErrorText>
      {a && (
        <>
          <div className="grid grid-cols-2 gap-2">
            <Stat label="Adherence" value={percentText(a.adherence)} hint={`${a.recorded_blocks} blocks with actuals`} />
            <Stat label="Deep ratio" value={percentText(a.deep_ratio)} hint="deep + study of planned" />
          </div>
          <ul className="mt-3 flex flex-col gap-1 text-xs">
            {a.categories
              .filter((c) => c.planned_min || c.actual_min)
              .map((c) => (
                <li key={c.category}>
                  <div className="flex justify-between">
                    <span>{c.category}</span>
                    <span className="tabular-nums text-muted">
                      {c.actual_min}/{c.planned_min} min
                    </span>
                  </div>
                  <div className="h-1.5 rounded-full bg-border" title="planned">
                    <div className="h-full rounded-full bg-muted/50" style={{ width: `${share(c.planned_min, max)}%` }} />
                  </div>
                  <div className="mt-0.5 h-1.5 rounded-full bg-border" title="actual">
                    <div className="h-full rounded-full bg-accent" style={{ width: `${share(c.actual_min, max)}%` }} />
                  </div>
                </li>
              ))}
          </ul>
        </>
      )}
      {e && (
        <div className="mt-4 border-t border-border pt-3">
          <h3 className="text-sm font-semibold">Sleep and activity</h3>
          <div className="mt-2 grid grid-cols-2 gap-2">
            <Stat label="Sleep debt" value={`${e.sleep_debt} h`} hint={`${e.logged_days} days logged · avg ${e.sleep_avg ?? "—"} h`} />
            <Stat label="Activity" value={`${e.activity_min} min`} hint={e.who_target_met ? "WHO 150 min met" : "below WHO 150 min"} />
          </div>
          <p className="mt-1 text-[11px] text-muted">{e.disclaimer} Stored only in your database.</p>
          <form onSubmit={log} className="mt-2 grid grid-cols-3 gap-2 text-xs">
            <Field label="Sleep h">
              <Input inputMode="decimal" value={sleep} onChange={(ev) => setSleep(ev.target.value)} />
            </Field>
            <Field label="Quality 1–5">
              <Input type="number" min={1} max={5} value={quality} onChange={(ev) => setQuality(ev.target.value)} />
            </Field>
            <Field label="Energy AM">
              <Input type="number" min={1} max={5} value={am} onChange={(ev) => setAm(ev.target.value)} />
            </Field>
            <Field label="Energy PM">
              <Input type="number" min={1} max={5} value={pm} onChange={(ev) => setPm(ev.target.value)} />
            </Field>
            <Field label="Moderate min">
              <Input type="number" min={0} value={moderate} onChange={(ev) => setModerate(ev.target.value)} />
            </Field>
            <Field label="Vigorous min">
              <Input type="number" min={0} value={vigorous} onChange={(ev) => setVigorous(ev.target.value)} />
            </Field>
            <Button type="submit" className="col-span-3">
              Log today
            </Button>
          </form>
          <ErrorText>{error}</ErrorText>
        </div>
      )}
    </Card>
  );
}
