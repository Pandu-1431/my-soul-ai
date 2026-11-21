"use client";

import { type FormEvent, useState } from "react";

import { Button, Card, Empty, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { api, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { matchesVolunteer, num, parseSkills, pct } from "./logic";
import { BLOOD_GROUPS, badge, message, ngo, type Stage, STAGES, type VolunteerData, type VolunteerItem } from "./types";

const CONSENT_FIELDS = [
  ["email", "Email", "email"],
  ["dob", "Date of birth", "date"],
  ["emergency_contact", "Emergency contact (name + phone)", "text"],
  ["guardian_name", "Guardian name (under 18)", "text"],
  ["guardian_consent_on", "Guardian consent on", "date"],
  ["consent_version", "Consent form version", "text"],
  ["consent_on", "Consent given on", "date"],
  ["safeguarding_trained_on", "Safeguarding training on", "date"],
  ["last_donation_on", "Last blood donation", "date"],
] as const;
type ConsentKey = (typeof CONSENT_FIELDS)[number][0];

export function VolunteerMetrics({ reloadKey }: { reloadKey: string }) {
  const m = useApi(() => unwrap(api.GET("/api/d/ngo/volunteers/metrics")), reloadKey);
  const d = m.data;
  return (
    <Card title="Volunteer health">
      <ErrorText>{m.error}</ErrorText>
      {m.loading && !d && <Spinner label="Loading metrics" />}
      {d && (
        <>
          <div className="grid grid-cols-2 gap-2 md:grid-cols-4">
            <Stat label="Attended hours" value={num(d.attended_hours)} />
            <Stat label="Show rate" value={pct(d.show_rate_pct)} hint="checked in / assigned" />
            <Stat label="90-day retention" value={pct(d.retention_90d_pct)} hint={`${d.active_current_90d} active now`} />
            <Stat label="Minors" value={d.minors} />
          </div>
          <p className="mt-2 text-xs text-muted">
            {Object.entries(d.by_stage)
              .map(([s, n]) => `${s} ${n}`)
              .join(" · ")}
            {d.missing_consent > 0 && <span className="text-warning"> · {d.missing_consent} without recorded consent</span>}
            {d.missing_emergency_contact > 0 && (
              <span className="text-warning"> · {d.missing_emergency_contact} without emergency contact</span>
            )}
          </p>
        </>
      )}
    </Card>
  );
}

function VolunteerForm({
  initial,
  onSaved,
  onCancel,
}: {
  initial?: VolunteerItem;
  onSaved: () => void;
  onCancel?: () => void;
}) {
  const [name, setName] = useState(initial?.data.name ?? "");
  const [phone, setPhone] = useState(initial?.data.phone ?? "");
  const [skills, setSkills] = useState(initial?.data.skills.join(", ") ?? "");
  const [weekends, setWeekends] = useState(initial?.data.available_weekends ?? true);
  const [stage, setStage] = useState<Stage>(initial?.data.stage ?? "applied");
  const [blood, setBlood] = useState(initial?.data.blood_group ?? "");
  const [consent, setConsent] = useState<Record<ConsentKey, string>>(
    () => Object.fromEntries(CONSENT_FIELDS.map(([k]) => [k, initial?.data[k] ?? ""])) as Record<ConsentKey, string>,
  );
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const data: VolunteerData = {
      name,
      phone: phone.trim() || null,
      skills: parseSkills(skills),
      available_weekends: weekends,
      stage,
      blood_group: blood || null,
      ...(Object.fromEntries(CONSENT_FIELDS.map(([k]) => [k, consent[k].trim() || null])) as Record<ConsentKey, string | null>),
    };
    try {
      if (initial) await ngo.update<VolunteerData>(initial.id, { title: name, data });
      else {
        await ngo.create<VolunteerData>({ kind: "volunteer", title: name, data });
        setName("");
        setPhone("");
        setSkills("");
      }
      onSaved();
    } catch (err) {
      setError(message(err, "Could not save the volunteer"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="flex flex-col gap-3">
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Name">
          <Input required maxLength={200} value={name} onChange={(e) => setName(e.target.value)} />
        </Field>
        <Field label="Phone (optional)">
          <Input type="tel" maxLength={30} value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+91 …" />
        </Field>
      </div>
      <Field label="Skills (comma separated)">
        <Input value={skills} onChange={(e) => setSkills(e.target.value)} placeholder="First aid, driving, Telugu" />
      </Field>
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" checked={weekends} onChange={(e) => setWeekends(e.target.checked)} className="h-4 w-4 accent-[var(--accent)]" />
        Available on weekends
      </label>
      <details className="rounded-lg border border-border p-2">
        <summary className="cursor-pointer text-sm font-medium">Stage, consent and emergency details</summary>
        <p className="my-2 text-xs text-muted">Personal data: kept only in your account, never sent to the AI.</p>
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Stage">
            <select className={inputClass} value={stage} onChange={(e) => setStage(e.target.value as Stage)}>
              {STAGES.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </Field>
          <Field label="Blood group">
            <select className={inputClass} value={blood} onChange={(e) => setBlood(e.target.value)}>
              <option value="">Not recorded</option>
              {BLOOD_GROUPS.map((b) => (
                <option key={b}>{b}</option>
              ))}
            </select>
          </Field>
          {CONSENT_FIELDS.map(([key, label, type]) => (
            <Field key={key} label={label}>
              <Input
                type={type}
                maxLength={200}
                value={consent[key]}
                onChange={(e) => setConsent((c) => ({ ...c, [key]: e.target.value }))}
              />
            </Field>
          ))}
        </div>
      </details>
      <ErrorText>{error}</ErrorText>
      <div className="flex gap-2">
        <Button type="submit" disabled={busy} className="flex-1 sm:flex-none">
          {busy ? "Saving…" : initial ? "Save changes" : "Add volunteer"}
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

export function VolunteersPanel({
  volunteers,
  eventCount,
  onChanged,
}: {
  volunteers: VolunteerItem[];
  eventCount: (volunteerId: number) => number;
  onChanged: () => void;
}) {
  const [query, setQuery] = useState("");
  const [weekendsOnly, setWeekendsOnly] = useState(false);
  const [editing, setEditing] = useState<number | null>(null);
  const [error, setError] = useState("");
  const shown = volunteers.filter((v) => matchesVolunteer(v, query, weekendsOnly));

  async function remove(v: VolunteerItem) {
    if (!window.confirm(`Remove ${v.data.name} from the directory?`)) return;
    setError("");
    try {
      await ngo.remove(v.id);
      onChanged();
    } catch (err) {
      setError(message(err, "Could not remove the volunteer"));
    }
  }

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_22rem]">
      <Card title={`Volunteers (${volunteers.length})`}>
        <div className="mb-3 flex flex-col gap-2 sm:flex-row sm:items-center">
          <Input type="search" placeholder="Search name or skill…" value={query} onChange={(e) => setQuery(e.target.value)} />
          <label className="flex shrink-0 items-center gap-2 text-sm text-muted">
            <input type="checkbox" checked={weekendsOnly} onChange={(e) => setWeekendsOnly(e.target.checked)} className="h-4 w-4" />
            Weekends only
          </label>
        </div>
        <ErrorText>{error}</ErrorText>
        {shown.length === 0 && (
          <Empty>{volunteers.length ? "No volunteers match." : "No volunteers yet. Add the first one."}</Empty>
        )}
        <ul className="flex flex-col divide-y divide-border">
          {shown.map((v) =>
            editing === v.id ? (
              <li key={v.id} className="py-3">
                <VolunteerForm
                  initial={v}
                  onCancel={() => setEditing(null)}
                  onSaved={() => {
                    setEditing(null);
                    onChanged();
                  }}
                />
              </li>
            ) : (
              <li key={v.id} className="flex items-start gap-3 py-3">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-medium break-words">{v.data.name}</span>
                    {v.data.available_weekends && <span className={`${badge} bg-accent-soft text-success`}>Weekends</span>}
                    {v.data.stage && <span className={`${badge} bg-background text-muted`}>{v.data.stage}</span>}
                    {!v.data.consent_on && <span className={`${badge} bg-background text-warning`}>no consent</span>}
                  </div>
                  {v.data.phone && (
                    <a className="text-sm text-accent" href={`tel:${v.data.phone.replace(/\s/g, "")}`}>
                      {v.data.phone}
                    </a>
                  )}
                  {v.data.skills.length > 0 && (
                    <div className="mt-1 flex flex-wrap gap-1">
                      {v.data.skills.map((s) => (
                        <span key={s} className={`${badge} bg-background text-muted`}>
                          {s}
                        </span>
                      ))}
                    </div>
                  )}
                  <div className="mt-1 text-xs text-muted">On {eventCount(v.id)} event roster(s)</div>
                </div>
                <div className="flex shrink-0 flex-col items-end gap-1">
                  <Button variant="ghost" onClick={() => setEditing(v.id)} aria-label={`Edit ${v.data.name}`}>
                    Edit
                  </Button>
                  <Button variant="danger" onClick={() => void remove(v)} aria-label={`Remove ${v.data.name}`}>
                    Remove
                  </Button>
                </div>
              </li>
            ),
          )}
        </ul>
      </Card>
      <Card title="Add a volunteer" className="self-start">
        <VolunteerForm onSaved={onChanged} />
      </Card>
    </div>
  );
}
