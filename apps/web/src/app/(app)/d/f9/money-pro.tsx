"use client";

import { type FormEvent, useState } from "react";

import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { api, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { label } from "./board";
import { inr } from "./money";
import { linePoints } from "./pro";
import { badge, copyText, type CashBalanceData, type ExpenseData, f9, indiaToday, message, statusTone } from "./types";

function PaymentForm({ invoiceId, onSaved }: { invoiceId: number; onSaved: () => void }) {
  const [receivedOn, setReceivedOn] = useState(indiaToday());
  const [amount, setAmount] = useState("");
  const [tds, setTds] = useState("");
  const [mode, setMode] = useState<"neft" | "upi" | "cheque" | "swift" | "cash" | "other">("neft");
  const [ref, setRef] = useState("");
  const [error, setError] = useState("");

  async function save(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await unwrap(
        api.POST("/api/d/f9/invoices/{invoice_id}/payments", {
          params: { path: { invoice_id: invoiceId } },
          body: { received_on: receivedOn, amount: amount || "0", tds_deducted: tds || "0", mode, ref },
        }),
      );
      onSaved();
    } catch (err) {
      setError(message(err, "Could not record the payment"));
    }
  }

  return (
    <form onSubmit={save} className="mt-2 grid gap-2 rounded-lg border border-border p-2 sm:grid-cols-5">
      <Field label="Received on"><Input type="date" required value={receivedOn} onChange={(e) => setReceivedOn(e.target.value)} /></Field>
      <Field label="Amount ₹"><Input inputMode="decimal" value={amount} onChange={(e) => setAmount(e.target.value)} /></Field>
      <Field label="TDS deducted ₹"><Input inputMode="decimal" value={tds} onChange={(e) => setTds(e.target.value)} /></Field>
      <Field label="Mode">
        <select className={inputClass} value={mode} onChange={(e) => setMode(e.target.value as typeof mode)}>
          {["neft", "upi", "cheque", "swift", "cash", "other"].map((m) => <option key={m} value={m}>{m.toUpperCase()}</option>)}
        </select>
      </Field>
      <Field label="Reference"><Input maxLength={200} value={ref} onChange={(e) => setRef(e.target.value)} /></Field>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" className="sm:col-span-5 sm:justify-self-start">Save payment</Button>
    </form>
  );
}

export function GstMonthCard() {
  const [month, setMonth] = useState(indiaToday().slice(0, 7));
  const g = useApi(() => unwrap(api.GET("/api/d/f9/gst/{month}", { params: { path: { month } } })), month);
  return (
    <Card title="GST month (GSTR-1 / 3B prep)" action={<Input aria-label="Month" type="month" className="w-40" value={month} onChange={(e) => e.target.value && setMonth(e.target.value)} />}>
      <ErrorText>{g.error}</ErrorText>
      {g.data && (
        <>
          <dl className="grid grid-cols-2 gap-1 text-sm tabular-nums sm:grid-cols-3">
            <dt className="text-muted">Invoices</dt><dd>{g.data.invoices}</dd>
            <dt className="text-muted">Taxable</dt><dd>{inr(g.data.taxable)}</dd>
            <dt className="text-muted">CGST</dt><dd>{inr(g.data.cgst)}</dd>
            <dt className="text-muted">SGST</dt><dd>{inr(g.data.sgst)}</dd>
            <dt className="text-muted">IGST</dt><dd>{inr(g.data.igst)}</dd>
            <dt className="text-muted">Zero-rated (LUT)</dt><dd>{inr(g.data.zero_rated)}</dd>
            <dt className="font-semibold">Total tax</dt><dd className="font-semibold">{inr(g.data.total_tax)}</dd>
          </dl>
          {g.data.old_style_invoices > 0 && <p className="mt-2 text-xs text-warning">{g.data.old_style_invoices} older invoice(s) have only a tax % and are not split.</p>}
          <p className="mt-2 text-xs text-muted">{g.data.notice}</p>
        </>
      )}
    </Card>
  );
}

export function ReceivablesPanel({ onChanged }: { onChanged: () => void }) {
  const r = useApi(() => unwrap(api.GET("/api/d/f9/receivables")));
  const [paying, setPaying] = useState<number | null>(null);
  const [reminder, setReminder] = useState<{ id: number; text: string; notice: string | null } | null>(null);
  const [error, setError] = useState("");
  const reload = () => {
    r.reload();
    onChanged();
  };

  async function draftReminder(id: number) {
    setError("");
    try {
      const d = await unwrap(api.POST("/api/d/f9/invoices/{invoice_id}/reminder", { params: { path: { invoice_id: id } } }));
      setReminder({ id, text: d.text, notice: d.notice ?? null });
    } catch (err) {
      setError(message(err, "Could not draft a reminder"));
    }
  }

  const data = r.data;
  return (
    <div className="flex flex-col gap-4">
      <Card title="Receivables">
        <ErrorText>{r.error || error}</ErrorText>
        {!data && <Spinner label="Loading receivables" />}
        {data && (
          <>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <Stat label="Owed to F9" value={inr(data.total)} hint={`As of ${data.as_of}`} />
              <Stat label="Overdue" value={inr(data.overdue)} />
              <Stat label="DSO" value={data.dso === null ? "—" : `${data.dso} days`} hint="Receivables ÷ last 90 days revenue × 90" />
            </div>
            <ul className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-5">
              {data.buckets.map((b) => (
                <li key={b.bucket} className="rounded-lg bg-background p-2 text-sm">
                  <span className={cx(badge, statusTone(b.bucket))}>{b.bucket === "current" ? "Not due" : `${b.bucket} days`}</span>
                  <div className="mt-1 tabular-nums">{inr(b.amount)}</div>
                  <div className="text-xs text-muted">{b.count} invoice(s)</div>
                </li>
              ))}
            </ul>
          </>
        )}
      </Card>
      {data && (
        <Card title="Who owes what">
          {data.invoices.length === 0 && <Empty>Nothing is owed. Well done.</Empty>}
          <ul className="flex flex-col divide-y divide-border">
            {data.invoices.map((i) => (
              <li key={i.invoice_id} className="py-3 text-sm">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-medium">{i.number}</span>
                  <span className="min-w-0 flex-1 truncate text-muted">{i.client_name}</span>
                  <span className="tabular-nums font-semibold">{inr(i.balance)}</span>
                </div>
                <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted">
                  <span className={cx(badge, statusTone(i.bucket))}>{i.days_overdue > 0 ? `${i.days_overdue} days overdue` : "Not due yet"}</span>
                  <span>due {i.due_on} · total {inr(i.total)} · settled {inr(i.settled)}</span>
                </div>
                <div className="mt-2 flex flex-wrap gap-2">
                  <Button variant="ghost" onClick={() => setPaying(paying === i.invoice_id ? null : i.invoice_id)}>Record payment</Button>
                  <Button variant="ghost" onClick={() => void draftReminder(i.invoice_id)}>Reminder draft</Button>
                  <a className="self-center text-accent" href={`/d/f9/print?id=${i.invoice_id}`}>Print view</a>
                </div>
                {paying === i.invoice_id && <PaymentForm invoiceId={i.invoice_id} onSaved={() => { setPaying(null); reload(); }} />}
                {reminder?.id === i.invoice_id && (
                  <div className="mt-2 rounded-lg border border-border p-2">
                    {reminder.notice && <p className="text-xs text-warning">{reminder.notice}</p>}
                    <pre className="text-xs whitespace-pre-wrap">{reminder.text}</pre>
                    <Button variant="ghost" className="mt-1" onClick={() => void copyText(reminder.text)}>Copy text</Button>
                    <p className="mt-1 text-xs text-muted">Draft only: nothing is sent. Emailing will come through Approvals.</p>
                  </div>
                )}
              </li>
            ))}
          </ul>
        </Card>
      )}
      <GstMonthCard />
    </div>
  );
}

export function CompliancePanel() {
  const c = useApi(() => unwrap(api.GET("/api/d/f9/compliance", { params: { query: { months: 3 } } })));
  const [error, setError] = useState("");

  async function markFiled(obligation: string, period: string, labelText: string) {
    const reference = window.prompt(`ARN / reference for ${labelText} ${period} (optional)`);
    if (reference === null) return;
    setError("");
    try {
      await f9.create({ kind: "filing", title: `${labelText} ${period}`, data: { obligation, period, filed_on: indiaToday(), reference: reference.trim() } });
      c.reload();
    } catch (err) {
      setError(message(err, "Could not mark it filed"));
    }
  }

  async function unfile(id: number) {
    try {
      await f9.remove(id);
      c.reload();
    } catch (err) {
      setError(message(err, "Could not undo"));
    }
  }

  return (
    <Card title="Compliance: next 90 days">
      <ErrorText>{c.error || error}</ErrorText>
      {!c.data && <Spinner label="Loading calendar" />}
      {c.data && (
        <>
          <ul className="flex flex-col divide-y divide-border">
            {c.data.rows.map((row) => (
              <li key={`${row.obligation}-${row.period}`} className="flex flex-wrap items-start gap-2 py-2 text-sm">
                <div className="min-w-0 flex-1">
                  <div className="font-medium">
                    {row.label} · {row.period}
                    {row.percent !== null && ` · ${row.percent}% cumulative`}
                  </div>
                  <div className="text-xs text-muted">
                    Due {row.due_on}
                    {row.status !== "filed" && ` (${row.days_left >= 0 ? `${row.days_left} days left` : `${-row.days_left} days late`})`}
                    {row.filed_on && ` · filed ${row.filed_on}${row.reference ? ` · ${row.reference}` : ""}`}
                    {" · "}
                    <a className="text-accent" href={row.portal} target="_blank" rel="noreferrer">portal</a>
                  </div>
                  {row.note && <div className="text-xs text-warning">{row.note}</div>}
                </div>
                <span className={cx(badge, statusTone(row.status))}>{label(row.status)}</span>
                {row.filing_id ? (
                  <Button variant="ghost" onClick={() => void unfile(row.filing_id!)}>Undo</Button>
                ) : (
                  <Button variant="ghost" onClick={() => void markFiled(row.obligation, row.period, row.label)}>Mark filed</Button>
                )}
              </li>
            ))}
          </ul>
          <p className="mt-2 text-xs text-muted">{c.data.notice} Rules checked {c.data.rules_verified_on}. Turn TDS, PF/ESI and professional tax on in Settings.</p>
        </>
      )}
    </Card>
  );
}

const FREQUENCIES = ["once", "weekly", "monthly", "quarterly", "yearly"];
const CATEGORIES = ["salary", "rent", "software", "freelancer", "tax", "other"];

export function CashPanel() {
  const [includeDeals, setIncludeDeals] = useState(false);
  const flow = useApi(
    () => unwrap(api.GET("/api/d/f9/cashflow", { params: { query: { weeks: 13, include_deals: includeDeals } } })),
    String(includeDeals),
  );
  const expenses = useApi(() => f9.list<ExpenseData>({ kind: "expense" }));
  const [balance, setBalance] = useState("");
  const [exp, setExp] = useState({ vendor: "", category: "salary", amount: "", frequency: "monthly", next_on: indiaToday() });
  const [error, setError] = useState("");
  const reload = () => {
    flow.reload();
    expenses.reload();
  };

  async function saveBalance(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await f9.create<CashBalanceData>({ kind: "cash_balance", title: `Bank balance ${indiaToday()}`, data: { as_of: indiaToday(), amount: balance } });
      setBalance("");
      reload();
    } catch (err) {
      setError(message(err, "Could not save the balance"));
    }
  }

  async function saveExpense(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      const { vendor, ...rest } = exp;
      await f9.create({ kind: "expense", title: vendor || label(exp.category), data: { ...rest, vendor } });
      setExp({ ...exp, vendor: "", amount: "" });
      reload();
    } catch (err) {
      setError(message(err, "Could not save the expense"));
    }
  }

  async function removeExpense(id: number) {
    await f9.remove(id).catch(() => undefined);
    reload();
  }

  const f = flow.data;
  return (
    <div className="flex flex-col gap-4">
      <Card title="13-week cash flow (estimate)">
        <ErrorText>{flow.error || error}</ErrorText>
        {!f && <Spinner label="Loading forecast" />}
        {f && (
          <>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <Stat label="Opening balance" value={inr(f.opening_balance)} hint={f.balance_as_of ? `as of ${f.balance_as_of}` : "Add today's bank balance"} />
              <Stat label="Runway" value={f.runway_weeks === null ? "13+ weeks" : `Week ${f.runway_weeks}`} hint="First week below zero" />
              <Stat label="Monthly burn" value={inr(f.monthly_burn)} />
            </div>
            <svg viewBox="0 0 300 80" className="mt-3 h-20 w-full text-accent" role="img" aria-label="Closing balance by week">
              <polyline fill="none" stroke="currentColor" strokeWidth="2" points={linePoints(f.weeks.map((w) => Number(w.closing)), 300, 76)} />
            </svg>
            <label className="mt-2 flex items-center gap-2 text-sm">
              <input type="checkbox" checked={includeDeals} onChange={(e) => setIncludeDeals(e.target.checked)} />
              Include open deals × probability
            </label>
            <div className="mt-2 overflow-x-auto">
              <table className="w-full text-xs tabular-nums sm:text-sm">
                <thead className="text-muted">
                  <tr><th className="p-1 text-left font-normal">Week of</th><th className="p-1 text-right font-normal">In</th><th className="p-1 text-right font-normal">Out</th><th className="p-1 text-right font-normal">Closing</th></tr>
                </thead>
                <tbody>
                  {f.weeks.map((w) => (
                    <tr key={w.week_start} className={cx("border-t border-border", Number(w.closing) < 0 && "text-danger")}>
                      <td className="p-1">{w.week_start.slice(5)}</td>
                      <td className="p-1 text-right">{inr(w.receipts)}</td>
                      <td className="p-1 text-right">{inr(w.payments)}</td>
                      <td className="p-1 text-right font-medium">{inr(w.closing)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {Number(f.excluded_old_receivables) > 0 && <p className="mt-2 text-xs text-muted">{inr(f.excluded_old_receivables)} overdue for more than 90 days is left out.</p>}
          </>
        )}
        <form onSubmit={saveBalance} className="mt-3 flex gap-2">
          <Input aria-label="Today's bank balance" required inputMode="decimal" placeholder="Today's bank balance ₹" value={balance} onChange={(e) => setBalance(e.target.value)} />
          <Button type="submit">Save</Button>
        </form>
      </Card>
      <Card title="Expenses and recurring costs">
        <form onSubmit={saveExpense} className="grid gap-2 sm:grid-cols-6">
          <Input aria-label="Vendor" placeholder="Vendor / name" value={exp.vendor} onChange={(e) => setExp({ ...exp, vendor: e.target.value })} className="sm:col-span-2" />
          <select aria-label="Category" className={inputClass} value={exp.category} onChange={(e) => setExp({ ...exp, category: e.target.value })}>
            {CATEGORIES.map((c) => <option key={c} value={c}>{label(c)}</option>)}
          </select>
          <Input aria-label="Amount" required inputMode="decimal" placeholder="Amount ₹" value={exp.amount} onChange={(e) => setExp({ ...exp, amount: e.target.value })} />
          <select aria-label="Frequency" className={inputClass} value={exp.frequency} onChange={(e) => setExp({ ...exp, frequency: e.target.value })}>
            {FREQUENCIES.map((c) => <option key={c} value={c}>{label(c)}</option>)}
          </select>
          <Input aria-label="Next payment on" type="date" required value={exp.next_on} onChange={(e) => setExp({ ...exp, next_on: e.target.value })} />
          <Button type="submit" className="sm:col-span-6 sm:justify-self-start">Add expense</Button>
        </form>
        {expenses.data?.length === 0 && <Empty>No expenses yet.</Empty>}
        <ul className="mt-2 flex flex-col divide-y divide-border text-sm">
          {expenses.data?.map((e) => (
            <li key={e.id} className="flex items-center gap-2 py-2">
              <span className="min-w-0 flex-1 truncate">{e.title} · {label(e.data.frequency)} · next {e.data.next_on}</span>
              <span className="tabular-nums">{inr(e.data.amount)}</span>
              <Button variant="danger" className="px-2" aria-label={`Delete ${e.title}`} onClick={() => void removeExpense(e.id)}>✕</Button>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
