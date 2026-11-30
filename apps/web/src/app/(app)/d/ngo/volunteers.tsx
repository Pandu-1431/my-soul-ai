"use client";

import { type FormEvent, useState } from "react";

import { Button, Card, Empty, ErrorText, Field, Input } from "@/components/ui";

import { matchesVolunteer, parseSkills } from "./logic";
import { badge, message, ngo, type VolunteerData, type VolunteerItem } from "./types";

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
