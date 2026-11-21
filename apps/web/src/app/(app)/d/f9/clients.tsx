"use client";

import { type FormEvent, useState } from "react";

import { Button, Card, Empty, ErrorText, Field, Input } from "@/components/ui";

import { isValidGstin } from "./pro";
import { type ClientData, type ClientItem, f9, message } from "./types";

function ClientForm({
  initial,
  onSaved,
  onCancel,
}: {
  initial?: ClientItem;
  onSaved: () => void;
  onCancel?: () => void;
}) {
  const [name, setName] = useState(initial?.title ?? "");
  const [contact, setContact] = useState(initial?.data.contact_name ?? "");
  const [email, setEmail] = useState(initial?.data.email ?? "");
  const [phone, setPhone] = useState(initial?.data.phone ?? "");
  const [gstin, setGstin] = useState(initial?.data.gstin ?? "");
  const [address, setAddress] = useState(initial?.data.address ?? "");
  const [pincode, setPincode] = useState(initial?.data.pincode ?? "");
  const [terms, setTerms] = useState(String(initial?.data.payment_terms_days ?? 15));
  const [tds, setTds] = useState(initial?.data.tds_percent ?? "0");
  const [country, setCountry] = useState(initial?.data.country ?? "IN");
  const gstinProblem = gstin.trim() && !isValidGstin(gstin) ? "GSTIN check character does not match" : "";
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const cleanGstin = gstin.trim().toUpperCase() || null;
    const data: ClientData = {
      contact_name: contact,
      email: email.trim() || null,
      phone: phone.trim() || null,
      gstin: cleanGstin,
      state_code: cleanGstin ? cleanGstin.slice(0, 2) : (initial?.data.state_code ?? null),
      address: address.trim(),
      pincode: pincode.trim() || null,
      payment_terms_days: Number(terms),
      tds_percent: tds || "0",
      country: country.trim().toUpperCase() || "IN",
    };
    try {
      if (initial) await f9.update<ClientData>(initial.id, { title: name, data });
      else {
        await f9.create<ClientData>({ kind: "client", title: name, data });
        setName("");
        setContact("");
        setEmail("");
        setPhone("");
        setGstin("");
        setAddress("");
        setPincode("");
      }
      onSaved();
    } catch (err) {
      setError(message(err, "Could not save the client"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="flex flex-col gap-3">
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Business name">
          <Input required maxLength={300} value={name} onChange={(e) => setName(e.target.value)} placeholder="Acme Traders" />
        </Field>
        <Field label="Contact person">
          <Input required maxLength={200} value={contact} onChange={(e) => setContact(e.target.value)} />
        </Field>
        <Field label="Email (optional)">
          <Input type="email" maxLength={254} value={email} onChange={(e) => setEmail(e.target.value)} />
        </Field>
        <Field label="Phone (optional)">
          <Input type="tel" maxLength={30} value={phone} onChange={(e) => setPhone(e.target.value)} />
        </Field>
        <Field label="GSTIN (optional)">
          <Input maxLength={15} value={gstin} onChange={(e) => setGstin(e.target.value)} placeholder="37ABCDE1234F1Z5" />
        </Field>
        <Field label="Country code">
          <Input maxLength={2} value={country} onChange={(e) => setCountry(e.target.value)} />
        </Field>
        <Field label="Billing address">
          <Input maxLength={500} value={address} onChange={(e) => setAddress(e.target.value)} />
        </Field>
        <Field label="PIN code">
          <Input inputMode="numeric" maxLength={6} value={pincode} onChange={(e) => setPincode(e.target.value)} />
        </Field>
        <Field label="Payment terms (days)">
          <Input inputMode="numeric" value={terms} onChange={(e) => setTerms(e.target.value)} />
        </Field>
        <Field label="TDS the client deducts %">
          <Input inputMode="decimal" value={tds} onChange={(e) => setTds(e.target.value)} />
        </Field>
      </div>
      {gstinProblem && <p className="text-xs text-warning">{gstinProblem}</p>}
      <ErrorText>{error}</ErrorText>
      <div className="flex gap-2">
        <Button type="submit" disabled={busy || !!gstinProblem} className="flex-1 sm:flex-none">
          {busy ? "Saving…" : initial ? "Save changes" : "Add client"}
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

export function ClientsPanel({
  clients,
  projectCount,
  onChanged,
}: {
  clients: ClientItem[];
  projectCount: (clientId: number) => number;
  onChanged: () => void;
}) {
  const [editing, setEditing] = useState<number | null>(null);
  const [error, setError] = useState("");

  async function remove(client: ClientItem) {
    if (!window.confirm(`Delete client "${client.title}"?`)) return;
    setError("");
    try {
      await f9.remove(client.id);
      onChanged();
    } catch (err) {
      setError(message(err, "Could not delete the client"));
    }
  }

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_22rem]">
      <Card title={`Clients (${clients.length})`}>
        <ErrorText>{error}</ErrorText>
        {clients.length === 0 && <Empty>No clients yet. Add your first one.</Empty>}
        <ul className="flex flex-col divide-y divide-border">
          {clients.map((c) =>
            editing === c.id ? (
              <li key={c.id} className="py-3">
                <ClientForm
                  initial={c}
                  onCancel={() => setEditing(null)}
                  onSaved={() => {
                    setEditing(null);
                    onChanged();
                  }}
                />
              </li>
            ) : (
              <li key={c.id} className="flex items-start gap-3 py-3">
                <div className="min-w-0 flex-1">
                  <div className="font-medium break-words">{c.title}</div>
                  <div className="mt-0.5 text-sm break-words text-muted">
                    {c.data.contact_name}
                    {c.data.email && (
                      <>
                        {" · "}
                        <a className="text-accent" href={`mailto:${c.data.email}`}>
                          {c.data.email}
                        </a>
                      </>
                    )}
                    {c.data.phone && ` · ${c.data.phone}`}
                  </div>
                  <div className="mt-0.5 text-xs text-muted">
                    {projectCount(c.id)} project(s) · {c.data.gstin ? `GSTIN ${c.data.gstin}` : "No GSTIN"} · {c.data.payment_terms_days ?? 15}-day terms
                  </div>
                </div>
                <div className="flex shrink-0 flex-col items-end gap-1">
                  <Button variant="ghost" onClick={() => setEditing(c.id)} aria-label={`Edit ${c.title}`}>
                    Edit
                  </Button>
                  <Button variant="danger" onClick={() => void remove(c)} aria-label={`Delete ${c.title}`}>
                    Delete
                  </Button>
                </div>
              </li>
            ),
          )}
        </ul>
      </Card>
      <Card title="Add a client" className="self-start">
        <ClientForm onSaved={onChanged} />
      </Card>
    </div>
  );
}
