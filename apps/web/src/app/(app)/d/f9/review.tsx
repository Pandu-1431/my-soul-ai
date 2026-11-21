"use client";

import { type FormEvent, useState } from "react";

import { Button, Card, cx, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { api, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { inr } from "./money";
import { bullets, mondayOf } from "./pro";
import { f9, indiaToday, message, type ProfileData, type ProfileItem } from "./types";

type Kpis = Schemas["Kpis"];

function KpiGrid({ kpis, red }: { kpis: Kpis; red: string[] }) {
  const flag = (key: string) => (red.includes(key) ? " · RED" : "");
  return (
    <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      <Stat label="Invoiced this week" value={inr(kpis.revenue_invoiced)} />
      <Stat label="Collected this week" value={inr(kpis.collected)} />
      <Stat label={`Weighted pipeline${flag("weighted_pipeline")}`} value={inr(kpis.weighted_pipeline)} />
      <Stat label={`Overdue${flag("overdue_amount")}`} value={inr(kpis.overdue_amount)} hint={`of ${inr(kpis.receivables)} owed`} />
      <Stat label="DSO" value={kpis.dso === null ? "—" : `${kpis.dso} d`} />
      <Stat label="Active projects" value={kpis.active_projects} />
      <Stat label="Utilisation" value={kpis.utilisation === null ? "—" : `${kpis.utilisation}%`} hint="Needs timesheets (later)" />
      <Stat label="Red projects" value={kpis.red_projects ?? "—"} hint="Needs milestones (later)" />
    </div>
  );
}

export function ReviewPanel() {
  const [week, setWeek] = useState(mondayOf(indiaToday()));
  const card = useApi(() => unwrap(api.GET("/api/d/f9/scorecard", { params: { query: { week } } })), week);
  const saved = useApi(() => f9.list<{ week_start: string; wins: string; misses: string; priorities: string[]; kpis: Kpis | null }>({ kind: "weekly_review" }));
  const [notes, setNotes] = useState("");
  const [wins, setWins] = useState("");
  const [misses, setMisses] = useState("");
  const [priorities, setPriorities] = useState(["", "", ""]);
  const [notice, setNotice] = useState("");
  const [lesson, setLesson] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const existing = saved.data?.find((r) => r.data.week_start === week);

  async function draft() {
    setBusy(true);
    setError("");
    try {
      const d = await unwrap(api.POST("/api/d/f9/weekly-review/draft", { body: { week_start: week, notes } }));
      setWins(d.wins.map((w) => `- ${w}`).join("\n"));
      setMisses(d.misses.map((w) => `- ${w}`).join("\n"));
      setPriorities([0, 1, 2].map((i) => d.priorities[i] ?? ""));
      setNotice(d.notice ?? "Drafted by AI: check every line.");
    } catch (err) {
      setError(message(err, "Could not draft the review"));
    } finally {
      setBusy(false);
    }
  }

  async function save(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await unwrap(
        api.POST("/api/d/f9/weekly-review", {
          body: { week_start: week, wins, misses, priorities: priorities.map((p) => p.trim()).filter(Boolean) },
        }),
      );
      saved.reload();
    } catch (err) {
      setError(message(err, "Could not save the review"));
    }
  }

  async function proposeLesson() {
    if (!existing || !lesson.trim()) return;
    setError("");
    try {
      await unwrap(api.POST("/api/d/f9/weekly-review/{review_id}/lesson", { params: { path: { review_id: existing.id } }, body: { lesson } }));
      setLesson("");
      setNotice("Lesson sent to your Approvals inbox; it is saved to memory only when you approve it.");
    } catch (err) {
      setError(message(err, "Could not propose the lesson"));
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <Card
        title="KPI scorecard"
        action={<Input aria-label="Week" type="date" className="w-40" value={week} onChange={(e) => e.target.value && setWeek(mondayOf(e.target.value))} />}
      >
        <ErrorText>{card.error}</ErrorText>
        {!card.data && <Spinner label="Loading scorecard" />}
        {card.data && (
          <>
            <p className="mb-2 text-xs text-muted">Week {card.data.week_start} – {card.data.week_end}</p>
            <KpiGrid kpis={card.data.kpis} red={card.data.red} />
            <ul className="mt-2 list-disc pl-5 text-xs text-muted">
              {card.data.notes.map((n) => <li key={n}>{n}</li>)}
            </ul>
          </>
        )}
      </Card>
      <Card title={existing ? `Saved review for ${week}` : "Weekly review"}>
        {existing ? (
          <div className="flex flex-col gap-2 text-sm">
            <p className="font-medium">Wins</p>
            <ul className="list-disc pl-5">{bullets(existing.data.wins).map((b) => <li key={b}>{b}</li>)}</ul>
            <p className="font-medium">Misses</p>
            <ul className="list-disc pl-5">{bullets(existing.data.misses).map((b) => <li key={b}>{b}</li>)}</ul>
            <p className="font-medium">Priorities</p>
            <ol className="list-decimal pl-5">{existing.data.priorities.map((p) => <li key={p}>{p}</li>)}</ol>
            {existing.data.kpis && (
              <p className="text-xs text-muted">Snapshot frozen at save: invoiced {inr(existing.data.kpis.revenue_invoiced)}, collected {inr(existing.data.kpis.collected)}, overdue {inr(existing.data.kpis.overdue_amount)}.</p>
            )}
            <Field label="Save this week's lesson to memory (needs your approval)">
              <Input maxLength={2000} value={lesson} onChange={(e) => setLesson(e.target.value)} />
            </Field>
            <Button variant="ghost" className="self-start" onClick={() => void proposeLesson()}>Propose lesson</Button>
          </div>
        ) : (
          <form onSubmit={save} className="flex flex-col gap-3">
            <Field label="Notes for the draft (optional)">
              <textarea className={cx(inputClass, "min-h-16")} maxLength={5000} value={notes} onChange={(e) => setNotes(e.target.value)} />
            </Field>
            <Button type="button" variant="ghost" className="self-start" disabled={busy} onClick={() => void draft()}>{busy ? "Drafting…" : "Draft from numbers"}</Button>
            <Field label="Wins"><textarea className={cx(inputClass, "min-h-20")} maxLength={5000} value={wins} onChange={(e) => setWins(e.target.value)} /></Field>
            <Field label="Misses"><textarea className={cx(inputClass, "min-h-20")} maxLength={5000} value={misses} onChange={(e) => setMisses(e.target.value)} /></Field>
            {priorities.map((p, i) => (
              <Field key={i} label={`Priority ${i + 1}`}>
                <Input maxLength={200} value={p} onChange={(e) => setPriorities(priorities.map((x, j) => (j === i ? e.target.value : x)))} />
              </Field>
            ))}
            <Button type="submit" className="self-start">Save review</Button>
          </form>
        )}
        {notice && <p className="mt-2 text-xs text-warning">{notice}</p>}
        <ErrorText>{error}</ErrorText>
      </Card>
    </div>
  );
}

const DEFAULT_PROFILE: ProfileData = {
  legal_name: "",
  gstin: null,
  state_code: "37",
  address: "",
  lut_arn: null,
  bank_name: "",
  bank_account: null,
  bank_ifsc: null,
  invoice_prefix: "F9",
  gst_scheme: "monthly",
  has_employees_pf: false,
  tds_deductor: false,
  advance_tax: true,
  professional_tax: false,
  monthly_revenue_target: null,
};

export function SettingsPanel({ profile, onChanged }: { profile: ProfileItem | undefined; onChanged: () => void }) {
  const [p, setP] = useState<ProfileData>({ ...DEFAULT_PROFILE, ...profile?.data });
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);
  const text = (key: keyof ProfileData) => (p[key] as string | null) ?? "";
  const set = (key: keyof ProfileData, value: string | boolean | null) => setP({ ...p, [key]: value });

  async function save(event: FormEvent) {
    event.preventDefault();
    setError("");
    setSaved(false);
    const data: ProfileData = {
      ...p,
      gstin: p.gstin?.trim().toUpperCase() || null,
      lut_arn: p.lut_arn?.trim() || null,
      bank_account: p.bank_account?.trim() || null,
      bank_ifsc: p.bank_ifsc?.trim().toUpperCase() || null,
      monthly_revenue_target: p.monthly_revenue_target?.trim() || null,
    };
    if (data.gstin) data.state_code = data.gstin.slice(0, 2);
    try {
      if (profile) await f9.update<ProfileData>(profile.id, { title: data.legal_name || "Business profile", data });
      else await f9.create<ProfileData>({ kind: "business_profile", title: data.legal_name || "Business profile", data });
      setSaved(true);
      onChanged();
    } catch (err) {
      setError(message(err, "Could not save settings"));
    }
  }

  return (
    <Card title="Business profile (on every invoice)">
      <form onSubmit={save} className="flex flex-col gap-3">
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Legal name"><Input maxLength={200} value={p.legal_name} onChange={(e) => set("legal_name", e.target.value)} /></Field>
          <Field label="GSTIN"><Input maxLength={15} value={text("gstin")} onChange={(e) => set("gstin", e.target.value)} /></Field>
          <Field label="State code (37 = Andhra Pradesh)"><Input maxLength={2} value={p.state_code} onChange={(e) => set("state_code", e.target.value)} /></Field>
          <Field label="Invoice prefix"><Input maxLength={5} value={p.invoice_prefix} onChange={(e) => set("invoice_prefix", e.target.value.toUpperCase())} /></Field>
          <Field label="Address"><Input maxLength={500} value={p.address} onChange={(e) => set("address", e.target.value)} /></Field>
          <Field label="LUT ARN (exports)"><Input maxLength={200} value={text("lut_arn")} onChange={(e) => set("lut_arn", e.target.value)} /></Field>
          <Field label="Bank name"><Input maxLength={200} value={p.bank_name} onChange={(e) => set("bank_name", e.target.value)} /></Field>
          <Field label="Account number"><Input inputMode="numeric" maxLength={18} value={text("bank_account")} onChange={(e) => set("bank_account", e.target.value)} /></Field>
          <Field label="IFSC"><Input maxLength={11} value={text("bank_ifsc")} onChange={(e) => set("bank_ifsc", e.target.value)} /></Field>
          <Field label="Monthly revenue target ₹"><Input inputMode="decimal" value={text("monthly_revenue_target")} onChange={(e) => set("monthly_revenue_target", e.target.value)} /></Field>
          <Field label="GST filing">
            <select className={inputClass} value={p.gst_scheme} onChange={(e) => set("gst_scheme", e.target.value)}>
              <option value="monthly">Monthly</option>
              <option value="qrmp">Quarterly (QRMP)</option>
            </select>
          </Field>
        </div>
        <fieldset className="flex flex-wrap gap-4 text-sm">
          <legend className="mb-1 text-xs text-muted">Compliance calendar includes</legend>
          {(
            [
              ["tds_deductor", "TDS (deposit + returns)"],
              ["has_employees_pf", "PF / ESI"],
              ["professional_tax", "Professional tax"],
              ["advance_tax", "Advance tax"],
            ] as const
          ).map(([key, text]) => (
            <label key={key} className="flex items-center gap-1">
              <input type="checkbox" checked={p[key]} onChange={(e) => set(key, e.target.checked)} />
              {text}
            </label>
          ))}
        </fieldset>
        <ErrorText>{error}</ErrorText>
        {saved && <p className="text-sm text-success">Saved.</p>}
        <Button type="submit" className="self-start">Save settings</Button>
        <p className="text-xs text-muted">Business data stays in your account. GSTINs and bank details are never sent to the AI.</p>
      </form>
    </Card>
  );
}
