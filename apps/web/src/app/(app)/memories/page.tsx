"use client";

import { type FormEvent, useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { shortTime } from "@/lib/format";
import { useApi } from "@/lib/use-api";

type MemoryType = NonNullable<Schemas["MemoryCreate"]["type"]>;
const TYPES: MemoryType[] = ["general", "preference", "goal", "project", "learning", "research", "temporary"];

function NewMemory({ onSaved }: { onSaved: () => void }) {
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [type, setType] = useState<MemoryType>("general");
  const [importance, setImportance] = useState(3);
  const [tags, setTags] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const tagList = tags.split(",").map((t) => t.trim()).filter(Boolean);
      await unwrap(api.POST("/api/memories", { body: { title, content, type, importance, tags: tagList } }));
      setTitle("");
      setContent("");
      setTags("");
      onSaved();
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
        <textarea
          rows={3}
          maxLength={20000}
          className={inputClass}
          value={content}
          onChange={(e) => setContent(e.target.value)}
        />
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
      <Field label="Tags (comma separated)">
        <Input value={tags} onChange={(e) => setTags(e.target.value)} placeholder="upsc, polity" />
      </Field>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" disabled={busy}>
        {busy ? "Saving…" : "Save memory"}
      </Button>
    </form>
  );
}

export default function MemoriesPage() {
  const [query, setQuery] = useState("");
  const [type, setType] = useState<MemoryType | "">("");
  const memories = useApi(
    () =>
      unwrap(
        api.GET("/api/memories", { params: { query: { q: query, type: type || undefined, limit: 100 } } }),
      ),
    `${query}|${type}`,
  );
  const [deleteError, setDeleteError] = useState("");

  async function remove(id: number, title: string) {
    if (!window.confirm(`Delete "${title}"? This cannot be undone.`)) return;
    setDeleteError("");
    const { response } = await api.DELETE("/api/memories/{memory_id}", {
      params: { path: { memory_id: id } },
    });
    if (!response.ok) setDeleteError("Could not delete that memory");
    memories.reload();
  }

  return (
    <>
      <PageHeader
        title="Memory"
        subtitle="What MY SOUL AI remembers about you. Shared with the AI only if you enable it."
      />
      <div className="grid gap-4 px-4 pb-8 md:px-8 lg:grid-cols-[1fr_22rem]">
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
            {memories.data?.map((m) => (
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
                    {shortTime(m.created_at)}
                  </div>
                </div>
                <Button variant="danger" onClick={() => void remove(m.id, m.title)} aria-label={`Delete ${m.title}`}>
                  Delete
                </Button>
              </li>
            ))}
          </ul>
        </Card>
        <Card title="Add a memory">
          <NewMemory onSaved={memories.reload} />
        </Card>
      </div>
    </>
  );
}
