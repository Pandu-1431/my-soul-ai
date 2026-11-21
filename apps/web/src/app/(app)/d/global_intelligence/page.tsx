"use client";

import { type FormEvent, useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Markdown } from "@/components/markdown";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { shortTime } from "@/lib/format";
import { useApi } from "@/lib/use-api";

import { IntelPanels } from "./intel-panels";
import { briefData, briefsFor, JSON_SOURCES, type JsonSourceId, originLabel, parseKeywords, RADAR_FEEDS, type RadarFeedId, safeUrl, topicData } from "./radar";

type Item = Schemas["ItemOut"];
type ScanOutcome = { topicId: number; message: string; errors: string[]; mock: boolean };

const ITEMS = "/api/d/global_intelligence/items";

function errorText(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function TopicForm({ onCreated }: { onCreated: () => void }) {
  const [title, setTitle] = useState("");
  const [keywords, setKeywords] = useState("");
  const [feeds, setFeeds] = useState<RadarFeedId[]>(["bbc_world"]);
  const [jsonSources, setJsonSources] = useState<JsonSourceId[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  function toggle(id: RadarFeedId) {
    setFeeds((current) => (current.includes(id) ? current.filter((f) => f !== id) : [...current, id]));
  }

  async function save(event: FormEvent) {
    event.preventDefault();
    const parsed = parseKeywords(keywords);
    if (parsed.error) return setError(parsed.error);
    if (feeds.length === 0) return setError("Choose at least one feed.");
    setBusy(true);
    setError("");
    try {
      await unwrap(
        api.POST(ITEMS, {
          body: { kind: "topic", title: title.trim() || parsed.keywords.join(", "), data: { keywords: parsed.keywords, feeds, json_sources: jsonSources } },
        }),
      );
      setTitle("");
      setKeywords("");
      onCreated();
    } catch (err) {
      setError(errorText(err, "Could not save the topic"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title="New topic">
      <form onSubmit={save} className="flex flex-col gap-3">
        <Field label="Name (optional)">
          <Input maxLength={300} value={title} onChange={(e) => setTitle(e.target.value)} placeholder="AI regulation" />
        </Field>
        <Field label="Keywords (comma separated, 1–10)">
          <Input value={keywords} onChange={(e) => setKeywords(e.target.value)} placeholder="AI, EU AI Act, semiconductors" required />
        </Field>
        <fieldset className="flex flex-col gap-2 text-sm">
          <legend className="mb-1 text-muted">Feeds</legend>
          {RADAR_FEEDS.map((feed) => (
            <label key={feed.id} className="flex items-center gap-2">
              <input type="checkbox" checked={feeds.includes(feed.id)} onChange={() => toggle(feed.id)} />
              {feed.label}
            </label>
          ))}
        </fieldset>
        <fieldset className="flex flex-col gap-2 text-sm">
          <legend className="mb-1 text-muted">Signal sources (used by Pull signals)</legend>
          {JSON_SOURCES.map((source) => (
            <label key={source.id} className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={jsonSources.includes(source.id)}
                onChange={() => setJsonSources((c) => (c.includes(source.id) ? c.filter((x) => x !== source.id) : [...c, source.id]))}
              />
              {source.label}
            </label>
          ))}
        </fieldset>
        <p className="text-xs text-muted">Keywords match whole words in any case: &quot;AI&quot; matches &quot;ai&quot; but not &quot;said&quot;.</p>
        <ErrorText>{error}</ErrorText>
        <Button type="submit" disabled={busy}>
          {busy ? "Saving…" : "Add topic"}
        </Button>
      </form>
    </Card>
  );
}

function TopicRow({
  topic,
  selected,
  outcome,
  onSelect,
  onScanned,
  onDeleted,
}: {
  topic: Item;
  selected: boolean;
  outcome: ScanOutcome | undefined;
  onSelect: () => void;
  onScanned: (outcome: ScanOutcome) => void;
  onDeleted: () => void;
}) {
  const data = topicData(topic.data);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function scan() {
    setBusy(true);
    setError("");
    try {
      const result = await unwrap(
        api.POST("/api/d/global_intelligence/topics/{item_id}/scan", { params: { path: { item_id: topic.id } } }),
      );
      onScanned({ topicId: topic.id, message: result.message, errors: result.errors, mock: !result.ai_connected });
    } catch (err) {
      setError(errorText(err, "Scan failed"));
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (!window.confirm(`Delete the topic "${topic.title}"? Its briefs stay.`)) return;
    try {
      await unwrap(api.DELETE("/api/d/global_intelligence/items/{item_id}", { params: { path: { item_id: topic.id } } }));
      onDeleted();
    } catch (err) {
      setError(errorText(err, "Could not delete"));
    }
  }

  return (
    <li className={cx("flex flex-col gap-2 rounded-lg border p-3", selected ? "border-accent" : "border-border")}>
      <button type="button" onClick={onSelect} className="text-left font-medium break-words hover:text-accent" aria-pressed={selected}>
        {topic.title}
      </button>
      <div className="flex flex-wrap gap-1">
        {data.keywords.map((k) => (
          <span key={k} className="rounded-full bg-accent-soft px-2 py-0.5 text-xs text-accent">
            {k}
          </span>
        ))}
      </div>
      <p className="text-xs text-muted">
        {data.feeds.map(originLabel).join(" + ")}
        {data.last_scanned_at ? ` · scanned ${shortTime(data.last_scanned_at)}` : " · never scanned"}
      </p>
      {outcome && (
        <div className="flex flex-col gap-1 text-xs" role="status">
          <p className={outcome.mock ? "text-warning" : "text-success"}>{outcome.message}</p>
          {outcome.errors.map((e) => (
            <p key={e} className="text-warning">
              {e}
            </p>
          ))}
        </div>
      )}
      <ErrorText>{error}</ErrorText>
      <div className="flex gap-2">
        <Button onClick={scan} disabled={busy} className="flex-1">
          {busy ? "Scanning…" : "Scan"}
        </Button>
        <Button variant="danger" onClick={remove}>
          Delete
        </Button>
      </div>
    </li>
  );
}

function BriefCard({ brief, topicName }: { brief: Item; topicName: string | undefined }) {
  const data = briefData(brief.data);
  return (
    <Card
      title={<span className="break-words">{topicName ?? brief.title}</span>}
      action={
        <span
          className={cx(
            "shrink-0 rounded-full px-2 py-0.5 text-xs font-medium",
            data.ai_generated ? "bg-accent-soft text-accent" : "bg-background text-warning",
          )}
        >
          {data.ai_generated ? "AI brief" : "Not AI-written"}
        </span>
      }
    >
      <p className="mb-2 text-xs text-muted">
        {shortTime(brief.created_at)} · {data.matched_headlines} matched headline{data.matched_headlines === 1 ? "" : "s"}
      </p>
      <div className="min-w-0 break-words">
        <Markdown>{brief.body || "_Empty brief._"}</Markdown>
      </div>
      {data.sources.length > 0 && (
        <ol className="mt-3 flex flex-col gap-1 border-t border-border pt-3 text-sm">
          {data.sources.map((s, i) => {
            const link = safeUrl(s.url);
            return (
              <li key={`${i}-${s.url}`} className="flex gap-2 break-words">
                <span className="shrink-0 font-mono text-xs text-muted">[S{i + 1}]</span>
                <span className="min-w-0">
                  {link ? (
                    <a href={link} target="_blank" rel="noopener noreferrer" className="hover:text-accent">
                      {s.title}
                    </a>
                  ) : (
                    s.title
                  )}{" "}
                  <span className="text-xs text-muted">({originLabel(s.origin)})</span>
                </span>
              </li>
            );
          })}
        </ol>
      )}
    </Card>
  );
}

export default function GlobalIntelligencePage() {
  const topics = useApi(() => unwrap(api.GET(ITEMS, { params: { query: { kind: "topic" } } })));
  const briefs = useApi(() => unwrap(api.GET(ITEMS, { params: { query: { kind: "brief" } } })));
  const [selected, setSelected] = useState<number | null>(null);
  const [outcomes, setOutcomes] = useState<Record<number, ScanOutcome>>({});

  const names = new Map((topics.data ?? []).map((t) => [t.id, t.title]));
  const shown = briefsFor(briefs.data ?? [], selected);

  return (
    <>
      <PageHeader title="Global Intelligence" subtitle="Technology and geopolitics radar: topics, signals, a weekly BLUF brief and forecasts." />
      <div className="grid gap-4 px-4 pb-8 md:px-8 lg:grid-cols-[22rem_1fr]">
        <div className="flex min-w-0 flex-col gap-4">
          <TopicForm onCreated={topics.reload} />
          <Card title="Topics">
            <ErrorText>{topics.error}</ErrorText>
            {topics.loading && !topics.data && <Spinner label="Loading topics" />}
            {topics.data && topics.data.length === 0 && <Empty>No topics yet. Add one above.</Empty>}
            {topics.data && topics.data.length > 0 && (
              <ul className="flex flex-col gap-2">
                {topics.data.map((t) => (
                  <TopicRow
                    key={t.id}
                    topic={t}
                    selected={selected === t.id}
                    outcome={outcomes[t.id]}
                    onSelect={() => setSelected(selected === t.id ? null : t.id)}
                    onScanned={(o) => {
                      setOutcomes((prev) => ({ ...prev, [o.topicId]: o }));
                      setSelected(o.topicId);
                      topics.reload();
                      briefs.reload();
                    }}
                    onDeleted={() => {
                      if (selected === t.id) setSelected(null);
                      topics.reload();
                    }}
                  />
                ))}
              </ul>
            )}
          </Card>
        </div>
        <div className="flex min-w-0 flex-col gap-4">
          <div className="flex flex-wrap items-end justify-between gap-2">
            <h2 className="text-lg font-semibold">Briefs</h2>
            <select
              aria-label="Show briefs for"
              className={cx(inputClass, "w-full sm:w-56")}
              value={selected ?? ""}
              onChange={(e) => setSelected(e.target.value ? Number(e.target.value) : null)}
            >
              <option value="">All topics</option>
              {(topics.data ?? []).map((t) => (
                <option key={t.id} value={t.id}>
                  {t.title}
                </option>
              ))}
            </select>
          </div>
          <ErrorText>{briefs.error}</ErrorText>
          {briefs.loading && !briefs.data && <Spinner label="Loading briefs" />}
          {briefs.data && shown.length === 0 && (
            <Card>
              <Empty>No briefs yet. Press Scan on a topic to write one.</Empty>
            </Card>
          )}
          {shown.map((b) => (
            <BriefCard key={b.id} brief={b} topicName={names.get(briefData(b.data).topic_id)} />
          ))}
        </div>
        <div className="min-w-0 lg:col-span-2">
          <IntelPanels topics={topics.data ?? []} onBrief={briefs.reload} />
        </div>
      </div>
    </>
  );
}
