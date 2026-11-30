"use client";

import { type FormEvent, useState } from "react";

import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner } from "@/components/ui";
import { api, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { type InvoiceStatus, label } from "./board";
import { inr } from "./money";
import { liveTotals, nextFyInvoiceNumber, resolveSupply, type Supply } from "./pro";
import {
  badge,
  type ClientItem,
  f9,
  indiaToday,
  type InvoiceData,
  type InvoiceItem,
  type LineData,
  message,
  statusTone,
} from "./types";

const EMPTY_LINE: LineData = { description: "", quantity: "1", rate: "" };

const GST_RATES = [0, 5, 12, 18, 28];

function InvoiceEditor({
  clients,
  invoices,
  initial,
  onSaved,
  onCancel,
  prefix,
  supplierState,
}: {
  clients: ClientItem[];
  invoices: InvoiceItem[];
  initial?: InvoiceItem;
  prefix: string;
  supplierState: string;
  onSaved: (id: number) => void;
  onCancel: () => void;
}) {
  const today = indiaToday();
  const [clientId, setClientId] = useState(initial ? String(initial.data.client_id) : "");
  const [number, setNumber] = useState(
    initial?.data.number ?? nextFyInvoiceNumber(prefix, invoices.map((i) => i.data.number), today),
  );
  const legacy = initial !== undefined && (initial.data.gst_rate ?? null) === null;
  const [gstRate, setGstRate] = useState<number | null>(legacy ? null : (initial?.data.gst_rate ?? 18));
  const [supplyChoice, setSupplyChoice] = useState<Supply | "">(initial?.data.supply_type ?? "");
  const [dueOn, setDueOn] = useState(initial?.data.due_on ?? "");
  const [currency, setCurrency] = useState(initial?.data.currency ?? "INR");
  const [fxRate, setFxRate] = useState(initial?.data.fx_rate ?? "");
  const [issuedOn, setIssuedOn] = useState(initial?.data.issued_on ?? today);
  const [tax, setTax] = useState(initial?.data.tax_percent ?? "18");
  const [lines, setLines] = useState<LineData[]>(initial?.data.items.length ? initial.data.items : [{ ...EMPTY_LINE }]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const client = clients.find((c) => String(c.id) === clientId);
  const supply = resolveSupply(supplyChoice || null, client?.data.country ?? "IN", client?.data.state_code ?? null, supplierState);
  const totals = liveTotals(lines, tax, gstRate, supply);

  function setLine(index: number, change: Partial<LineData>) {
    setLines((current) => current.map((line, i) => (i === index ? { ...line, ...change } : line)));
  }

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const data = {
      client_id: Number(clientId),
      number,
      issued_on: issuedOn,
      tax_percent: gstRate === null ? tax : "0",
      gst_rate: gstRate,
      supply_type: supplyChoice || null,
      due_on: dueOn || null,
      currency,
      fx_rate: currency === "INR" ? null : fxRate || null,
      items: lines.map((l) => ({ ...l, description: l.description.trim() })),
    };
    try {
      const title = `Invoice ${number}`;
      const saved = initial
        ? await f9.update<Partial<InvoiceData>>(initial.id, { title, data })
        : await f9.create<Partial<InvoiceData>>({ kind: "invoice", title, data });
      onSaved(saved.id);
    } catch (err) {
      setError(message(err, "Could not save the invoice"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="flex flex-col gap-4">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Field label="Client">
          <select required className={inputClass} value={clientId} onChange={(e) => setClientId(e.target.value)}>
            <option value="">Choose…</option>
            {clients.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Invoice number">
          <Input required maxLength={40} value={number} onChange={(e) => setNumber(e.target.value)} />
        </Field>
        <Field label="Issued on">
          <Input required type="date" value={issuedOn} onChange={(e) => setIssuedOn(e.target.value)} />
        </Field>
        {gstRate === null ? (
          <Field label="Tax % (older invoice, 0–28)">
            <Input required inputMode="decimal" value={tax} onChange={(e) => setTax(e.target.value)} />
          </Field>
        ) : (
          <Field label="GST rate">
            <select className={inputClass} value={gstRate} onChange={(e) => setGstRate(Number(e.target.value))}>
              {GST_RATES.map((r) => (
                <option key={r} value={r}>{r}%</option>
              ))}
            </select>
          </Field>
        )}
        <Field label="Supply">
          <select className={inputClass} value={supplyChoice} onChange={(e) => setSupplyChoice(e.target.value as Supply | "")}>
            <option value="">Automatic ({label(supply)})</option>
            <option value="intra">Intra-state (CGST + SGST)</option>
            <option value="inter">Inter-state (IGST)</option>
            <option value="export_lut">Export under LUT (0%)</option>
          </select>
        </Field>
        <Field label="Due on (blank = client terms)">
          <Input type="date" value={dueOn} onChange={(e) => setDueOn(e.target.value)} />
        </Field>
        <Field label="Currency">
          <select className={inputClass} value={currency} onChange={(e) => setCurrency(e.target.value)}>
            {["INR", "USD", "EUR", "GBP", "AUD", "CAD", "SGD", "AED"].map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </Field>
        {currency !== "INR" && (
          <Field label={`₹ per ${currency} (locked at issue)`}>
            <Input required inputMode="decimal" value={fxRate} onChange={(e) => setFxRate(e.target.value)} />
          </Field>
        )}
      </div>

      <div>
        <div className="mb-2 text-sm text-muted">Line items</div>
        <div className="hidden grid-cols-[1fr_6rem_8rem_8rem_2.5rem] gap-2 px-1 text-xs text-muted md:grid">
          <span>Description</span>
          <span>Qty</span>
          <span>Rate ₹</span>
          <span className="text-right">Amount</span>
          <span />
        </div>
        <ul className="flex flex-col gap-3 md:gap-2">
          {lines.map((line, index) => (
            <li
              key={index}
              className="grid grid-cols-2 gap-2 rounded-lg border border-border p-2 md:grid-cols-[1fr_6rem_8rem_8rem_2.5rem] md:items-center md:border-0 md:p-0"
            >
              <Input
                aria-label={`Line ${index + 1} description`}
                className="col-span-2 md:col-span-1"
                required
                maxLength={500}
                placeholder="Description"
                value={line.description}
                onChange={(e) => setLine(index, { description: e.target.value })}
              />
              <Input
                aria-label={`Line ${index + 1} quantity`}
                inputMode="decimal"
                required
                placeholder="Qty"
                value={line.quantity}
                onChange={(e) => setLine(index, { quantity: e.target.value })}
              />
              <Input
                aria-label={`Line ${index + 1} rate`}
                inputMode="decimal"
                required
                placeholder="Rate ₹"
                value={line.rate}
                onChange={(e) => setLine(index, { rate: e.target.value })}
              />
              <div
                className={cx(
                  "self-center text-sm tabular-nums md:text-right",
                  totals.lines[index] === null && "text-danger",
                )}
              >
                {totals.lines[index] === null ? "Check qty/rate" : inr(totals.lines[index])}
              </div>
              <Button
                type="button"
                variant="danger"
                className="justify-self-end px-2"
                onClick={() => setLines((current) => current.filter((_, i) => i !== index))}
                aria-label={`Remove line ${index + 1}`}
              >
                ✕
              </Button>
            </li>
          ))}
        </ul>
        <Button type="button" variant="ghost" className="mt-2" onClick={() => setLines((c) => [...c, { ...EMPTY_LINE }])}>
          + Add line
        </Button>
        <p className="mt-1 text-xs text-muted">Quantity up to 3 decimals and above 0; rate up to 2 decimals.</p>
      </div>

      <dl className="ml-auto grid w-full max-w-xs grid-cols-2 gap-1 text-sm tabular-nums">
        <dt className="text-muted">Subtotal</dt>
        <dd className="text-right">{inr(totals.subtotal)}</dd>
        {gstRate === null ? (
          <>
            <dt className="text-muted">Tax ({tax || 0}%)</dt>
            <dd className="text-right">{inr(totals.tax)}</dd>
          </>
        ) : supply === "intra" ? (
          <>
            <dt className="text-muted">CGST {gstRate / 2}%</dt>
            <dd className="text-right">{inr(totals.cgst)}</dd>
            <dt className="text-muted">SGST {gstRate / 2}%</dt>
            <dd className="text-right">{inr(totals.sgst)}</dd>
          </>
        ) : (
          <>
            <dt className="text-muted">{supply === "inter" ? `IGST ${gstRate}%` : "IGST (LUT)"}</dt>
            <dd className="text-right">{inr(totals.igst)}</dd>
          </>
        )}
        <dt className="font-semibold">Total{currency !== "INR" && ` (${currency})`}</dt>
        <dd className="text-right font-semibold">{currency === "INR" ? inr(totals.total) : totals.total}</dd>
      </dl>
      {!totals.valid && <p className="text-right text-xs text-warning">Fix the highlighted values before saving.</p>}

      <ErrorText>{error}</ErrorText>
      <div className="flex gap-2">
        <Button type="submit" disabled={busy || !totals.valid} className="flex-1 sm:flex-none">
          {busy ? "Saving…" : initial ? "Save invoice" : "Create invoice"}
        </Button>
        <Button type="button" variant="ghost" onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

function InvoiceDetail({
  invoice,
  clientName,
  onEdit,
  onChanged,
}: {
  invoice: InvoiceItem;
  clientName: string;
  onEdit: () => void;
  onChanged: () => void;
}) {
  const totals = useApi(
    () => unwrap(api.GET("/api/d/f9/invoices/{invoice_id}/totals", { params: { path: { invoice_id: invoice.id } } })),
    `${invoice.id}|${invoice.updated_at}`,
  );
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const status = invoice.data.invoice_status;

  async function setStatus(next: InvoiceStatus) {
    setBusy(true);
    setError("");
    try {
      await f9.update<Partial<InvoiceData>>(invoice.id, { data: { invoice_status: next } });
      onChanged();
    } catch (err) {
      setError(message(err, "Could not change the status"));
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (!window.confirm(`Delete invoice ${invoice.data.number}?`)) return;
    try {
      await f9.remove(invoice.id);
      onChanged();
    } catch (err) {
      setError(message(err, "Could not delete the invoice"));
    }
  }

  return (
    <Card
      title={`Invoice ${invoice.data.number}`}
      action={<span className={cx(badge, statusTone(status))}>{label(status)}</span>}
    >
      <p className="text-sm text-muted">
        {clientName} · issued {invoice.data.issued_on}
        {invoice.data.paid_on && ` · paid ${invoice.data.paid_on}`}
      </p>
      <ErrorText>{totals.error}</ErrorText>
      {totals.loading && !totals.data && <Spinner label="Calculating" />}
      {totals.data && (
        <div className="mt-3 overflow-hidden rounded-lg border border-border">
          <table className="w-full table-fixed text-sm tabular-nums">
            <thead className="bg-background text-xs text-muted">
              <tr>
                <th className="w-1/2 p-2 text-left font-normal">Item</th>
                <th className="p-2 text-right font-normal">Qty × Rate</th>
                <th className="p-2 text-right font-normal">Amount</th>
              </tr>
            </thead>
            <tbody>
              {totals.data.lines.length === 0 && (
                <tr>
                  <td colSpan={3} className="p-3 text-center text-muted">
                    No line items
                  </td>
                </tr>
              )}
              {totals.data.lines.map((line, i) => (
                <tr key={i} className="border-t border-border">
                  <td className="p-2 break-words">{line.description}</td>
                  <td className="p-2 text-right text-xs text-muted">
                    {line.quantity} × {inr(line.rate)}
                  </td>
                  <td className="p-2 text-right">{inr(line.amount)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <dl className="grid grid-cols-2 gap-1 border-t border-border p-2 text-sm tabular-nums">
            <dt className="text-muted">Subtotal</dt>
            <dd className="text-right">{inr(totals.data.subtotal)}</dd>
            {totals.data.gst_rate === null || totals.data.gst_rate === undefined ? (
              <>
                <dt className="text-muted">Tax ({totals.data.tax_percent}%)</dt>
                <dd className="text-right">{inr(totals.data.tax)}</dd>
              </>
            ) : (
              <>
                <dt className="text-muted">CGST + SGST</dt>
                <dd className="text-right">{inr(totals.data.cgst)} + {inr(totals.data.sgst)}</dd>
                <dt className="text-muted">IGST ({label(totals.data.supply_type ?? "")})</dt>
                <dd className="text-right">{inr(totals.data.igst)}</dd>
              </>
            )}
            <dt className="font-semibold">Total</dt>
            <dd className="text-right font-semibold">{inr(totals.data.total)}</dd>
            {totals.data.invoice_status !== "draft" && (
              <>
                <dt className="text-muted">Due {totals.data.due_on}</dt>
                <dd className="text-right">balance {inr(totals.data.balance)}</dd>
              </>
            )}
          </dl>
        </div>
      )}
      <ErrorText>{error}</ErrorText>
      <div className="mt-3 flex flex-wrap gap-2">
        {status === "draft" && (
          <Button disabled={busy} onClick={() => void setStatus("sent")}>
            Mark as sent
          </Button>
        )}
        {status !== "paid" && (
          <Button variant={status === "draft" ? "ghost" : "primary"} disabled={busy} onClick={() => void setStatus("paid")}>
            Mark as paid
          </Button>
        )}
        {status !== "draft" && (
          <Button variant="ghost" disabled={busy} onClick={() => void setStatus("draft")}>
            Back to draft
          </Button>
        )}
        <Button variant="ghost" onClick={onEdit}>
          Edit
        </Button>
        <a className="self-center px-2 text-sm text-accent" href={`/d/f9/print?id=${invoice.id}`}>
          Print view
        </a>
        <Button variant="danger" onClick={() => void remove()}>
          Delete
        </Button>
      </div>
      <p className="mt-3 rounded-lg bg-background p-2 text-xs text-muted">
        Record payments and draft reminders in the Receivables tab. “Mark as sent” only records the status. No email is sent to the client: emailing invoices will come
        later through Approvals, where you confirm every message before it goes out.
      </p>
    </Card>
  );
}

function rowTotal(i: InvoiceItem, clients: ClientItem[], supplierState: string): string {
  const c = clients.find((x) => x.id === i.data.client_id);
  const supply = resolveSupply(i.data.supply_type ?? null, c?.data.country ?? "IN", c?.data.state_code ?? null, supplierState);
  return liveTotals(i.data.items, i.data.tax_percent, i.data.gst_rate ?? null, supply).total;
}

export function InvoicesPanel({
  invoices,
  clients,
  onChanged,
  prefix = "F9",
  supplierState = "37",
}: {
  invoices: InvoiceItem[];
  clients: ClientItem[];
  onChanged: () => void;
  prefix?: string;
  supplierState?: string;
}) {
  const [mode, setMode] = useState<"view" | "new" | "edit">("view");
  const [selected, setSelected] = useState<number | null>(null);
  const [filter, setFilter] = useState<InvoiceStatus | "">("");
  const clientName = (id: number) => clients.find((c) => c.id === id)?.title ?? "Unknown client";
  const shown = invoices.filter((i) => !filter || i.data.invoice_status === filter);
  const current = invoices.find((i) => i.id === selected) ?? shown[0];

  if (clients.length === 0) {
    return (
      <Card>
        <Empty>Add a client first; every invoice is billed to one.</Empty>
      </Card>
    );
  }

  if (mode !== "view") {
    return (
      <Card title={mode === "new" ? "New invoice" : `Edit invoice ${current?.data.number ?? ""}`}>
        <InvoiceEditor
          key={mode === "edit" ? current?.id : "new"}
          clients={clients}
          invoices={invoices}
          initial={mode === "edit" ? current : undefined}
          prefix={prefix}
          supplierState={supplierState}
          onCancel={() => setMode("view")}
          onSaved={(id) => {
            setSelected(id);
            setMode("view");
            onChanged();
          }}
        />
      </Card>
    );
  }

  return (
    <div className="grid gap-4 lg:grid-cols-[22rem_1fr]">
      <Card
        title={`Invoices (${invoices.length})`}
        action={
          <Button className="px-2 py-1" onClick={() => setMode("new")}>
            + New
          </Button>
        }
      >
        <select
          aria-label="Filter invoices by status"
          className={cx(inputClass, "mb-2")}
          value={filter}
          onChange={(e) => setFilter(e.target.value as InvoiceStatus | "")}
        >
          <option value="">All statuses</option>
          <option value="draft">Draft</option>
          <option value="sent">Sent (unpaid)</option>
          <option value="paid">Paid</option>
        </select>
        {shown.length === 0 && <Empty>{invoices.length ? "No invoices with this status." : "No invoices yet."}</Empty>}
        <ul className="flex flex-col gap-1">
          {shown.map((i) => (
            <li key={i.id}>
              <button
                type="button"
                onClick={() => setSelected(i.id)}
                aria-current={current?.id === i.id}
                className={cx(
                  "w-full rounded-lg px-3 py-2 text-left text-sm hover:bg-background",
                  current?.id === i.id && "bg-accent-soft",
                )}
              >
                <div className="flex items-center gap-2">
                  <span className="min-w-0 flex-1 truncate font-medium">{i.data.number}</span>
                  <span className="tabular-nums">{inr(rowTotal(i, clients, supplierState))}</span>
                </div>
                <div className="flex items-center gap-2 text-xs text-muted">
                  <span className="min-w-0 flex-1 truncate">
                    {clientName(i.data.client_id)} · {i.data.issued_on}
                  </span>
                  <span className={cx(badge, statusTone(i.data.invoice_status))}>{label(i.data.invoice_status)}</span>
                </div>
              </button>
            </li>
          ))}
        </ul>
      </Card>
      {current ? (
        <InvoiceDetail
          key={current.id}
          invoice={current}
          clientName={clientName(current.data.client_id)}
          onEdit={() => setMode("edit")}
          onChanged={onChanged}
        />
      ) : (
        <Card>
          <Empty>Create an invoice to see its totals here.</Empty>
        </Card>
      )}
    </div>
  );
}
