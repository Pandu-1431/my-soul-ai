"use client";

import { type FormEvent, useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { shortTime } from "@/lib/format";
import { useApi } from "@/lib/use-api";

type Memory = Schemas["MemoryOut"];
type MemoryType = NonNullable<Schemas["MemoryCreate"]["type"]>;
type MemoryFields = Pick<Schemas["MemoryCreate"], "title" | "content" | "type" | "importance" | "tags" | "expires_at">;

const TYPES: MemoryType[] = ["general", "preference", "goal", "project", "learning", "research", "temporary"];

/** "2026-12-01T10:00:00Z" -> "2026-12-01" for <input type="date">. */
function dateOnly(iso: string | null | undefined): string {
  return iso ? iso.slice(0, 10) : "";
}

function MemoryForm({
  initial,
  submitLabel,
  onSubmit,
  onCancel,
}: {
  initial?: Memory;
  submitLabel: string;
  onSubmit: (fields: MemoryFields) => Promise<unknown>;
  onCancel?: () => void;
}) {
  const [title, setTitle] = useState(initial?.title ?? "");
  const [content, setContent] = useState(initial?.content ?? "");
  const [type, setType] = useState<MemoryType>((initial?.type as MemoryType) ?? "general");
  const [importance, setImportance] = useState(initial?.importance ?? 3);
  const [tags, setTags] = useState(initial?.tags.join(", ") ?? "");
  const [expires, setExpires] = useState(dateOnly(initial?.expires_at));
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await onSubmit({
        title,
        content,
        type,
        importance,
        tags: tags.split(",").map((t) => t.trim()).filter(Boolean),
        // End of the chosen day in India; empty means "keep" (temporary ones get 7 days).
        expires_at: expires ? `${expires}T23:59:59+05:30` : null,
      });
      if (!initial) {
        setTitle("");
        setContent("");
        setTags("");
        setExpires("");
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="flex flex-col gap-3">
      <Field label="Title">
        <Input required maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} />
      </Field>
      <Field label="Details">
        <textarea rows={3} maxLength={20000} className={inputClass} value={content} onChange={(e) => setContent(e.target.value)} />
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Type">
          <select className={inputClass} value={type} onChange={(e) => setType(e.target.value as MemoryType)}>
            {TYPES.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Importance (1–5)">
          <Input type="number" min={1} max={5} value={importance} onChange={(e) => setImportance(Number(e.target.value))} />
        </Field>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Tags (comma separated)">
          <Input value={tags} onChange={(e) => setTags(e.target.value)} placeholder="upsc, polity" />
        </Field>
        <Field label={type === "temporary" ? "Forget on (default: 7 days)" : "Forget on (optional)"}>
          <Input type="date" value={expires} onChange={(e) => setExpires(e.target.value)} />
        </Field>
      </div>
      <ErrorText>{error}</ErrorText>
      <div className="flex gap-2">
        <Button type="submit" disabled={busy} className="flex-1">
          {busy ? "Saving…" : submitLabel}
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

function SharingSwitch() {
  const settings = useApi(() => unwrap(api.GET("/api/settings")));
  const [saving, setSaving] = useState(false);
  const on = settings.data?.share_memories_with_ai ?? false;

  async function toggle() {
    setSaving(true);
    await api.PUT("/api/settings", { body: { share_memories_with_ai: !on } });
    settings.reload();
    setSaving(false);
  }

  return (
    <Card>
      <div className="flex items-center gap-4">
        <div className="flex-1 text-sm">
          <div className="font-medium">Share memories with the AI</div>
          <p className="mt-0.5 text-muted">
            {on
              ? "On: relevant memories are sent to the AI provider (Gemini) with your question."
              : "Off: memories stay in MY SOUL AI. Chat still shows which ones matched, but the AI never sees them."}
          </p>
        </div>
        <button
          role="switch"
          aria-checked={on}
          aria-label="Share memories with the AI"
          disabled={saving || settings.loading}
          onClick={() => void toggle()}
          className={cx(
            "relative h-7 w-12 shrink-0 rounded-full transition-colors disabled:opacity-50",
            on ? "bg-accent" : "bg-border",
          )}
        >
          <span className={cx("absolute top-1 h-5 w-5 rounded-full bg-white transition-all", on ? "left-6" : "left-1")} />
        </button>
      </div>
    </Card>
  );
}

export default function MemoriesPage() {
  const [query, setQuery] = useState("");
  const [type, setType] = useState<MemoryType | "">("");
  const [editing, setEditing] = useState<number | null>(null);
  const [deleteError, setDeleteError] = useState("");
  const memories = useApi(
    () => unwrap(api.GET("/api/memories", { params: { query: { q: query, type: type || undefined, limit: 100 } } })),
    `${query}|${type}`,
  );

  async function remove(id: number, title: string) {
    if (!window.confirm(`Delete "${title}"? This cannot be undone.`)) return;
    setDeleteError("");
    const { response } = await api.DELETE("/api/memories/{memory_id}", { params: { path: { memory_id: id } } });
    if (!response.ok) setDeleteError("Could not delete that memory");
    memories.reload();
  }

  async function update(id: number, fields: MemoryFields) {
    await unwrap(api.PATCH("/api/memories/{memory_id}", { params: { path: { memory_id: id } }, body: fields }));
    setEditing(null);
    memories.reload();
  }

  return (
    <>
      <PageHeader title="Memory" subtitle="What MY SOUL AI remembers about you. You can inspect, edit or delete anything." />
      <div className="grid gap-4 px-4 pb-8 md:px-8 lg:grid-cols-[1fr_22rem]">
        <div className="flex flex-col gap-4">
          <SharingSwitch />
          <Card>
            <div className="mb-3 flex flex-col gap-2 sm:flex-row">
              <Input type="search" placeholder="Search memories…" value={query} onChange={(e) => setQuery(e.target.value)} />
              <select
                aria-label="Filter by type"
                className={cx(inputClass, "sm:w-40")}
                value={type}
                onChange={(e) => setType(e.target.value as MemoryType | "")}
              >
                <option value="">All types</option>
                {TYPES.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>
            <ErrorText>{memories.error || deleteError}</ErrorText>
            {memories.loading && !memories.data && <Spinner />}
            {memories.data?.length === 0 && <Empty>No memories match.</Empty>}
            <ul className="flex flex-col divide-y divide-border">
              {memories.data?.map((m) =>
                editing === m.id ? (
                  <li key={m.id} className="py-3">
                    <MemoryForm
                      initial={m}
                      submitLabel="Save changes"
                      onSubmit={(fields) => update(m.id, fields)}
                      onCancel={() => setEditing(null)}
                    />
                  </li>
                ) : (
                  <li key={m.id} className="flex items-start gap-3 py-3">
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-medium">{m.title}</span>
                        <span className="rounded-full bg-accent-soft px-2 py-0.5 text-[11px] text-accent">{m.type}</span>
                        <span className="text-xs text-muted">{"★".repeat(m.importance)}</span>
                      </div>
                      {m.content && <p className="mt-1 text-sm whitespace-pre-wrap text-muted">{m.content}</p>}
                      <div className="mt-1 text-xs text-muted">
                        {m.tags.length > 0 && `#${m.tags.join(" #")} · `}
                        from {m.source} · {shortTime(m.created_at)}
                        {m.expires_at && ` · forgets ${dateOnly(m.expires_at)}`}
                      </div>
                    </div>
                    <div className="flex shrink-0 flex-col items-end gap-1">
                      <Button variant="ghost" onClick={() => setEditing(m.id)} aria-label={`Edit ${m.title}`}>
                        Edit
                      </Button>
                      <Button variant="danger" onClick={() => void remove(m.id, m.title)} aria-label={`Delete ${m.title}`}>
                        Delete
                      </Button>
                    </div>
                  </li>
                ),
              )}
            </ul>
          </Card>
        </div>
        <Card title="Add a memory" className="self-start">
          <MemoryForm
            submitLabel="Save memory"
            onSubmit={async (fields) => {
              await unwrap(api.POST("/api/memories", { body: fields }));
              memories.reload();
            }}
          />
        </Card>
      </div>
    </>
  );
}
