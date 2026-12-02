"use client";

import { useState } from "react";

import { Button, Card, ErrorText, Field, Input, inputClass } from "@/components/ui";
import { api, unwrap } from "@/lib/api";
import { toUtcIso } from "@/lib/command";

type Kind = "email" | "event" | "document";

const LABEL: Record<Kind, string> = { email: "Email", event: "Calendar event", document: "Document" };

/** Proposes an external action. Nothing happens until it is approved in the inbox above. */
export function Compose({ onProposed }: { onProposed: () => void }) {
  const [kind, setKind] = useState<Kind>("email");
  const [to, setTo] = useState("");
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [title, setTitle] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [notes, setNotes] = useState("");
  const [name, setName] = useState("");
  const [content, setContent] = useState("");
  const [error, setError] = useState("");
  const [sent, setSent] = useState(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setError("");
    setSent(false);
    const request =
      kind === "email"
        ? {
            action_type: "email.send",
            payload: { to: to.split(/[,\n]/).map((a) => a.trim()).filter(Boolean), subject, body },
          }
        : kind === "event"
          ? { action_type: "calendar.event.create", payload: { title, start: toUtcIso(start), end: toUtcIso(end), notes } }
          : { action_type: "document.save", payload: { name, content } };
    try {
      await unwrap(api.POST("/api/approvals", { body: request }));
      setSent(true);
      onProposed();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not propose that");
    }
  }

  return (
    <Card title="Propose an action" className="self-start">
      <form onSubmit={(e) => void submit(e)} className="flex flex-col gap-3">
        <div className="flex gap-1.5">
          {(Object.keys(LABEL) as Kind[]).map((k) => (
            <button
              type="button"
              key={k}
              aria-pressed={kind === k}
              onClick={() => setKind(k)}
              className={`rounded-full border px-2.5 py-1 text-xs ${kind === k ? "border-accent bg-accent-soft text-accent" : "border-border text-muted"}`}
            >
              {LABEL[k]}
            </button>
          ))}
        </div>
        {kind === "email" && (
          <>
            <Field label="To (comma separated, up to 5)">
              <Input value={to} onChange={(e) => setTo(e.target.value)} required />
            </Field>
            <Field label="Subject">
              <Input value={subject} maxLength={200} onChange={(e) => setSubject(e.target.value)} required />
            </Field>
            <Field label="Message">
              <textarea className={`${inputClass} min-h-24`} value={body} onChange={(e) => setBody(e.target.value)} required />
            </Field>
          </>
        )}
        {kind === "event" && (
          <>
            <Field label="Title">
              <Input value={title} maxLength={200} onChange={(e) => setTitle(e.target.value)} required />
            </Field>
            <Field label="Starts">
              <input type="datetime-local" className={inputClass} value={start} onChange={(e) => setStart(e.target.value)} required />
            </Field>
            <Field label="Ends">
              <input type="datetime-local" className={inputClass} value={end} onChange={(e) => setEnd(e.target.value)} required />
            </Field>
            <Field label="Notes (optional)">
              <textarea className={`${inputClass} min-h-16`} value={notes} onChange={(e) => setNotes(e.target.value)} />
            </Field>
          </>
        )}
        {kind === "document" && (
          <>
            <Field label="File name (.md or .txt)">
              <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="plan.md" required />
            </Field>
            <Field label="Content">
              <textarea className={`${inputClass} min-h-28`} value={content} onChange={(e) => setContent(e.target.value)} required />
            </Field>
          </>
        )}
        <ErrorText>{error}</ErrorText>
        {sent && <p className="text-sm text-muted">Proposed. Review it in the list and approve it to run.</p>}
        <Button type="submit">Propose for approval</Button>
      </form>
    </Card>
  );
}
