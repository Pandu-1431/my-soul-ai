"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";

import { PageHeader } from "@/components/app-shell";
import { Button, Card, ErrorText, Spinner } from "@/components/ui";
import { api, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { inr } from "../money";

function PrintView() {
  const id = Number(useSearchParams().get("id"));
  const inv = useApi(
    () => unwrap(api.GET("/api/d/f9/invoices/{invoice_id}/print", { params: { path: { invoice_id: id } } })),
    String(id),
  );
  const p = inv.data;
  if (!id) return <ErrorText>No invoice chosen.</ErrorText>;
  return (
    <Card>
      <ErrorText>{inv.error}</ErrorText>
      {!p && !inv.error && <Spinner label="Loading invoice" />}
      {p && (
        <article className="flex flex-col gap-3 text-sm">
          <header className="flex flex-wrap justify-between gap-2">
            <div>
              <h2 className="text-lg font-semibold">Tax invoice</h2>
              <p>No. {p.number} · Date {p.issued_on} · Due {p.due_on}</p>
            </div>
            <Button variant="ghost" className="print:hidden" onClick={() => window.print()}>Print</Button>
          </header>
          <div className="grid gap-3 sm:grid-cols-2">
            {([["Supplier", p.supplier], ["Recipient", p.recipient]] as const).map(([title, party]) => (
              <div key={title} className="rounded-lg border border-border p-2">
                <div className="text-xs text-muted">{title}</div>
                <div className="font-medium">{party.name}</div>
                {party.address && <div>{party.address}</div>}
                <div>GSTIN: {party.gstin ?? "Unregistered"}</div>
                {party.state && <div>State: {party.state} ({party.state_code})</div>}
              </div>
            ))}
          </div>
          <p>Place of supply: {p.place_of_supply} · SAC {p.sac} · Reverse charge: {p.reverse_charge ? "Yes" : "No"}</p>
          <table className="w-full table-fixed tabular-nums">
            <thead className="text-xs text-muted">
              <tr><th className="w-1/2 p-1 text-left font-normal">Description</th><th className="p-1 text-right font-normal">Qty × Rate</th><th className="p-1 text-right font-normal">Amount</th></tr>
            </thead>
            <tbody>
              {p.lines.map((l, i) => (
                <tr key={i} className="border-t border-border">
                  <td className="p-1 break-words">{l.description}</td>
                  <td className="p-1 text-right text-xs">{l.quantity} × {l.rate}</td>
                  <td className="p-1 text-right">{l.amount}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <dl className="ml-auto grid w-full max-w-xs grid-cols-2 gap-1 tabular-nums">
            <dt className="text-muted">Taxable value</dt><dd className="text-right">{p.taxable}</dd>
            {p.gst_rate !== null && Number(p.cgst) > 0 && (<><dt className="text-muted">CGST {p.gst_rate / 2}%</dt><dd className="text-right">{p.cgst}</dd><dt className="text-muted">SGST {p.gst_rate / 2}%</dt><dd className="text-right">{p.sgst}</dd></>)}
            {Number(p.igst) > 0 && (<><dt className="text-muted">IGST {p.gst_rate}%</dt><dd className="text-right">{p.igst}</dd></>)}
            {p.gst_rate === null && (<><dt className="text-muted">Tax</dt><dd className="text-right">{p.tax}</dd></>)}
            <dt className="font-semibold">Total ({p.currency})</dt><dd className="text-right font-semibold">{p.total}</dd>
            {p.currency !== "INR" && (<><dt className="text-muted">In ₹ @ {p.fx_rate}</dt><dd className="text-right">{inr(p.total_inr)}</dd></>)}
          </dl>
          <p>Amount in words: {p.amount_in_words}</p>
          {p.lut_note && <p>{p.lut_note}</p>}
          {p.bank && <p>Bank: {p.bank}</p>}
          <p className="mt-6">Authorised signatory: ____________________</p>
          <p className="text-xs text-muted print:hidden">{p.notice}</p>
        </article>
      )}
    </Card>
  );
}

export default function F9PrintPage() {
  return (
    <>
      <PageHeader title="Invoice print view" subtitle="Rule 46 tax-invoice fields, ready to print or save as PDF." />
      <div className="px-4 pb-8 md:px-8">
        <Suspense fallback={<Spinner label="Loading" />}>
          <PrintView />
        </Suspense>
      </div>
    </>
  );
}
