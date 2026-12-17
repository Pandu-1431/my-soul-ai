"use client";

import { useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Button, Card, Empty, ErrorText, Field, Input, Spinner } from "@/components/ui";
import { api, apiFetch, ApiError, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { changeText, EMPTY_FACT, type FactData, type FactForm, factProblem, fromFactData, toFactData } from "./facts-lib";

type Item = { id: number; title: string; data: FactData };
type Refresh = Schemas["RefreshResult"];

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

export default function FactsPage() {
  const items = useApi(() => apiFetch<Item[]>("GET", "/api/d/upsc/items?kind=fact&limit=500"));
  const series = useApi(() => unwrap(api.GET("/api/d/upsc/facts/changes")));
  const [id, setId] = useState<number | null>(null);
  const [form, setForm] = useState<FactForm>(EMPTY_FACT);
  const [query, setQuery] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState<Refresh | null>(null);

  const set = <K extends keyof FactForm>(key: K, value: FactForm[K]) => setForm((f) => ({ ...f, [key]: value }));
  const reload = () => {
    items.reload();
    series.reload();
  };

  async function save() {
    const problem = factProblem(form);
    if (problem) return setError(problem);
    setBusy(true);
    setError("");
    try {
      const data = toFactData(form);
      const title = `${data.indicator} ${data.period} (${data.geo})`.slice(0, 300);
      if (id) await apiFetch("PATCH", `/api/d/upsc/items/${id}`, { title, data });
      else await apiFetch("POST", "/api/d/upsc/items", { kind: "fact", title, data });
      setId(null);
      setForm(EMPTY_FACT);
      reload();
    } catch (e) {
      setError(message(e, "Could not save"));
    } finally {
      setBusy(false);
    }
  }

  async function remove(itemId: number) {
    setError("");
    try {
      await apiFetch("DELETE", `/api/d/upsc/items/${itemId}`);
      if (id === itemId) {
        setId(null);
        setForm(EMPTY_FACT);
      }
      reload();
    } catch (e) {
      setError(message(e, "Could not delete"));
    }
  }

  async function pull() {
    setBusy(true);
    setError("");
    try {
      setRefresh(await unwrap(api.POST("/api/d/upsc/facts/refresh")));
      reload();
    } catch (e) {
      setError(message(e, "Could not refresh"));
    } finally {
      setBusy(false);
    }
  }

  const q = query.trim().toLowerCase();
  const shown = (items.data ?? []).filter((i) => !q || `${i.data.indicator} ${i.data.geo} ${i.data.source}`.toLowerCase().includes(q));

  return (
    <>
      <PageHeader title="Fact & data bank" subtitle="Statistics for answers and essays, each with its period and source." />
      <div className="grid grid-cols-[minmax(0,1fr)] gap-4 px-4 pb-8 md:px-8 lg:grid-cols-[22rem_minmax(0,1fr)]">
        <div className="flex flex-col gap-4 self-start">
          <Card title={id ? "Edit fact" : "Add a fact"}>
            <div className="flex flex-col gap-3">
              <Field label="Indicator">
                <Input value={form.indicator} onChange={(e) => set("indicator", e.target.value)} />
              </Field>
              <div className="grid grid-cols-2 gap-3">
                <Field label="Value">
                  <Input inputMode="decimal" value={form.value} onChange={(e) => set("value", e.target.value)} />
                </Field>
                <Field label="Unit">
                  <Input value={form.unit} onChange={(e) => set("unit", e.target.value)} />
                </Field>
                <Field label="Period (e.g. 2024)">
                  <Input value={form.period} onChange={(e) => set("period", e.target.value)} />
                </Field>
                <Field label="Geography">
                  <Input value={form.geo} onChange={(e) => set("geo", e.target.value)} />
                </Field>
              </div>
              <Field label="Source (required)">
                <Input value={form.source} onChange={(e) => set("source", e.target.value)} />
              </Field>
              <Field label="Source URL">
                <Input value={form.source_url} onChange={(e) => set("source_url", e.target.value)} />
              </Field>
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={form.verified} onChange={(e) => set("verified", e.target.checked)} />I checked this against the source
              </label>
              <Field label="Note">
                <Input value={form.note} onChange={(e) => set("note", e.target.value)} />
              </Field>
              {error && <ErrorText>{error}</ErrorText>}
              <div className="flex gap-2">
                <Button onClick={save} disabled={busy}>
                  {id ? "Save changes" : "Add fact"}
                </Button>
                {id && (
                  <Button
                    variant="ghost"
                    onClick={() => {
                      setId(null);
                      setForm(EMPTY_FACT);
                    }}
                  >
                    Cancel
                  </Button>
                )}
              </div>
            </div>
          </Card>
          <Card title="Official data">
            <p className="text-xs text-muted">Pulls World Bank indicators for India (GDP growth, inflation, unemployment), once a day. MoSPI is not pulled yet: add those by hand.</p>
            <Button className="mt-3" variant="ghost" onClick={pull} disabled={busy}>
              {busy ? "Working..." : "Refresh from World Bank"}
            </Button>
            {refresh && (
              <p className="mt-2 text-xs">
                {refresh.created} added, {refresh.skipped} already there
                {refresh.already_today.length > 0 && `, ${refresh.already_today.length} already refreshed today`}.
                {refresh.errors.map((e) => (
                  <span key={e} className="block text-danger">
                    {e}
                  </span>
                ))}
              </p>
            )}
          </Card>
        </div>
        <div className="flex min-w-0 flex-col gap-4">
          <Card title="Change over time">
            {series.loading && <Spinner />}
            {series.data && series.data.length === 0 && <Empty>Add two periods of the same indicator to see the change.</Empty>}
            <div className="flex flex-col gap-4">
              {series.data
                ?.filter((s) => s.points.length > 1)
                .map((s) => (
                  <div key={`${s.indicator}|${s.geo}`}>
                    <div className="text-sm font-medium">
                      {s.indicator} <span className="text-muted">({s.geo}{s.unit ? `, ${s.unit}` : ""})</span>
                      {!s.verified && <span className="ml-2 rounded bg-accent-soft px-1.5 py-0.5 text-xs text-accent">unverified</span>}
                    </div>
                    <ul className="mt-1 text-sm">
                      {s.points.map((p) => (
                        <li key={p.period} className="flex justify-between gap-3 border-t border-border py-1">
                          <span>{p.period}</span>
                          <span>{p.value}</span>
                          <span className="text-muted">{changeText(p.delta, p.pct)}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
            </div>
          </Card>
          <Card title={`Facts (${shown.length})`} action={<Input className="w-40" placeholder="Search" value={query} onChange={(e) => setQuery(e.target.value)} />}>
            {items.loading && <Spinner />}
            {items.data && shown.length === 0 && <Empty>No facts yet. Nothing is pre-filled: add one with its source, or refresh from the World Bank.</Empty>}
            <ul className="flex flex-col">
              {shown.map((i) => (
                <li key={i.id} className="border-t border-border py-2 text-sm first:border-t-0">
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="font-medium">
                        {i.data.indicator}: {i.data.value} {i.data.unit}
                      </div>
                      <div className="text-xs text-muted">
                        {i.data.geo}, {i.data.period} | {i.data.source}
                        {i.data.retrieved_on ? ` | retrieved ${i.data.retrieved_on}` : ""}
                      </div>
                      {i.data.source_url && (
                        <a className="break-all text-xs text-accent" href={i.data.source_url} target="_blank" rel="noreferrer">
                          {i.data.source_url}
                        </a>
                      )}
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <span className={i.data.verified ? "rounded bg-accent-soft px-1.5 py-0.5 text-xs text-accent" : "rounded border border-border px-1.5 py-0.5 text-xs text-muted"}>
                        {i.data.verified ? "verified" : "unverified"}
                      </span>
                      <Button
                        variant="ghost"
                        onClick={() => {
                          setId(i.id);
                          setForm(fromFactData(i.data));
                          setError("");
                        }}
                      >
                        Edit
                      </Button>
                      <Button variant="danger" onClick={() => remove(i.id)}>
                        Delete
                      </Button>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      </div>
    </>
  );
}
