"use client";

import { type FormEvent, useState } from "react";

import { Markdown } from "@/components/markdown";
import { Button, Card, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { deptApi } from "@/lib/dept";
import { useApi } from "@/lib/use-api";

import { Citations } from "./study";
import { KIND_LABELS } from "./mentor-lib";

const upsc = deptApi("upsc");

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

/** Ask a question answered from the owner's knowledge base, with [K1] citations. */
export function AskMentor() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<Schemas["AskOut"] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function ask(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      setAnswer(await unwrap(api.POST("/api/d/upsc/mentor/ask", { body: { question } })));
    } catch (err) {
      setError(message(err, "Could not ask"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title="Ask the mentor">
      <form onSubmit={ask} className="flex flex-col gap-2">
        <textarea required minLength={3} maxLength={2000} rows={3} className={inputClass} value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="e.g. How has UPSC asked about federalism?" />
        <ErrorText>{error}</ErrorText>
        <Button type="submit" disabled={busy || question.trim().length < 3}>
          {busy ? "Thinking…" : "Ask"}
        </Button>
      </form>
      {answer && (
        <div className="mt-3 flex flex-col gap-2">
          <p className="text-xs text-muted">{answer.notice}</p>
          <div className="min-w-0 break-words">
            <Markdown>{answer.answer}</Markdown>
          </div>
          <Citations items={answer.citations} />
        </div>
      )}
    </Card>
  );
}

/** Knowledge-base size, embedding model, pending changes, re-index and add a note. */
export function KnowledgeCard() {
  const status = useApi(() => unwrap(api.GET("/api/d/upsc/mentor/knowledge")));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState("");
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const s = status.data;

  async function reindex() {
    setBusy(true);
    setError("");
    try {
      const out = await unwrap(api.POST("/api/d/upsc/mentor/knowledge/reindex"));
      setResult(`Added ${out.added}, removed ${out.removed}, embedded ${out.embedded}.` + (out.embedding_error ? ` Embedding: ${out.embedding_error} (keyword search still works).` : ""));
      status.reload();
    } catch (err) {
      setError(message(err, "Could not re-index"));
    } finally {
      setBusy(false);
    }
  }

  async function addNote(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await upsc.create({ kind: "study_note", title: title.trim(), body: body.trim(), data: { node_codes: [] } });
      setTitle("");
      setBody("");
      status.reload();
    } catch (err) {
      setError(message(err, "Could not save the note"));
    }
  }

  return (
    <Card
      title="Knowledge base"
      action={
        <Button variant="ghost" disabled={busy} onClick={() => void reindex()}>
          {busy ? "Indexing…" : "Re-index"}
        </Button>
      }
    >
      {status.loading && !s && <Spinner />}
      <ErrorText>{status.error || error}</ErrorText>
      {s && (
        <div className="flex flex-col gap-3 text-sm">
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
            <Stat label="Chunks" value={s.chunks} />
            <Stat label="With vectors" value={s.embedded} />
            <Stat label="Waiting" value={s.pending_add + s.pending_remove} hint="new or changed" />
          </div>
          <p className="text-xs text-muted">{s.embedding_label}</p>
          <p className="break-words text-xs text-muted">
            {Object.entries(s.by_kind)
              .map(([k, n]) => `${KIND_LABELS[k] ?? k} ${n}`)
              .join(" · ") || "Empty: press Re-index to load the official syllabus and your records."}
          </p>
          <p className="text-xs text-muted">Memories {s.memories_included ? "are included (sharing is on)" : "are not included (sharing is off on the Memory screen)"}.</p>
          {result && <p className="text-xs">{result}</p>}
          <form onSubmit={addNote} className="flex flex-col gap-2 border-t border-border pt-3">
            <Field label="Add your own note">
              <Input required maxLength={300} placeholder="Title" value={title} onChange={(e) => setTitle(e.target.value)} />
            </Field>
            <textarea maxLength={20000} rows={3} className={inputClass} placeholder="Note (indexed on the next re-index)" value={body} onChange={(e) => setBody(e.target.value)} />
            <Button type="submit" variant="ghost" disabled={!title.trim()}>
              Save note
            </Button>
          </form>
          <p className="text-xs text-muted">{s.notice}</p>
        </div>
      )}
    </Card>
  );
}
