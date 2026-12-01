"use client";

import { useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Markdown } from "@/components/markdown";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner } from "@/components/ui";
import { api, apiFetch, ApiError, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { type CaseData, type CaseForm, EMPTY_FORM, parseStakeholders, toCaseData, toForm } from "./cases-lib";

type Item = { id: number; title: string; data: CaseData };
type Review = Schemas["CaseReview"];

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function Area({ label, hint, value, onChange, rows = 3 }: { label: string; hint?: string; value: string; onChange: (v: string) => void; rows?: number }) {
  return (
    <Field label={label}>
      <textarea className={cx(inputClass, "min-h-16")} rows={rows} value={value} onChange={(e) => onChange(e.target.value)} />
      {hint && <span className="text-xs text-muted">{hint}</span>}
    </Field>
  );
}

function Step({ n, title, ask, children }: { n: number; title: string; ask?: string; children: React.ReactNode }) {
  return (
    <section className="rounded-lg border border-border p-3">
      <h3 className="text-sm font-semibold">
        {n}. {title}
      </h3>
      {ask && <p className="mb-2 text-xs text-muted">{ask}</p>}
      <div className="flex flex-col gap-3">{children}</div>
    </section>
  );
}

export default function CasesPage() {
  const cases = useApi(() => apiFetch<Item[]>("GET", "/api/d/upsc/items?kind=case_study&limit=100"));
  const framework = useApi(() => unwrap(api.GET("/api/d/upsc/cases/framework")));
  const [id, setId] = useState<number | null>(null);
  const [form, setForm] = useState<CaseForm>(EMPTY_FORM);
  const [review, setReview] = useState<Review | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const set = <K extends keyof CaseForm>(key: K, value: CaseForm[K]) => setForm((f) => ({ ...f, [key]: value }));
  const stakeholders = parseStakeholders(form.stakeholders);
  const prompts = (name: string) => framework.data?.steps.find((s) => s.name === name)?.ask;

  function open(item: Item | null) {
    setId(item?.id ?? null);
    setForm(item ? toForm(item.title, item.data) : EMPTY_FORM);
    setReview(item?.data.score != null ? { score: item.data.score, checks: [], ai_feedback: item.data.ai_feedback ?? null, reviewed_with: item.data.reviewed_with ?? "rules" } : null);
    setError("");
  }

  async function save(): Promise<number | null> {
    if (!form.title.trim()) {
      setError("Give the case a title");
      return null;
    }
    const data = toCaseData(form);
    const saved = id
      ? await apiFetch<Item>("PATCH", `/api/d/upsc/items/${id}`, { title: form.title.trim(), data })
      : await apiFetch<Item>("POST", "/api/d/upsc/items", { kind: "case_study", title: form.title.trim(), data });
    setId(saved.id);
    cases.reload();
    return saved.id;
  }

  async function run(action: "save" | "review") {
    setBusy(true);
    setError("");
    try {
      const savedId = await save();
      if (savedId && action === "review") {
        setReview(await unwrap(api.POST("/api/d/upsc/cases/{item_id}/review", { params: { path: { item_id: savedId } } })));
        cases.reload();
      }
    } catch (e) {
      setError(message(e, action === "save" ? "Could not save" : "Could not review"));
    } finally {
      setBusy(false);
    }
  }

  function setOption(index: number, patch: Partial<CaseForm["options"][number]>) {
    set("options", form.options.map((o, i) => (i === index ? { ...o, ...patch } : o)));
  }

  const optionTitles = form.options.map((o) => o.title.trim()).filter(Boolean);

  return (
    <>
      <PageHeader title="GS4 case-study lab" subtitle="Work a dilemma step by step, then get it checked." />
      <div className="grid grid-cols-[minmax(0,1fr)] gap-4 px-4 pb-8 md:px-8 lg:grid-cols-[16rem_minmax(0,1fr)]">
        <Card title="Your cases" className="self-start" action={<Button variant="ghost" onClick={() => open(null)}>New</Button>}>
          {cases.loading && !cases.data && <Spinner />}
          {cases.data?.length === 0 && <Empty>No cases yet.</Empty>}
          <ul className="flex flex-col divide-y divide-border">
            {cases.data?.map((c) => (
              <li key={c.id}>
                <button className={cx("flex w-full items-center justify-between gap-2 py-2 text-left text-sm hover:text-accent", c.id === id && "text-accent")} onClick={() => open(c)}>
                  <span className="min-w-0 flex-1 truncate">{c.title}</span>
                  {c.data.score != null && <span className="shrink-0 text-xs text-muted">{Math.round(c.data.score * 100)}%</span>}
                </button>
              </li>
            ))}
          </ul>
        </Card>
        <div className="flex flex-col gap-3">
          <Card>
            <Field label="Title">
              <Input value={form.title} maxLength={300} placeholder="e.g. Tender clearance under pressure" onChange={(e) => set("title", e.target.value)} />
            </Field>
            <div className="mt-3 flex flex-col gap-3">
              <Area label="Scenario (paste the question)" value={form.scenario} onChange={(v) => set("scenario", v)} rows={4} />
              <Field label="Source (e.g. Mains 2023, or own)">
                <Input value={form.source} maxLength={200} onChange={(e) => set("source", e.target.value)} />
              </Field>
            </div>
          </Card>
          <Step n={1} title="Dilemma" ask={prompts("Dilemma")}>
            <Area label="In one sentence" value={form.dilemma} onChange={(v) => set("dilemma", v)} rows={2} />
          </Step>
          <Step n={2} title="Facts" ask={prompts("Facts")}>
            <Area label="One fact per line" value={form.facts} onChange={(v) => set("facts", v)} />
          </Step>
          <Step n={3} title="Stakeholders" ask={prompts("Stakeholders")}>
            <Area label="One per line: Name: what they need" value={form.stakeholders} onChange={(v) => set("stakeholders", v)} />
          </Step>
          <Step n={4} title="Values in conflict" ask={prompts("Values in conflict")}>
            <Area label="One value per line (at least two)" value={form.values} onChange={(v) => set("values", v)} rows={2} />
          </Step>
          <Step n={5} title="Options" ask={prompts("Options")}>
            {form.options.map((o, i) => (
              <div key={i} className="rounded-lg bg-background p-3">
                <Field label={`Option ${i + 1}`}>
                  <Input value={o.title} maxLength={200} onChange={(e) => setOption(i, { title: e.target.value })} />
                </Field>
                <div className="mt-2 grid gap-2 sm:grid-cols-2">
                  <Field label="Good">
                    <textarea className={cx(inputClass, "min-h-12")} value={o.pros} onChange={(e) => setOption(i, { pros: e.target.value })} />
                  </Field>
                  <Field label="Cost">
                    <textarea className={cx(inputClass, "min-h-12")} value={o.cons} onChange={(e) => setOption(i, { cons: e.target.value })} />
                  </Field>
                </div>
                {stakeholders.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5" role="group" aria-label={`Who option ${i + 1} helps`}>
                    {stakeholders.map((s) => {
                      const on = o.addresses.some((a) => a.toLowerCase() === s.name.toLowerCase());
                      return (
                        <button
                          type="button"
                          key={s.name}
                          aria-pressed={on}
                          onClick={() => setOption(i, { addresses: on ? o.addresses.filter((a) => a.toLowerCase() !== s.name.toLowerCase()) : [...o.addresses, s.name] })}
                          className={cx("rounded-full border px-2.5 py-1 text-xs", on ? "border-accent bg-accent-soft text-accent" : "border-border text-muted")}
                        >
                          helps {s.name}
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            ))}
            {form.options.length < 10 && (
              <Button variant="ghost" onClick={() => set("options", [...form.options, { title: "", pros: "", cons: "", addresses: [] }])}>
                Add an option
              </Button>
            )}
          </Step>
          <Step n={6} title="Decision" ask={prompts("Decision")}>
            <Field label="Chosen option">
              <select className={inputClass} value={form.chosen} onChange={(e) => set("chosen", e.target.value)}>
                <option value="">Choose one</option>
                {optionTitles.map((t) => (
                  <option key={t}>{t}</option>
                ))}
              </select>
            </Field>
            <Area label="Rules you rely on (one per line)" value={form.laws} onChange={(v) => set("laws", v)} rows={2} />
            <Area label="Justification: law, conscience, public interest" value={form.justification} onChange={(v) => set("justification", v)} rows={5} />
          </Step>
          <ErrorText>{error}</ErrorText>
          <div className="flex flex-wrap gap-2">
            <Button onClick={() => void run("review")} disabled={busy}>
              {busy ? "Working…" : "Save and review"}
            </Button>
            <Button variant="ghost" onClick={() => void run("save")} disabled={busy}>
              Save only
            </Button>
          </div>
          {review && (
            <Card title={`Review: ${Math.round(review.score * 100)}% of the structure checks`}>
              {review.checks.length > 0 && (
                <ul className="flex flex-col gap-1 text-sm">
                  {review.checks.map((c) => (
                    <li key={c.name} className="flex gap-2">
                      <span aria-hidden className={c.passed ? "text-success" : "text-danger"}>
                        {c.passed ? "✓" : "✗"}
                      </span>
                      <span>
                        {c.name}
                        {!c.passed && <span className="text-muted"> — {c.tip}</span>}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
              <p className="mt-2 text-xs text-muted">{framework.data?.note}</p>
              {review.ai_feedback && (
                <div className="mt-3 rounded-lg bg-background p-3">
                  <div className="mb-1 text-xs text-muted">Examiner view (AI; verify rules and facts yourself)</div>
                  <Markdown>{review.ai_feedback}</Markdown>
                </div>
              )}
            </Card>
          )}
        </div>
      </div>
    </>
  );
}
