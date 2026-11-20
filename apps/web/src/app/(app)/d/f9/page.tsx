"use client";

import { useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Card, cx, ErrorText, Spinner, Stat } from "@/components/ui";
import { api, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { ClientsPanel } from "./clients";
import { InvoicesPanel } from "./invoices";
import { inr } from "./money";
import { ProjectsPanel } from "./projects";
import { type ClientData, f9, type InvoiceData, type ProjectData } from "./types";

const TABS = [
  { id: "projects", label: "Projects" },
  { id: "invoices", label: "Invoices" },
  { id: "clients", label: "Clients" },
] as const;
type Tab = (typeof TABS)[number]["id"];

function monthName(month: string): string {
  const [year, m] = month.split("-").map(Number);
  return new Date(year, m - 1, 1).toLocaleDateString("en-IN", { month: "long", year: "numeric" });
}

export default function F9Page() {
  const [tab, setTab] = useState<Tab>("projects");
  const summary = useApi(() => unwrap(api.GET("/api/d/f9/summary")));
  const clients = useApi(() => f9.list<ClientData>({ kind: "client" }));
  const projects = useApi(() => f9.list<ProjectData>({ kind: "project" }));
  const invoices = useApi(() => f9.list<InvoiceData>({ kind: "invoice" }));

  const reloadAll = () => {
    summary.reload();
    clients.reload();
    projects.reload();
    invoices.reload();
  };
  const loading = !clients.data || !projects.data || !invoices.data;
  const error = clients.error || projects.error || invoices.error;
  const s = summary.data;

  return (
    <>
      <PageHeader title="F9 Business" subtitle="Clients, projects with kanban boards, and exact GST invoices." />
      <div className="flex flex-col gap-4 px-4 pb-8 md:px-8">
        <Card>
          <ErrorText>{summary.error}</ErrorText>
          {summary.loading && !s && <Spinner label="Loading summary" />}
          {s && (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <Stat label="Active projects" value={s.active_projects} />
              <Stat
                label="Outstanding"
                value={inr(s.outstanding)}
                hint={`${s.outstanding_invoices} sent, unpaid invoice(s)`}
              />
              <Stat
                label="Paid this month"
                value={inr(s.paid_this_month)}
                hint={`${s.paid_invoices_this_month} invoice(s) · ${monthName(s.month)} (India time)`}
              />
            </div>
          )}
        </Card>

        <div role="tablist" aria-label="F9 sections" className="flex gap-1 rounded-xl border border-border bg-surface p-1">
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
            {tab === "projects" && (
              <ProjectsPanel projects={projects.data!} clients={clients.data!} onChanged={reloadAll} />
            )}
            {tab === "invoices" && (
              <InvoicesPanel invoices={invoices.data!} clients={clients.data!} onChanged={reloadAll} />
            )}
            {tab === "clients" && (
              <ClientsPanel
                clients={clients.data!}
                projectCount={(id) => projects.data!.filter((p) => p.data.client_id === id).length}
                onChanged={reloadAll}
              />
            )}
          </div>
        )}
      </div>
    </>
  );
}
