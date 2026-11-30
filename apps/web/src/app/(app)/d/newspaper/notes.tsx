"use client";

import { useState } from "react";
import { createPortal } from "react-dom";

import { Button, Card, Empty, ErrorText, Field, Input, Spinner, Stat } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { coverageLabel, feedLabel, monthLabel, monthOf, nodeLabel, noteData, percent, sortNotes } from "./news";

type Item = Schemas["ItemOut"];
type Monthly = Schemas["NewsMonthlyOut"];

/**
 * Print only the compilation: a copy is rendered through a portal into <body>, and
 * in print every other child of <body> (app shell, nav, header) is hidden.
 */
const PRINT_CSS = `
.ca-print-root { display: none; }
@media print {
  @page { size: A4; margin: 14mm; }
  body > *:not(.ca-print-root) { display: none !important; }
  .ca-print-root { display: block !important; color: #000; background: #fff; font-size: 11pt; }
  .ca-print-root h1 { font-size: 16pt; font-weight: 700; margin-bottom: 4pt; }
  .ca-print-root h2 { font-size: 13pt; font-weight: 700; margin: 12pt 0 4pt; }
  .ca-print-root h3 { font-size: 11pt; font-weight: 600; margin: 8pt 0 2pt; }
  .ca-print-root article { break-inside: avoid; margin-bottom: 6pt; }
  .ca-print-root ul { list-style: disc; padding-left: 16pt; }
}`;

function errorText(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function Chips({ items, tone }: { items: string[]; tone: "accent" | "muted" }) {
  if (items.length === 0) return null;
  const cls =
    tone === "accent"
      ? "rounded-full bg-accent-soft px-2 py-0.5 text-xs font-medium text-accent"
      : "rounded-full border border-border px-2 py-0.5 text-xs text-muted";
  return (
    <div className="flex flex-wrap gap-1">
      {items.map((x) => (
        <span key={x} className={cls}>
          {x}
        </span>
      ))}
    </div>
  );
}

function NoteBody({ note }: { note: Item }) {
  const data = noteData(note.data);
  return (
    <div className="flex flex-col gap-2 text-sm">
      <div className="flex flex-col gap-1">
        {data.source_url ? (
          <a
            href={data.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="font-medium break-words hover:text-accent"
          >
            {note.title}
          </a>
        ) : (
          <span className="font-medium break-words">{note.title}</span>
        )}
        <span className="text-xs text-muted">
          {data.date}
          {data.source && ` · ${feedLabel(data.source)}`}
          {data.made_by === "rule_based" && " · rule-based (AI off)"}
        </span>
      </div>
      <Chips items={data.gs_papers} tone="accent" />
      <Chips items={data.node_codes} tone="muted" />
      {data.points.length > 0 && (
        <ul className="list-disc pl-5 break-words">
          {data.points.map((p, i) => (
            <li key={i}>{p}</li>
          ))}
        </ul>
      )}
      {data.data_point && (
        <p className="break-words">
          <span className="font-medium">Data: </span>
          {data.data_point}
        </p>
      )}
      {data.probable_question && (
        <p className="break-words">
          <span className="font-medium">Probable question: </span>
          {data.probable_question}
        </p>
      )}
      {note.body && <p className="break-words whitespace-pre-wrap text-muted">{note.body}</p>}
    </div>
  );
}

function NoteRow({ note, onChanged }: { note: Item; onChanged: () => void }) {
  const data = noteData(note.data);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const path = { params: { path: { item_id: note.id } } };

  async function run(action: () => Promise<unknown>, fallback: string) {
    setBusy(true);
    setError("");
    try {
      await action();
      onChanged();
    } catch (err) {
      setError(errorText(err, fallback));
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="flex flex-col gap-2 border-t border-border py-3 first:border-t-0 first:pt-0">
      <NoteBody note={note} />
      <ErrorText>{error}</ErrorText>
      <div className="flex flex-wrap items-center gap-3">
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={data.include_in_monthly}
            disabled={busy}
            onChange={(e) =>
              run(
                () =>
                  unwrap(
                    api.PATCH("/api/d/newspaper/items/{item_id}", {
                      ...path,
                      body: { data: { include_in_monthly: e.target.checked } },
                    }),
                  ),
                "Could not update the note",
              )
            }
          />
          In monthly compilation
        </label>
        <Button
          variant="danger"
          disabled={busy}
          onClick={() => {
            if (window.confirm("Delete this note?")) {
              void run(() => api.DELETE("/api/d/newspaper/items/{item_id}", path), "Could not delete the note");
            }
          }}
        >
          Delete
        </Button>
      </div>
    </li>
  );
}

export function NotesTab() {
  const notes = useApi(() =>
    unwrap(api.GET("/api/d/newspaper/items", { params: { query: { kind: "ca_note", limit: 500 } } })),
  );
  const list = notes.data ? sortNotes(notes.data) : [];
  return (
    <Card title={`Current-affairs notes${notes.data ? ` (${list.length})` : ""}`}>
      <ErrorText>{notes.error}</ErrorText>
      {notes.loading && !notes.data && <Spinner label="Loading notes" />}
      {notes.data && list.length === 0 && (
        <Empty>No notes yet. Use &quot;Make note&quot; on an article in the digest.</Empty>
      )}
      {list.length > 0 && (
        <ul className="flex flex-col">
          {list.map((n) => (
            <NoteRow key={n.id} note={n} onChanged={notes.reload} />
          ))}
        </ul>
      )}
    </Card>
  );
}

function Compilation({ monthly }: { monthly: Monthly }) {
  return (
    <div className="flex flex-col gap-4">
      {monthly.papers
        .filter((p) => p.count > 0)
        .map((paper) => (
          <section key={paper.paper} className="flex flex-col gap-2">
            <h2 className="text-base font-semibold">
              {paper.paper} · {paper.count} {paper.count === 1 ? "note" : "notes"} ({percent(paper.share)})
            </h2>
            {paper.nodes.map((node) => (
              <div key={node.node_code} className="flex flex-col gap-2">
                <h3 className="text-sm font-medium text-muted">{nodeLabel(node.node_code)}</h3>
                {node.notes.map((n) => (
                  <article key={n.id} className="rounded-lg border border-border p-3">
                    <NoteBody note={n} />
                  </article>
                ))}
              </div>
            ))}
          </section>
        ))}
    </div>
  );
}

export function MonthlyTab() {
  const [month, setMonth] = useState(() => monthOf(new Date()));
  const monthly = useApi(
    () => unwrap(api.GET("/api/d/newspaper/monthly", { params: { query: month ? { month } : {} } })),
    month,
  );
  const data = monthly.data;

  return (
    <div className="flex flex-col gap-4">
      <style>{PRINT_CSS}</style>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="w-44">
          <Field label="Month">
            <Input type="month" value={month} onChange={(e) => setMonth(e.target.value)} />
          </Field>
        </div>
        <Button variant="ghost" onClick={() => window.print()} disabled={!data || data.total_notes === 0}>
          Print compilation
        </Button>
      </div>
      <ErrorText>{monthly.error}</ErrorText>
      {monthly.loading && !data && <Spinner label="Loading the compilation" />}
      {data && (
        <>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <Stat label="Notes" value={data.total_notes} />
            <Stat label="News days" value={data.days_fetched} />
            <Stat
              label="Coverage"
              value={data.ca_coverage ?? "–"}
              hint={coverageLabel(data.ca_coverage)}
            />
          </div>
          <Card title="Share by GS paper">
            <ul className="flex flex-col gap-2 text-sm">
              {data.papers.map((p) => (
                <li key={p.paper} className="flex items-center gap-2">
                  <span className="w-20 shrink-0">{p.paper}</span>
                  <span className="h-2 flex-1 overflow-hidden rounded-full bg-background">
                    <span className="block h-full bg-accent" style={{ width: percent(p.share) }} />
                  </span>
                  <span className="w-16 shrink-0 text-right tabular-nums">
                    {p.count} · {percent(p.share)}
                  </span>
                </li>
              ))}
            </ul>
            {data.warnings.length > 0 && (
              <div className="mt-3 flex flex-col gap-1 text-sm text-warning" role="status">
                {data.warnings.map((w) => (
                  <p key={w}>{w}</p>
                ))}
              </div>
            )}
          </Card>
          {data.total_notes === 0 ? (
            <Card>
              <Empty>No notes in {monthLabel(data.month)} yet.</Empty>
            </Card>
          ) : (
            <Card title={`Compilation: ${monthLabel(data.month)}`}>
              <Compilation monthly={data} />
            </Card>
          )}
          {data.total_notes > 0 &&
            createPortal(
              <div className="ca-print-root">
                <h1>Current affairs: {monthLabel(data.month)}</h1>
                <p>
                  {data.total_notes} notes · {coverageLabel(data.ca_coverage)}
                </p>
                <Compilation monthly={data} />
              </div>,
              document.body,
            )}
        </>
      )}
    </div>
  );
}
