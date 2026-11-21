"use client";

import { type FormEvent, useState } from "react";

import { Markdown } from "@/components/markdown";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { HORIZONS, likelihoodWord, parseProbability, QUADRANT_LABELS, RINGS, staleText } from "./intel";
import { originLabel, safeUrl } from "./radar";

type Item = Schemas["ItemOut"];
const ITEMS = "/api/d/global_intelligence/items";
const ITEM = "/api/d/global_intelligence/items/{item_id}";

function errorText(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function indiaToday(): string {
  return new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
}

function SignalRow({ signal, blips, onChanged }: { signal: Item; blips: Item[]; onChanged: () => void }) {
  const [target, setTarget] = useState("");
  const [newTitle, setNewTitle] = useState("");
  const [quadrant, setQuadrant] = useState("techniques");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const data = signal.data as { url?: string; source?: string; score?: number };
  const url = safeUrl(data.url ?? "");

  async function run(action: () => Promise<unknown>, done: string) {
    setBusy(true);
    setError("");
    try {
      await action();
      setMessage(done);
      onChanged();
    } catch (err) {
      setError(errorText(err, "Could not do that"));
    } finally {
      setBusy(false);
    }
  }

  function promote(event: FormEvent) {
    event.preventDefault();
    const body = target
      ? { blip_id: Number(target), so_what: note || null }
      : { new_blip: { title: newTitle.trim() || signal.title.slice(0, 300), quadrant: quadrant as "techniques" }, so_what: note || null };
    void run(
      () => unwrap(api.POST("/api/d/global_intelligence/signals/{item_id}/promote", { params: { path: { item_id: signal.id } }, body })),
      "Added to the radar.",
    );
  }

  const path = { params: { path: { item_id: signal.id } } };
  return (
    <li className="flex flex-col gap-2 py-3">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          {url ? (
            <a href={url} target="_blank" rel="noreferrer noopener" className="font-medium break-words hover:text-accent">
              {signal.title}
            </a>
          ) : (
            <span className="font-medium break-words">{signal.title}</span>
          )}
          <div className="text-xs text-muted">
            {originLabel(data.source ?? "")} · score {(data.score ?? 0).toFixed(2)}
          </div>
        </div>
        <button
          className="shrink-0 text-xs text-muted hover:text-danger"
          disabled={busy}
          onClick={() => void run(() => unwrap(api.PATCH(ITEM, { ...path, body: { status: "archived" } })), "Dismissed.")}
        >
          Dismiss
        </button>
      </div>
      <form onSubmit={promote} className="grid gap-2 sm:grid-cols-[1fr_1fr_auto]">
        <select aria-label="Promote to blip" className={inputClass} value={target} onChange={(e) => setTarget(e.target.value)}>
          <option value="">New blip…</option>
          {blips.map((b) => (
            <option key={b.id} value={b.id}>
              {b.title}
            </option>
          ))}
        </select>
        {target === "" ? (
          <div className="flex gap-2">
            <Input aria-label="New blip name" placeholder="Blip name" value={newTitle} onChange={(e) => setNewTitle(e.target.value)} />
            <select aria-label="Quadrant" className={inputClass} value={quadrant} onChange={(e) => setQuadrant(e.target.value)}>
              {Object.entries(QUADRANT_LABELS).map(([id, label]) => (
                <option key={id} value={id}>
                  {label}
                </option>
              ))}
            </select>
          </div>
        ) : (
          <span />
        )}
        <Button type="submit" variant="ghost" disabled={busy}>
          Promote
        </Button>
        <Input
          aria-label="So what for India / UPSC"
          className="sm:col-span-3"
          placeholder="So what for India / UPSC (optional)"
          maxLength={2000}
          value={note}
          onChange={(e) => setNote(e.target.value)}
        />
      </form>
      <div className="flex flex-wrap gap-2">
        <Button
          variant="ghost"
          disabled={busy}
          onClick={() =>
            void run(
              () => unwrap(api.POST("/api/d/global_intelligence/signals/{item_id}/remember", { ...path, body: { note } })),
              "Sent to Approvals: save insight to memory.",
            )
          }
        >
          Save insight
        </Button>
        <Button
          variant="ghost"
          disabled={busy}
          onClick={() => {
            const due = new Date(Date.now() + 7 * 86400000).toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
            void run(
              () =>
                unwrap(api.POST("/api/d/global_intelligence/signals/{item_id}/revise", { ...path, body: { subject: "Current affairs", due_date: due } })),
              "Sent to Approvals: UPSC revision in a week.",
            );
          }}
        >
          Add to UPSC revision
        </Button>
      </div>
      {message && <p className="text-xs text-success">{message}</p>}
      <ErrorText>{error}</ErrorText>
    </li>
  );
}

function SignalInbox({ topics, blips, onPromoted }: { topics: Item[]; blips: Item[]; onPromoted: () => void }) {
  const signals = useApi(() => unwrap(api.GET(ITEMS, { params: { query: { kind: "signal", status: "open" } } })));
  const [topicId, setTopicId] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState("");
  const [errors, setErrors] = useState<string[]>([]);

  async function pull() {
    if (!topicId) return;
    setBusy(true);
    setResult("");
    setErrors([]);
    try {
      const out = await unwrap(
        api.POST("/api/d/global_intelligence/topics/{item_id}/signals", { params: { path: { item_id: Number(topicId) } } }),
      );
      setResult(out.message);
      setErrors(out.errors);
      signals.reload();
    } catch (err) {
      setErrors([errorText(err, "Could not pull signals")]);
    } finally {
      setBusy(false);
    }
  }

  const list = [...(signals.data ?? [])].sort((a, b) => Number(b.data.score ?? 0) - Number(a.data.score ?? 0));
  return (
    <Card title="Signal inbox">
      <div className="flex flex-col gap-2 sm:flex-row">
        <select aria-label="Topic to pull" className={inputClass} value={topicId} onChange={(e) => setTopicId(e.target.value)}>
          <option value="">Choose a topic…</option>
          {topics.map((t) => (
            <option key={t.id} value={t.id}>
              {t.title}
            </option>
          ))}
        </select>
        <Button onClick={() => void pull()} disabled={busy || !topicId}>
          {busy ? "Pulling…" : "Pull signals"}
        </Button>
      </div>
      {result && <p className="mt-2 text-sm text-muted">{result}</p>}
      {errors.map((e) => (
        <p key={e} className="text-xs text-warning">
          {e}
        </p>
      ))}
      <ErrorText>{signals.error}</ErrorText>
      {signals.loading && !signals.data && <Spinner label="Loading signals" />}
      {signals.data && list.length === 0 && <Empty>No open signals. Pull a topic to fill the inbox.</Empty>}
      <ul className="flex flex-col divide-y divide-border">
        {list.slice(0, 30).map((s) => (
          <SignalRow
            key={s.id}
            signal={s}
            blips={blips}
            onChanged={() => {
              signals.reload();
              onPromoted();
            }}
          />
        ))}
      </ul>
    </Card>
  );
}

function BlipRow({ blip, onChanged }: { blip: Schemas["RadarBlip"]; onChanged: () => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function review(ring: string) {
    setBusy(true);
    setError("");
    try {
      const moved = ring === blip.ring ? "none" : "in";
      await unwrap(api.PATCH(ITEM, { params: { path: { item_id: blip.id } }, body: { data: { ring, last_reviewed: indiaToday(), moved } } }));
      onChanged();
    } catch (err) {
      setError(errorText(err, "Could not update"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="py-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="min-w-0 font-medium break-words">{blip.title}</span>
        <select
          aria-label={`Ring for ${blip.title}`}
          className={cx(inputClass, "w-28 py-1 text-xs")}
          value={blip.ring}
          disabled={busy}
          onChange={(e) => void review(e.target.value)}
        >
          {RINGS.map((r) => (
            <option key={r} value={r}>
              {r}
            </option>
          ))}
        </select>
      </div>
      <div className={cx("text-xs", blip.stale ? "text-warning" : "text-muted")}>
        {blip.horizon} · {staleText(blip.days_since_review)} · {blip.evidence.length} source(s)
        {blip.stale && (
          <button className="ml-2 underline" disabled={busy} onClick={() => void review(blip.ring)}>
            mark reviewed
          </button>
        )}
      </div>
      <ErrorText>{error}</ErrorText>
    </li>
  );
}

function RadarCard({ radar, onChanged }: { radar: ReturnType<typeof useApi<Schemas["RadarOut"]>>; onChanged: () => void }) {
  const r = radar.data;
  return (
    <Card title={r ? `Radar · ${r.total} blips${r.stale_count ? ` · ${r.stale_count} stale` : ""}` : "Radar"}>
      <ErrorText>{radar.error}</ErrorText>
      {radar.loading && !r && <Spinner label="Loading radar" />}
      {r && (
        <div className="grid gap-3 sm:grid-cols-2">
          {r.quadrants.map((q) => (
            <section key={q.quadrant} className="rounded-lg bg-background p-3">
              <h3 className="text-sm font-semibold">{QUADRANT_LABELS[q.quadrant] ?? q.quadrant}</h3>
              {q.blips.length === 0 ? (
                <p className="text-xs text-muted">Nothing here yet.</p>
              ) : (
                <ul className="divide-y divide-border">
                  {q.blips.map((b) => (
                    <BlipRow key={b.id} blip={b} onChanged={onChanged} />
                  ))}
                </ul>
              )}
            </section>
          ))}
        </div>
      )}
      <p className="mt-2 text-xs text-muted">Rings (adopt, trial, assess, hold) are your judgement, not facts. {HORIZONS.join(" / ")} = now / emerging / future.</p>
    </Card>
  );
}

function WeeklyBrief({ onBrief }: { onBrief: () => void }) {
  const [busy, setBusy] = useState(false);
  const [out, setOut] = useState<Schemas["WeeklyBriefOut"] | null>(null);
  const [error, setError] = useState("");

  async function write() {
    setBusy(true);
    setError("");
    try {
      setOut(await unwrap(api.POST("/api/d/global_intelligence/briefs/weekly")));
      onBrief();
    } catch (err) {
      setError(errorText(err, "Could not write the brief"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title="Weekly brief (BLUF)" action={<Button onClick={() => void write()} disabled={busy}>{busy ? "Writing…" : "Write this week's brief"}</Button>}>
      <p className="text-sm text-muted">Uses the last 7 days&apos; signals. Every claim cites [S#]; not financial or legal advice.</p>
      <ErrorText>{error}</ErrorText>
      {out && <p className={cx("mt-2 text-sm", out.ai_connected ? "text-success" : "text-warning")}>{out.message}</p>}
      {out?.brief && (
        <div className="mt-3 text-sm">
          <Markdown>{out.brief.body}</Markdown>
        </div>
      )}
    </Card>
  );
}

function Forecasts() {
  const items = useApi(() => unwrap(api.GET(ITEMS, { params: { query: { kind: "forecast" } } })));
  const cal = useApi(() => unwrap(api.GET("/api/d/global_intelligence/forecasts/calibration")));
  const [question, setQuestion] = useState("");
  const [prob, setProb] = useState("");
  const [by, setBy] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const reload = () => {
    items.reload();
    cal.reload();
  };

  async function add(event: FormEvent) {
    event.preventDefault();
    const p = parseProbability(prob);
    if (p === null) return setError("Probability must be 1–99%.");
    setBusy(true);
    setError("");
    try {
      await unwrap(api.POST(ITEMS, { body: { kind: "forecast", title: question.trim(), data: { probability: p, resolve_by: by } } }));
      setQuestion("");
      setProb("");
      reload();
    } catch (err) {
      setError(errorText(err, "Could not save"));
    } finally {
      setBusy(false);
    }
  }

  async function resolve(id: number, outcome: 0 | 1) {
    setError("");
    try {
      await unwrap(api.POST("/api/d/global_intelligence/forecasts/{item_id}/resolve", { params: { path: { item_id: id } }, body: { outcome } }));
      reload();
    } catch (err) {
      setError(errorText(err, "Could not resolve"));
    }
  }

  const c = cal.data;
  return (
    <Card title="Forecast ledger">
      {c && (
        <div className="mb-3 grid grid-cols-3 gap-2">
          <Stat label="Brier score" value={c.brier === null ? "—" : c.brier.toFixed(3)} hint="lower is better; 0.25 = always 50%" />
          <Stat label="Resolved" value={c.resolved} />
          <Stat label="Open" value={c.open} />
        </div>
      )}
      <ErrorText>{error || items.error || cal.error}</ErrorText>
      <ul className="flex flex-col divide-y divide-border text-sm">
        {(items.data ?? []).map((f) => {
          const d = f.data as { probability: number; resolve_by: string; outcome: 0 | 1 | null };
          return (
            <li key={f.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
              <div className="min-w-0">
                <div className="break-words">{f.title}</div>
                <div className="text-xs text-muted">
                  {Math.round(d.probability * 100)}% ({likelihoodWord(d.probability)}) · by {d.resolve_by}
                  {d.outcome !== null && d.outcome !== undefined && ` · ${d.outcome ? "happened" : "did not happen"}`}
                </div>
              </div>
              {(d.outcome === null || d.outcome === undefined) && (
                <div className="flex gap-1">
                  <Button variant="ghost" onClick={() => void resolve(f.id, 1)}>Happened</Button>
                  <Button variant="ghost" onClick={() => void resolve(f.id, 0)}>Didn&apos;t</Button>
                </div>
              )}
            </li>
          );
        })}
      </ul>
      {items.data?.length === 0 && <Empty>No forecasts yet.</Empty>}
      <form onSubmit={add} className="mt-3 grid gap-2 border-t border-border pt-3 sm:grid-cols-[1fr_6rem_10rem_auto]">
        <Field label="Question">
          <Input required maxLength={300} value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Will India pass an AI law by 2027?" />
        </Field>
        <Field label="Chance %">
          <Input required inputMode="numeric" value={prob} onChange={(e) => setProb(e.target.value)} placeholder="30" />
        </Field>
        <Field label="Resolve by">
          <Input required type="date" value={by} onChange={(e) => setBy(e.target.value)} />
        </Field>
        <Button type="submit" className="self-end" disabled={busy}>
          Add
        </Button>
      </form>
    </Card>
  );
}

export function IntelPanels({ topics, onBrief }: { topics: Item[]; onBrief: () => void }) {
  const radar = useApi(() => unwrap(api.GET("/api/d/global_intelligence/radar")));
  const blips = (radar.data?.quadrants ?? []).flatMap((q) => q.blips.map((b) => ({ id: b.id, title: b.title }) as Item));
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <SignalInbox topics={topics} blips={blips} onPromoted={radar.reload} />
      <RadarCard radar={radar} onChanged={radar.reload} />
      <WeeklyBrief onBrief={onBrief} />
      <Forecasts />
    </div>
  );
}
