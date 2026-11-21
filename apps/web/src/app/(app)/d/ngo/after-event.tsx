"use client";

import { useState } from "react";

import { Markdown } from "@/components/markdown";
import { Button, Card, cx, ErrorText, Field, Input, Spinner, Stat } from "@/components/ui";
import { api, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { isPast, minorCheck, num, OUTPUT_FIELDS, parseOutputs, pct, reminderText, STATE_CLASS } from "./logic";
import { type EventItem, message, ngo, sourceNote, type VolunteerItem } from "./types";

function Conditions({ event }: { event: EventItem }) {
  const c = useApi(
    () => unwrap(api.GET("/api/d/ngo/events/{event_id}/conditions", { params: { path: { event_id: event.id } } })),
    String(event.id),
  );
  const d = c.data;
  return (
    <Card title="Weather go/no-go">
      <ErrorText>{c.error}</ErrorText>
      {c.loading && !d && <Spinner label="Checking the forecast" />}
      {d && d.status !== "ok" && <p className="text-sm text-muted">{d.message}</p>}
      {d && d.status === "ok" && (
        <>
          <p className={cx("text-lg font-semibold uppercase", d.verdict && STATE_CLASS[d.verdict])}>{d.verdict}</p>
          <p className="text-xs text-muted">
            Rain {pct(d.precipitation_probability_max)} · max {num(d.temperature_max, "°C")} · UV {num(d.uv_index_max)}
            {d.wave_height_max !== null && ` · waves ${num(d.wave_height_max, " m")}`}
          </p>
          {d.reasons.length > 0 && (
            <ul className="mt-1 list-disc pl-5 text-sm">
              {d.reasons.map((r) => (
                <li key={r}>{r}</li>
              ))}
            </ul>
          )}
          <p className="mt-1 text-xs text-muted">
            {d.message}
            {d.approximate_location && " · place not found, using Vizag city centre"}
          </p>
        </>
      )}
      {d && <p className="mt-1 text-[11px] text-muted">{d.attribution}</p>}
    </Card>
  );
}

function CheckIn({ event, results, onSaved }: { event: EventItem; results: Schemas["NgoEventResults"]; onSaved: () => void }) {
  const [marks, setMarks] = useState<Record<number, { checked: boolean; hours: string }>>(() =>
    Object.fromEntries(results.attendance.map((a) => [a.volunteer_id, { checked: a.checked_in, hours: a.hours ?? "" }])),
  );
  const [error, setError] = useState("");

  async function save() {
    setError("");
    try {
      await unwrap(
        api.POST("/api/d/ngo/events/{event_id}/attendance", {
          params: { path: { event_id: event.id } },
          body: {
            entries: Object.entries(marks).map(([id, m]) => ({
              volunteer_id: Number(id),
              checked_in: m.checked,
              hours: m.hours.trim() || null,
            })),
          },
        }),
      );
      onSaved();
    } catch (err) {
      setError(message(err, "Could not save attendance"));
    }
  }

  if (results.attendance.length === 0) return <p className="text-sm text-muted">Assign volunteers to record attendance.</p>;
  return (
    <div>
      <ul className="flex flex-col divide-y divide-border">
        {results.attendance.map((a) => (
          <li key={a.volunteer_id} className="flex items-center gap-2 py-1.5 text-sm">
            <label className="flex min-w-0 flex-1 items-center gap-2">
              <input
                type="checkbox"
                className="h-4 w-4"
                checked={marks[a.volunteer_id]?.checked ?? false}
                onChange={(e) => setMarks((m) => ({ ...m, [a.volunteer_id]: { ...m[a.volunteer_id], checked: e.target.checked } }))}
              />
              <span className="truncate">{a.name}</span>
            </label>
            <Input
              className="w-20"
              type="number"
              min={0.25}
              max={72}
              step={0.25}
              placeholder={event.data.hours}
              aria-label={`Hours for ${a.name}`}
              value={marks[a.volunteer_id]?.hours ?? ""}
              onChange={(e) => setMarks((m) => ({ ...m, [a.volunteer_id]: { ...m[a.volunteer_id], hours: e.target.value } }))}
            />
          </li>
        ))}
      </ul>
      <Button className="mt-2" onClick={() => void save()}>
        Save attendance
      </Button>
      <ErrorText>{error}</ErrorText>
    </div>
  );
}

function OutputsForm({ event, onSaved }: { event: EventItem; onSaved: () => void }) {
  const fields = OUTPUT_FIELDS[event.data.type];
  const [values, setValues] = useState<Record<string, string>>(() =>
    Object.fromEntries(fields.map((f) => [f.key, String(event.data.outputs?.[f.key] ?? "")])),
  );
  const [error, setError] = useState("");

  async function save() {
    setError("");
    try {
      await ngo.update(event.id, { data: { outputs: parseOutputs(event.data.type, values) } });
      onSaved();
    } catch (err) {
      setError(message(err, "Could not save the outputs"));
    }
  }

  return (
    <div>
      <div className="grid grid-cols-2 gap-2">
        {fields.map((f) => (
          <Field key={f.key} label={f.label}>
            <Input
              type="number"
              min={0}
              step={f.decimal ? 0.01 : 1}
              value={values[f.key] ?? ""}
              onChange={(e) => setValues((v) => ({ ...v, [f.key]: e.target.value }))}
            />
          </Field>
        ))}
      </div>
      <Button className="mt-2" onClick={() => void save()}>
        Save outputs
      </Button>
      <ErrorText>{error}</ErrorText>
    </div>
  );
}

export function EventExtras({
  event,
  volunteers,
  onChanged,
}: {
  event: EventItem;
  volunteers: VolunteerItem[];
  onChanged: () => void;
}) {
  const results = useApi(
    () => unwrap(api.GET("/api/d/ngo/events/{event_id}/results", { params: { path: { event_id: event.id } } })),
    `${event.id}|${event.updated_at}`,
  );
  const [summary, setSummary] = useState<Schemas["NgoText"] | null>(null);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState<number | null>(null);
  const past = isPast(event.data.starts_at);
  const r = results.data;
  const rostered = volunteers.filter((v) => event.data.volunteer_ids.includes(v.id));
  const warnings = rostered
    .map((v) => [v, minorCheck(v.data, event.data.type, event.data.starts_at)] as const)
    .filter(([, check]) => check === "minor_blocked" || check === "minor_needs_consent");

  async function summarise() {
    setError("");
    try {
      setSummary(await unwrap(api.POST("/api/d/ngo/events/{event_id}/summary", { params: { path: { event_id: event.id } } })));
    } catch (err) {
      setError(message(err, "Could not write the summary"));
    }
  }

  async function copy(v: VolunteerItem) {
    try {
      await navigator.clipboard.writeText(reminderText(v.data.name, event.title, event.data.location, event.data.starts_at));
      setCopied(v.id);
    } catch {
      setError("Copy is not available in this browser");
    }
  }

  return (
    <>
      {!past && <Conditions event={event} />}
      {warnings.length > 0 && (
        <Card>
          {warnings.map(([v, check]) => (
            <p key={v.id} className="text-sm text-danger">
              {v.data.name}: under 18 {check === "minor_blocked" ? "— not allowed at a blood camp" : "— guardian consent missing"}
            </p>
          ))}
        </Card>
      )}
      {!past && rostered.length > 0 && (
        <Card title="Reminders">
          <p className="mb-1 text-xs text-muted">Copy a message to send yourself (sending from the app waits for Approvals).</p>
          <ul className="flex flex-col divide-y divide-border text-sm">
            {rostered.map((v) => (
              <li key={v.id} className="flex items-center gap-2 py-1.5">
                <span className="min-w-0 flex-1 truncate">{v.data.name}</span>
                <Button variant="ghost" className="px-2 py-1 text-xs" onClick={() => void copy(v)}>
                  {copied === v.id ? "Copied" : "Copy message"}
                </Button>
              </li>
            ))}
          </ul>
        </Card>
      )}
      {past && (
        <Card title="After the event">
          <ErrorText>{results.error || error}</ErrorText>
          {results.loading && !r && <Spinner label="Loading results" />}
          {r && (
            <div className="flex flex-col gap-4">
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                <Stat label="Checked in" value={`${r.checked_in}/${r.assigned}`} />
                <Stat label="Show rate" value={pct(r.show_rate_pct)} />
                <Stat label="Volunteer-hours" value={num(r.attended_hours)} hint="attended" />
                {event.data.type === "beach_cleanup" && <Stat label="Kg / vol-hour" value={num(r.kg_per_volunteer_hour)} />}
                {event.data.type === "blood_camp" && <Stat label="Deferral rate" value={pct(r.deferral_rate_pct)} />}
                {event.data.type === "blood_camp" && <Stat label="Collection rate" value={pct(r.collection_rate_pct)} />}
                {event.data.type === "awareness" && <Stat label="Knowledge gain" value={num(r.normalised_gain)} hint="normalised" />}
                {r.plastic_share_pct !== null && <Stat label="Plastic share" value={pct(r.plastic_share_pct)} />}
              </div>
              <div>
                <h3 className="mb-1 text-sm font-semibold">Check-in</h3>
                <CheckIn
                  key={event.updated_at}
                  event={event}
                  results={r}
                  onSaved={() => {
                    results.reload();
                    onChanged();
                  }}
                />
              </div>
              <div>
                <h3 className="mb-1 text-sm font-semibold">Outputs</h3>
                <OutputsForm key={event.updated_at} event={event} onSaved={onChanged} />
              </div>
              <div>
                <Button variant="ghost" onClick={() => void summarise()}>
                  Write after-action summary
                </Button>
                {summary && (
                  <div className="mt-2">
                    <p className="mb-1 text-xs text-warning">{sourceNote(summary.source)}</p>
                    <Markdown>{summary.text}</Markdown>
                  </div>
                )}
              </div>
            </div>
          )}
        </Card>
      )}
    </>
  );
}
