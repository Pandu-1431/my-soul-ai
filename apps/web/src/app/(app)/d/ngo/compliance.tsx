"use client";

import { useState } from "react";

import { Button, Card, cx, Empty, ErrorText, Input, inputClass, Spinner } from "@/components/ui";
import { api, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { byMonth, currentFy, daysLabel, nextDue, STATE_CLASS } from "./logic";
import { FORM_LABELS, LEGAL_FORMS, type LegalForm, message } from "./types";

type Occurrence = Schemas["NgoOccurrence"];

function Row({ o, onChanged }: { o: Occurrence; onChanged: () => void }) {
  const [filedOn, setFiledOn] = useState(o.filed_on ?? "");
  const [ack, setAck] = useState(o.ack_no ?? "");
  const [open, setOpen] = useState(false);
  const [error, setError] = useState("");

  async function save(filed: string | null) {
    setError("");
    try {
      await unwrap(
        api.POST("/api/d/ngo/compliance/{obligation_id}/filed", {
          params: { path: { obligation_id: o.obligation_id } },
          body: { due: o.due, filed_on: filed, ack_no: ack.trim() || null },
        }),
      );
      setOpen(false);
      onChanged();
    } catch (err) {
      setError(message(err, "Could not save the filing"));
    }
  }

  return (
    <li className="py-2 text-sm">
      <div className="flex items-start gap-2">
        <span className="min-w-0 flex-1">
          <span className="font-medium break-words">{o.title}</span>
          <span className="block text-xs text-muted">
            {o.period} · due {o.due}
            {o.provisional && " (AGM date not yet recorded)"}
          </span>
        </span>
        <span className={cx("shrink-0 text-xs", STATE_CLASS[o.state])}>
          {o.state === "filed" ? `filed ${o.filed_on}` : daysLabel(o.days_left)}
        </span>
        <Button variant="ghost" className="px-2 py-1 text-xs" onClick={() => setOpen((v) => !v)} aria-expanded={open}>
          {o.state === "filed" ? "Edit" : "Filed"}
        </Button>
      </div>
      {open && (
        <div className="mt-2 flex flex-col gap-2 rounded-lg bg-background p-2">
          <p className="text-xs text-muted">
            {o.law_ref}
            {o.source_url && (
              <>
                {" · "}
                <a className="text-accent" href={o.source_url} target="_blank" rel="noreferrer">
                  official portal
                </a>
              </>
            )}
          </p>
          <div className="grid grid-cols-2 gap-2">
            <Input type="date" aria-label="Filed on" value={filedOn} onChange={(e) => setFiledOn(e.target.value)} />
            <Input placeholder="Acknowledgement no." maxLength={100} value={ack} onChange={(e) => setAck(e.target.value)} />
          </div>
          <div className="flex gap-2">
            <Button disabled={!filedOn} onClick={() => void save(filedOn)}>
              Save
            </Button>
            {o.state === "filed" && (
              <Button variant="danger" onClick={() => void save(null)}>
                Not filed
              </Button>
            )}
          </div>
          <ErrorText>{error}</ErrorText>
        </div>
      )}
    </li>
  );
}

export function CompliancePanel() {
  const [fy, setFy] = useState(currentFy());
  const [form, setForm] = useState<LegalForm | "">("");
  const [seedForm, setSeedForm] = useState<LegalForm>("trust");
  const [tds, setTds] = useState(false);
  const [fcra, setFcra] = useState(false);
  const [error, setError] = useState("");
  const cal = useApi(
    () => unwrap(api.GET("/api/d/ngo/compliance/calendar", { params: { query: { fy, form: form || undefined } } })),
    `${fy}|${form}`,
  );
  const c = cal.data;

  async function seed() {
    setError("");
    try {
      await unwrap(api.POST("/api/d/ngo/compliance/seed", { params: { query: { form: seedForm, tds, fcra } } }));
      cal.reload();
    } catch (err) {
      setError(message(err, "Could not set up the calendar"));
    }
  }

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_22rem]">
      <div className="flex flex-col gap-4">
        <Card title="Next due">
          <ErrorText>{cal.error}</ErrorText>
          {cal.loading && !c && <Spinner label="Loading calendar" />}
          {c && nextDue(c.occurrences).length === 0 && <Empty>Nothing due this year. Set up the calendar on the right.</Empty>}
          {c && (
            <ul className="flex flex-col divide-y divide-border">
              {nextDue(c.occurrences).map((o) => (
                <Row key={`${o.obligation_id}|${o.due}`} o={o} onChanged={cal.reload} />
              ))}
            </ul>
          )}
        </Card>
        <Card
          title={c ? `Calendar ${c.fy_label}` : "Calendar"}
          action={
            <div className="flex gap-1">
              <Button variant="ghost" className="px-2 py-1" onClick={() => setFy(fy - 1)} aria-label="Previous year">
                ‹
              </Button>
              <Button variant="ghost" className="px-2 py-1" onClick={() => setFy(fy + 1)} aria-label="Next year">
                ›
              </Button>
            </div>
          }
        >
          <select
            className={cx(inputClass, "mb-2")}
            value={form}
            onChange={(e) => setForm(e.target.value as LegalForm | "")}
            aria-label="Filter by legal form"
          >
            <option value="">All obligations</option>
            {LEGAL_FORMS.map((f) => (
              <option key={f} value={f}>
                {FORM_LABELS[f]}
              </option>
            ))}
          </select>
          {c &&
            byMonth(c.occurrences).map(([key, label, rows]) => (
              <div key={key} className="mt-2">
                <h3 className="text-xs font-semibold text-muted uppercase">{label}</h3>
                <ul className="flex flex-col divide-y divide-border">
                  {rows.map((o) => (
                    <Row key={`${o.obligation_id}|${o.due}`} o={o} onChanged={cal.reload} />
                  ))}
                </ul>
              </div>
            ))}
        </Card>
      </div>
      <Card title="Set up the calendar" className="self-start">
        <div className="flex flex-col gap-2 text-sm">
          <select className={inputClass} value={seedForm} onChange={(e) => setSeedForm(e.target.value as LegalForm)} aria-label="Legal form">
            {LEGAL_FORMS.map((f) => (
              <option key={f} value={f}>
                {FORM_LABELS[f]}
              </option>
            ))}
          </select>
          <label className="flex items-center gap-2">
            <input type="checkbox" className="h-4 w-4" checked={tds} onChange={(e) => setTds(e.target.checked)} />
            We deduct TDS (salaries / contractors)
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" className="h-4 w-4" checked={fcra} onChange={(e) => setFcra(e.target.checked)} />
            FCRA registered
          </label>
          <Button onClick={() => void seed()}>Add obligations</Button>
          <ErrorText>{error}</ErrorText>
          <p className="text-xs text-muted">
            Dates use 1961-Act names; the Income-tax Act 2025 applies from April 2026. Verify each with a CA or the official
            portal. The app records what you tell it; it never files anything.
          </p>
        </div>
      </Card>
    </div>
  );
}
