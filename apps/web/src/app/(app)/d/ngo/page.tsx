"use client";

import { useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Card, cx, ErrorText, Spinner, Stat } from "@/components/ui";
import { api, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { CompliancePanel } from "./compliance";
import { CsrPanel } from "./csr";
import { EventsPanel } from "./events";
import { EVENT_LABELS, type EventType, indiaLabel, num, pct } from "./logic";
import { ProgrammesPanel } from "./programmes";
import { SetupPanel } from "./setup";
import { type EventData, ngo, type ProposalData, type VolunteerData } from "./types";
import { VolunteerMetrics, VolunteersPanel } from "./volunteers";

const TABS = [
  { id: "events", label: "Events" },
  { id: "volunteers", label: "Volunteers" },
  { id: "programmes", label: "Programmes" },
  { id: "setup", label: "Setup" },
  { id: "compliance", label: "Compliance" },
  { id: "csr", label: "CSR" },
] as const;
type Tab = (typeof TABS)[number]["id"];

function ImpactCard({ reloadKey }: { reloadKey: string }) {
  const impact = useApi(() => unwrap(api.GET("/api/d/ngo/impact")), reloadKey);
  const i = impact.data;
  return (
    <Card title="Impact">
      <ErrorText>{impact.error}</ErrorText>
      {impact.loading && !i && <Spinner label="Loading impact" />}
      {i && (
        <>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
            <Stat label="Events held" value={i.events_held} />
            <Stat
              label="Volunteer-hours"
              value={Number(i.volunteer_hours).toLocaleString("en-IN")}
              hint={`assigned; ${num(i.attended_hours)} attended`}
            />
            <Stat label="Volunteers" value={i.volunteers} />
            <Stat label="Upcoming events" value={i.upcoming_events} />
          </div>
          {i.results.events_with_outputs > 0 && (
            <div className="mt-3 grid grid-cols-2 gap-3 md:grid-cols-4">
              {i.results.waste_kg !== null && <Stat label="Waste collected" value={num(i.results.waste_kg, " kg")} hint={`${num(i.results.kg_per_volunteer_hour)} kg per vol-hour`} />}
              {i.results.units_collected !== null && <Stat label="Blood units" value={i.results.units_collected} hint={`deferral ${pct(i.results.deferral_rate_pct)}`} />}
              {i.results.participants !== null && <Stat label="Participants" value={i.results.participants} />}
              {i.results.average_gain !== null && <Stat label="Knowledge gain" value={num(i.results.average_gain)} hint="normalised, average" />}
            </div>
          )}
          {Object.keys(i.held_by_type).length > 0 && (
            <p className="mt-3 text-xs text-muted">
              Held:{" "}
              {Object.entries(i.held_by_type)
                .map(([type, count]) => `${EVENT_LABELS[type as EventType] ?? type} ${count}`)
                .join(" · ")}
            </p>
          )}
          {i.upcoming_with_shortfall.length > 0 && (
            <div className="mt-3">
              <h3 className="mb-1 text-sm font-semibold text-danger">Upcoming events short of volunteers</h3>
              <ul className="flex flex-col divide-y divide-border text-sm">
                {i.upcoming_with_shortfall.map((g) => (
                  <li key={g.event_id} className="flex items-center gap-2 py-1.5">
                    <span className="min-w-0 flex-1">
                      <span className="font-medium break-words">{g.title}</span>
                      <span className="block text-xs text-muted">
                        {indiaLabel(g.starts_at)} · {g.location}
                      </span>
                    </span>
                    <span className="shrink-0 text-xs tabular-nums">
                      {g.assigned}/{g.needed} · <span className="text-danger">need {g.shortfall}</span>
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {i.upcoming_events > 0 && i.upcoming_with_shortfall.length === 0 && (
            <p className="mt-3 text-sm text-success">Every upcoming event is fully staffed.</p>
          )}
        </>
      )}
    </Card>
  );
}

export default function NgoPage() {
  const [tab, setTab] = useState<Tab>("events");
  const volunteers = useApi(() => ngo.list<VolunteerData>({ kind: "volunteer" }));
  const events = useApi(() => ngo.list<EventData>({ kind: "event" }));
  const proposals = useApi(() => ngo.list<ProposalData>({ kind: "csr_proposal" }));
  const [version, setVersion] = useState(0);

  const reloadAll = () => {
    volunteers.reload();
    events.reload();
    proposals.reload();
    setVersion((v) => v + 1);
  };
  const loading = !volunteers.data || !events.data || !proposals.data;
  const error = volunteers.error || events.error || proposals.error;

  return (
    <>
      <PageHeader title="Vizag Volunteers" subtitle="Volunteers, events, impact, programmes, registration and compliance for the NGO." />
      <div className="flex flex-col gap-4 px-4 pb-8 md:px-8">
        <ImpactCard reloadKey={String(version)} />
        <div role="tablist" aria-label="NGO sections" className="grid grid-cols-3 gap-1 rounded-xl border border-border bg-surface p-1 sm:flex">
          {TABS.map((t) => (
            <button
              key={t.id}
              role="tab"
              type="button"
              aria-selected={tab === t.id}
              onClick={() => setTab(t.id)}
              className={cx(
                "flex-1 rounded-lg px-3 py-2 text-sm font-medium",
                tab === t.id ? "bg-accent text-white" : "text-muted hover:bg-background",
              )}
            >
              {t.label}
            </button>
          ))}
        </div>
        <ErrorText>{error}</ErrorText>
        {loading && !error && <Spinner label="Loading workspace" />}
        {!loading && (
          <div role="tabpanel">
            {tab === "events" && (
              <EventsPanel events={events.data!} volunteers={volunteers.data!} onChanged={reloadAll} />
            )}
            {tab === "volunteers" && <VolunteerMetrics reloadKey={String(version)} />}
            {tab === "volunteers" && (
              <VolunteersPanel
                volunteers={volunteers.data!}
                eventCount={(id) => events.data!.filter((e) => e.data.volunteer_ids.includes(id)).length}
                onChanged={reloadAll}
              />
            )}
            {tab === "csr" && <CsrPanel proposals={proposals.data!} onChanged={reloadAll} />}
            {tab === "programmes" && <ProgrammesPanel />}
            {tab === "setup" && <SetupPanel />}
            {tab === "compliance" && <CompliancePanel />}
          </div>
        )}
      </div>
    </>
  );
}
