"use client";

import { type FormEvent, useState } from "react";

import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner } from "@/components/ui";
import { api, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { EventExtras } from "./after-event";
import { EVENT_LABELS, EVENT_TYPES, type EventType, indiaInputToIso, indiaLabel, isPast, isWeekend } from "./logic";
import { badge, type EventData, type EventItem, message, ngo, type VolunteerItem } from "./types";

function NewEvent({ onCreated }: { onCreated: (id: number) => void }) {
  const [title, setTitle] = useState("");
  const [type, setType] = useState<EventType>("beach_cleanup");
  const [location, setLocation] = useState("");
  const [startsAt, setStartsAt] = useState("");
  const [hours, setHours] = useState("2");
  const [needed, setNeeded] = useState("10");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const created = await ngo.create<EventData>({
        kind: "event",
        title,
        data: {
          type,
          location,
          starts_at: indiaInputToIso(startsAt),
          hours,
          needed: Number(needed),
          volunteer_ids: [],
        },
      });
      setTitle("");
      setLocation("");
      setStartsAt("");
      onCreated(created.id);
    } catch (err) {
      setError(message(err, "Could not create the event"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="flex flex-col gap-3">
      <Field label="Event name">
        <Input required maxLength={300} value={title} onChange={(e) => setTitle(e.target.value)} placeholder="RK Beach clean-up" />
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Type">
          <select className={inputClass} value={type} onChange={(e) => setType(e.target.value as EventType)}>
            {EVENT_TYPES.map((t) => (
              <option key={t} value={t}>
                {EVENT_LABELS[t]}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Location">
          <Input required maxLength={200} value={location} onChange={(e) => setLocation(e.target.value)} placeholder="RK Beach" />
        </Field>
      </div>
      <Field label="Starts (India time)">
        <Input required type="datetime-local" value={startsAt} onChange={(e) => setStartsAt(e.target.value)} />
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Hours">
          <Input required type="number" min={0.25} max={72} step={0.25} value={hours} onChange={(e) => setHours(e.target.value)} />
        </Field>
        <Field label="Volunteers needed">
          <Input required type="number" min={1} max={10000} step={1} value={needed} onChange={(e) => setNeeded(e.target.value)} />
        </Field>
      </div>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" disabled={busy}>
        {busy ? "Creating…" : "Create event"}
      </Button>
    </form>
  );
}

function RosterView({
  event,
  volunteers,
  onChanged,
}: {
  event: EventItem;
  volunteers: VolunteerItem[];
  onChanged: () => void;
}) {
  const roster = useApi(
    () => unwrap(api.GET("/api/d/ngo/events/{event_id}/roster", { params: { path: { event_id: event.id } } })),
    `${event.id}|${event.updated_at}`,
  );
  const [picked, setPicked] = useState<number[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const weekend = isWeekend(event.data.starts_at);
  const past = isPast(event.data.starts_at);
  const assignedIds = new Set(event.data.volunteer_ids);
  const available = volunteers.filter((v) => !assignedIds.has(v.id));

  async function change(path: "assign" | "unassign", ids: number[]) {
    setBusy(true);
    setError("");
    try {
      const request = { params: { path: { event_id: event.id } }, body: { volunteer_ids: ids } };
      await unwrap(
        path === "assign"
          ? api.POST("/api/d/ngo/events/{event_id}/assign", request)
          : api.POST("/api/d/ngo/events/{event_id}/unassign", request),
      );
      setPicked([]);
      onChanged();
    } catch (err) {
      setError(message(err, "Could not update the roster"));
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (!window.confirm(`Delete event "${event.title}"?`)) return;
    try {
      await ngo.remove(event.id);
      onChanged();
    } catch (err) {
      setError(message(err, "Could not delete the event"));
    }
  }

  const r = roster.data;
  return (
    <Card
      title={event.title}
      action={
        <Button variant="danger" className="px-2 py-1" onClick={() => void remove()}>
          Delete
        </Button>
      }
    >
      <p className="text-sm text-muted">
        {EVENT_LABELS[event.data.type]} · {event.data.location} · {indiaLabel(event.data.starts_at)} ·{" "}
        {event.data.hours} h{past && " · held"}
      </p>
      <ErrorText>{roster.error || error}</ErrorText>
      {roster.loading && !r && <Spinner label="Loading roster" />}
      {r && (
        <>
          <div className="mt-3 grid grid-cols-3 gap-2 text-center">
            <div className="rounded-lg bg-background p-2">
              <div className="text-xs text-muted">Needed</div>
              <div className="text-xl font-semibold tabular-nums">{r.needed}</div>
            </div>
            <div className="rounded-lg bg-background p-2">
              <div className="text-xs text-muted">Assigned</div>
              <div className="text-xl font-semibold tabular-nums">{r.assigned}</div>
            </div>
            <div className="rounded-lg bg-background p-2">
              <div className="text-xs text-muted">{r.surplus > 0 ? "Extra" : "Short by"}</div>
              <div
                className={cx(
                  "text-xl font-semibold tabular-nums",
                  r.shortfall > 0 ? "text-danger" : "text-success",
                )}
              >
                {r.surplus > 0 ? `+${r.surplus}` : r.shortfall}
              </div>
            </div>
          </div>
          <h3 className="mt-4 mb-1 text-sm font-semibold">On the roster</h3>
          {r.volunteers.length === 0 && <p className="py-2 text-sm text-muted">Nobody assigned yet.</p>}
          <ul className="flex flex-col divide-y divide-border">
            {r.volunteers.map((v) => (
              <li key={v.id} className="flex items-center gap-2 py-2 text-sm">
                <span className="min-w-0 flex-1 truncate">{v.title}</span>
                <Button
                  variant="danger"
                  className="px-2 py-1 text-xs"
                  disabled={busy}
                  onClick={() => void change("unassign", [v.id])}
                  aria-label={`Unassign ${v.title}`}
                >
                  Unassign
                </Button>
              </li>
            ))}
          </ul>
        </>
      )}
      <h3 className="mt-4 mb-1 text-sm font-semibold">Assign volunteers</h3>
      {weekend && <p className="mb-1 text-xs text-muted">Weekend event: volunteers available on weekends are marked ✓.</p>}
      {available.length === 0 ? (
        <p className="py-2 text-sm text-muted">
          {volunteers.length ? "Everyone in the directory is already assigned." : "Add volunteers in the Volunteers tab first."}
        </p>
      ) : (
        <ul className="flex max-h-64 flex-col overflow-y-auto">
          {available.map((v) => (
            <li key={v.id}>
              <label className="flex items-center gap-2 rounded-lg px-1 py-1.5 text-sm hover:bg-background">
                <input
                  type="checkbox"
                  className="h-4 w-4"
                  checked={picked.includes(v.id)}
                  onChange={(e) =>
                    setPicked((p) => (e.target.checked ? [...p, v.id] : p.filter((id) => id !== v.id)))
                  }
                />
                <span className="min-w-0 flex-1 truncate">
                  {v.data.name}
                  {v.data.skills.length > 0 && <span className="text-xs text-muted"> · {v.data.skills.join(", ")}</span>}
                </span>
                {weekend && v.data.available_weekends && <span className="text-xs text-success">✓ weekends</span>}
              </label>
            </li>
          ))}
        </ul>
      )}
      <Button className="mt-2" disabled={busy || picked.length === 0} onClick={() => void change("assign", picked)}>
        {busy ? "Saving…" : `Assign ${picked.length || ""} selected`}
      </Button>
    </Card>
  );
}

export function EventsPanel({
  events,
  volunteers,
  onChanged,
}: {
  events: EventItem[];
  volunteers: VolunteerItem[];
  onChanged: () => void;
}) {
  const [selected, setSelected] = useState<number | null>(null);
  const now = new Date();
  const byTime = (a: EventItem, b: EventItem) => a.data.starts_at.localeCompare(b.data.starts_at);
  const upcoming = events.filter((e) => !isPast(e.data.starts_at, now)).sort(byTime);
  const past = events.filter((e) => isPast(e.data.starts_at, now)).sort((a, b) => byTime(b, a));
  const current = events.find((e) => e.id === selected) ?? upcoming[0] ?? past[0];

  const group = (title: string, list: EventItem[]) => (
    <div>
      <h3 className="mb-1 px-1 text-xs font-semibold text-muted uppercase">{title}</h3>
      {list.length === 0 && <p className="px-1 py-2 text-sm text-muted">None</p>}
      <ul className="flex flex-col gap-1">
        {list.map((e) => {
          const short = Math.max(0, e.data.needed - e.data.volunteer_ids.length);
          return (
            <li key={e.id}>
              <button
                type="button"
                onClick={() => setSelected(e.id)}
                aria-current={current?.id === e.id}
                className={cx(
                  "w-full rounded-lg px-3 py-2 text-left text-sm hover:bg-background",
                  current?.id === e.id && "bg-accent-soft",
                )}
              >
                <div className="flex items-center gap-2">
                  <span className="min-w-0 flex-1 truncate font-medium">{e.title}</span>
                  <span className={cx(badge, short > 0 ? "bg-accent-soft text-danger" : "bg-accent-soft text-success")}>
                    {e.data.volunteer_ids.length}/{e.data.needed}
                  </span>
                </div>
                <div className="truncate text-xs text-muted">
                  {EVENT_LABELS[e.data.type]} · {indiaLabel(e.data.starts_at)}
                </div>
              </button>
            </li>
          );
        })}
      </ul>
    </div>
  );

  return (
    <div className="grid gap-4 lg:grid-cols-[20rem_1fr]">
      <div className="flex flex-col gap-4">
        <Card title={`Events (${events.length})`}>
          {events.length === 0 ? (
            <Empty>No events yet.</Empty>
          ) : (
            <div className="flex flex-col gap-3">
              {group("Upcoming", upcoming)}
              {group("Held", past)}
            </div>
          )}
        </Card>
        <Card title="New event">
          <NewEvent
            onCreated={(id) => {
              setSelected(id);
              onChanged();
            }}
          />
        </Card>
      </div>
      {current ? (
        <div className="flex min-w-0 flex-col gap-4">
          <RosterView key={current.id} event={current} volunteers={volunteers} onChanged={onChanged} />
          <EventExtras key={`x${current.id}`} event={current} volunteers={volunteers} onChanged={onChanged} />
        </div>
      ) : (
        <Card>
          <Empty>Create an event to manage its roster.</Empty>
        </Card>
      )}
    </div>
  );
}
