"use client";

import { type FormEvent, useState } from "react";

import { Button, Card, cx, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { api, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { channelLabel, CHANNELS } from "./brand";
import { addDays, dayLabel, gapText, istDate, istToIso, POST_FORMATS, STAGES, weekDays, weekStart } from "./plan";
import { type BrandKitItem, type Channel, chip, creative, message, type ObservanceData, type PostData, type PostFormat, type Stage } from "./types";
import { Select } from "./writing";

type Calendar = Schemas["CalendarOut"];
type Item = Schemas["ItemOut"];

const STAGE_STYLE: Record<Stage, string> = {
  idea: "bg-background text-muted",
  brief: "bg-warning/15 text-warning",
  draft: "bg-warning/15 text-warning",
  design: "bg-accent-soft text-accent",
  review: "bg-accent-soft text-accent",
  scheduled: "bg-success/15 text-success",
  published: "bg-success/25 text-success",
};

function today(): string {
  return istDate(new Date().toISOString());
}

function PostChip({ post, briefDue, onChange }: { post: Item; briefDue?: string; onChange: () => void }) {
  const data = post.data as PostData;
  async function setStage(stage: Stage) {
    await creative.update<Partial<PostData>>(post.id, { data: { stage } }).catch(() => undefined);
    onChange();
  }
  async function remove() {
    if (!window.confirm(`Delete "${post.title}"?`)) return;
    await creative.remove(post.id).catch(() => undefined);
    onChange();
  }
  return (
    <div className="rounded-lg border border-border bg-surface p-2 text-xs">
      <div className="font-medium break-words">{post.title}</div>
      <div className="mt-1 flex flex-wrap items-center gap-1">
        <span className={cx(chip, "bg-background")}>{channelLabel(data.channel)}</span>
        {data.pillar && <span className="text-muted">{data.pillar}</span>}
      </div>
      <div className="mt-1 flex items-center gap-1">
        <select
          aria-label={`Stage of ${post.title}`}
          className={cx(chip, "border-0", STAGE_STYLE[data.stage])}
          value={data.stage}
          onChange={(e) => void setStage(e.target.value as Stage)}
        >
          {STAGES.map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
        <button type="button" className="ml-auto text-danger" aria-label={`Delete ${post.title}`} onClick={() => void remove()}>
          ✕
        </button>
      </div>
      {briefDue && data.stage === "idea" && <div className="mt-1 text-[11px] text-muted">brief by {dayLabel(briefDue)}</div>}
    </div>
  );
}

function AddPost({ kit, onSaved }: { kit: BrandKitItem; onSaved: () => void }) {
  const [title, setTitle] = useState("");
  const [channel, setChannel] = useState<Channel>("instagram");
  const [format, setFormat] = useState<PostFormat>("caption");
  const [pillar, setPillar] = useState("");
  const [day, setDay] = useState(today());
  const [time, setTime] = useState("10:00");
  const [error, setError] = useState("");

  async function save(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await creative.create<Partial<PostData>>({
        kind: "post",
        title,
        data: { brand_id: kit.id, channel, format, pillar, stage: "idea" },
        due_at: day ? istToIso(day, time) : null,
      });
      setTitle("");
      onSaved();
    } catch (err) {
      setError(message(err, "Could not add the post"));
    }
  }

  return (
    <Card title="Plan a post">
      <form onSubmit={save} className="flex flex-col gap-3">
        <Field label="Title">
          <Input required maxLength={300} value={title} onChange={(e) => setTitle(e.target.value)} />
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Select label="Channel" value={channel} options={CHANNELS} onChange={setChannel} />
          <Select label="Format" value={format} options={POST_FORMATS} onChange={setFormat} />
          <Field label="Pillar">
            <select className={inputClass} value={pillar} onChange={(e) => setPillar(e.target.value)}>
              <option value="">(none)</option>
              {kit.data.pillars.map((p) => (
                <option key={p.name}>{p.name}</option>
              ))}
            </select>
          </Field>
          <Field label="Publish date (IST)">
            <Input type="date" value={day} onChange={(e) => setDay(e.target.value)} />
          </Field>
          <Field label="Time">
            <Input type="time" value={time} onChange={(e) => setTime(e.target.value)} />
          </Field>
        </div>
        <ErrorText>{error}</ErrorText>
        <Button type="submit" disabled={!title.trim()}>
          Add idea
        </Button>
      </form>
    </Card>
  );
}

function Ideas({ kit, onSaved }: { kit: BrandKitItem; onSaved: () => void }) {
  const [month, setMonth] = useState(today().slice(0, 7));
  const [result, setResult] = useState<Schemas["IdeasOut"] | null>(null);
  const [ticked, setTicked] = useState<number[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function suggest() {
    setBusy(true);
    setError("");
    try {
      const out = await unwrap(api.POST("/api/d/creative/calendar/ideas", { body: { brand_id: kit.id, month } }));
      setResult(out);
      setTicked(out.ideas.map((_, i) => i));
    } catch (err) {
      setError(message(err, "Could not suggest ideas"));
    } finally {
      setBusy(false);
    }
  }

  async function add() {
    if (!result) return;
    setError("");
    try {
      for (const i of ticked) {
        const idea = result.ideas[i];
        await creative.create<Partial<PostData>>({
          kind: "post",
          title: idea.title,
          data: { brand_id: kit.id, channel: idea.channel ?? "instagram", pillar: idea.pillar ?? "", stage: "idea" },
          due_at: istToIso(idea.date),
        });
      }
      setResult(null);
      onSaved();
    } catch (err) {
      setError(message(err, "Could not add the ideas"));
    }
  }

  return (
    <Card title="Ideas for a month">
      <div className="flex flex-wrap items-end gap-2">
        <Field label="Month">
          <Input type="month" value={month} onChange={(e) => setMonth(e.target.value)} />
        </Field>
        <Button type="button" variant="ghost" disabled={busy || !month} onClick={() => void suggest()}>
          {busy ? "Thinking…" : "Suggest"}
        </Button>
      </div>
      <ErrorText>{error}</ErrorText>
      {result && (
        <div className="mt-3 flex flex-col gap-2">
          {!result.connected && <p className="text-xs text-warning">{result.note} One template idea per observance.</p>}
          {result.ideas.length === 0 && <p className="text-sm text-muted">No observances that month. Add your own ideas.</p>}
          <ul className="flex flex-col gap-1 text-sm">
            {result.ideas.map((idea, i) => (
              <li key={i}>
                <label className="flex items-start gap-2">
                  <input
                    type="checkbox"
                    className="mt-1"
                    checked={ticked.includes(i)}
                    onChange={(e) => setTicked(e.target.checked ? [...ticked, i] : ticked.filter((t) => t !== i))}
                  />
                  <span className="min-w-0 break-words">
                    {dayLabel(idea.date)} · {idea.title}
                    <span className="block text-xs text-muted">
                      {channelLabel(idea.channel ?? "instagram")} {idea.pillar && `· ${idea.pillar}`}
                    </span>
                  </span>
                </label>
              </li>
            ))}
          </ul>
          {result.ideas.length > 0 && (
            <Button type="button" disabled={ticked.length === 0} onClick={() => void add()}>
              Add {ticked.length} ticked as ideas
            </Button>
          )}
        </div>
      )}
    </Card>
  );
}

function AddObservance({ onSaved }: { onSaved: () => void }) {
  const [name, setName] = useState("");
  const [day, setDay] = useState("");
  const [error, setError] = useState("");
  async function save(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await creative.create<ObservanceData>({ kind: "observance", title: name, data: { date: day, brands: [] } });
      setName("");
      setDay("");
      onSaved();
    } catch (err) {
      setError(message(err, "Could not add"));
    }
  }
  return (
    <Card title="Add a festival or day">
      <p className="mb-2 text-xs text-muted">Festival dates move each year — take them from the DoPT holiday list.</p>
      <form onSubmit={save} className="grid grid-cols-[1fr_auto] gap-2 sm:grid-cols-[1fr_10rem_auto]">
        <Input required aria-label="Name" placeholder="Sankranti" maxLength={300} value={name} onChange={(e) => setName(e.target.value)} />
        <Input required aria-label="Date" type="date" value={day} onChange={(e) => setDay(e.target.value)} />
        <Button type="submit" variant="ghost">
          Add
        </Button>
      </form>
      <ErrorText>{error}</ErrorText>
    </Card>
  );
}

function Summary({ cal, kit }: { cal: Calendar; kit: BrandKitItem }) {
  const thisWeek = weekStart(today());
  return (
    <div className="flex flex-col gap-3">
      {cal.at_risk.length > 0 && (
        <Card title={<span className="text-danger">At risk: due within 48 h, not designed yet</span>}>
          <ul className="flex flex-col gap-1 text-sm">
            {cal.at_risk.map((r) => (
              <li key={r.id} className="flex flex-wrap gap-2">
                <span className="font-medium break-words">{r.title}</span>
                <span className="text-xs text-muted">
                  {r.stage} · {new Date(r.due_at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata", dateStyle: "medium", timeStyle: "short" })}
                </span>
              </li>
            ))}
          </ul>
        </Card>
      )}
      {cal.cadence_gaps.length > 0 && (
        <div className="rounded-lg bg-warning/10 p-3 text-sm text-warning">
          <ul className="flex flex-col gap-0.5">
            {cal.cadence_gaps.map((g) => (
              <li key={`${g.week_start}-${g.channel}`}>
                {g.week_start === thisWeek ? "This week" : `Week of ${dayLabel(g.week_start)}`} — {gapText(channelLabel(g.channel), g.gap)}
              </li>
            ))}
          </ul>
        </div>
      )}
      <div className="grid grid-cols-2 gap-3">
        <Stat
          label="Weeks on cadence"
          value={cal.consistency.share === null || cal.consistency.share === undefined ? "—" : `${Math.round(cal.consistency.share * 100)}%`}
          hint={`${cal.consistency.weeks_met}/${cal.consistency.weeks} weeks · goal 80%`}
        />
        <Stat label="Unscheduled ideas" value={cal.unscheduled.length} />
      </div>
      {cal.pillar_mix.length > 0 && (
        <Card title="Pillar mix, last 30 days">
          <ul className="flex flex-col gap-2 text-sm">
            {cal.pillar_mix.map((p) => (
              <li key={p.pillar}>
                <div className="flex justify-between gap-2">
                  <span className={cx("break-words", p.flagged && "text-danger")}>{p.pillar}</span>
                  <span className="shrink-0 tabular-nums text-muted">
                    {p.share}%{p.target !== null && p.target !== undefined ? ` / ${p.target}%` : ""}
                  </span>
                </div>
                <div className="relative mt-1 h-2 rounded bg-background">
                  <div className={cx("h-2 rounded", p.flagged ? "bg-danger" : "bg-accent")} style={{ width: `${Math.min(p.share, 100)}%` }} />
                  {p.target !== null && p.target !== undefined && (
                    <div className="absolute top-[-2px] h-3 w-0.5 bg-foreground" style={{ left: `${p.target}%` }} />
                  )}
                </div>
              </li>
            ))}
          </ul>
          {kit.data.pillars.length === 0 && <p className="mt-2 text-xs text-muted">Set pillar targets in the brand kit.</p>}
        </Card>
      )}
    </div>
  );
}

export function CalendarPanel({ kit }: { kit: BrandKitItem }) {
  const [start, setStart] = useState(weekStart(today()));
  const end = addDays(start, 27);
  const cal = useApi(
    () => unwrap(api.GET("/api/d/creative/calendar", { params: { query: { brand_id: kit.id, from: start, to: end } } })),
    `${kit.id}-${start}`,
  );
  const c = cal.data;
  const due = new Map((c?.brief_due ?? []).map((b) => [b.post_id, b.brief_due]));

  return (
    <div className="grid gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
      <div className="flex min-w-0 flex-col gap-4">
        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" variant="ghost" onClick={() => setStart(addDays(start, -28))}>
            ← Earlier
          </Button>
          <span className="text-sm font-medium">
            {dayLabel(start)} – {dayLabel(end)}
          </span>
          <Button type="button" variant="ghost" onClick={() => setStart(addDays(start, 28))}>
            Later →
          </Button>
          <Button type="button" variant="ghost" onClick={() => setStart(weekStart(today()))}>
            Today
          </Button>
        </div>
        <ErrorText>{cal.error}</ErrorText>
        {cal.loading && !c && <Spinner label="Loading calendar" />}
        {c && <Summary cal={c} kit={kit} />}
        {c?.weeks.map((w) => (
          <Card key={w.week_start} title={`Week of ${dayLabel(w.week_start)}`}>
            <div className="grid gap-2 md:grid-cols-7">
              {weekDays(w.week_start).map((day) => {
                const posts = w.posts.filter((p) => p.due_at && istDate(p.due_at) === day);
                const obs = c.observances.filter((o) => o.date === day);
                const empty = posts.length === 0 && obs.length === 0;
                return (
                  <div key={day} className={cx("min-w-0 md:min-h-24", empty && "hidden md:block")}>
                    <div className={cx("text-[11px] font-semibold", day === today() ? "text-accent" : "text-muted")}>{dayLabel(day)}</div>
                    <div className="mt-1 flex flex-col gap-1">
                      {obs.map((o) => (
                        <span key={o.name} className={cx(chip, "bg-accent-soft text-accent break-words")} title={o.source === "owner" ? "Your entry" : "Fixed observance"}>
                          {o.name}: post?
                        </span>
                      ))}
                      {posts.map((p) => (
                        <PostChip key={p.id} post={p} briefDue={due.get(p.id)} onChange={cal.reload} />
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
            {w.posts.length === 0 && c.observances.every((o) => weekStart(o.date) !== w.week_start) && (
              <p className="text-xs text-muted md:hidden">Nothing planned.</p>
            )}
          </Card>
        ))}
        {c && c.unscheduled.length > 0 && (
          <Card title="Unscheduled">
            <div className="grid gap-2 sm:grid-cols-2">
              {c.unscheduled.map((p) => (
                <PostChip key={p.id} post={p} onChange={cal.reload} />
              ))}
            </div>
          </Card>
        )}
      </div>
      <div className="flex min-w-0 flex-col gap-4">
        <AddPost kit={kit} onSaved={cal.reload} />
        <Ideas kit={kit} onSaved={cal.reload} />
        <AddObservance onSaved={cal.reload} />
      </div>
    </div>
  );
}
