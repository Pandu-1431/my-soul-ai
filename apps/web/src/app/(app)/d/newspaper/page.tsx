"use client";

import { useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Button, Card, cx, Empty, ErrorText, Field, Input, Spinner } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { plural } from "@/lib/format";
import { useApi } from "@/lib/use-api";

import {
  articleData,
  fetchSummary,
  filterCounts,
  filterGroups,
  GS_PAPERS,
  MAX_FEEDS,
  NEWS_FEEDS,
  type NewsFeedId,
  type PaperFilter,
  publishedLabel,
  safeUrl,
  toggleFeed,
} from "./news";
import { MonthlyTab, NotesTab } from "./notes";

type Article = Schemas["ItemOut"];
type Digest = Schemas["NewsDigestOut"];

const FILTERS: { id: PaperFilter; label: string }[] = [
  { id: "all", label: "All" },
  ...GS_PAPERS.map((p) => ({ id: p, label: p })),
  { id: "unanalysed", label: "Not analysed" },
];

function errorText(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function FetchPanel({ onFetched }: { onFetched: () => void }) {
  // Hindi PIB is opt-in; English PIB and The Hindu are fetched by default.
  const [chosen, setChosen] = useState<NewsFeedId[]>(["pib", "the_hindu_national"]);
  const [busy, setBusy] = useState(false);
  const [lines, setLines] = useState<string[]>([]);
  const [error, setError] = useState("");

  function toggle(id: NewsFeedId) {
    setChosen((current) => toggleFeed(current, id));
  }

  async function run() {
    setBusy(true);
    setError("");
    setLines([]);
    try {
      const result = await unwrap(api.POST("/api/d/newspaper/fetch", { body: { feeds: chosen } }));
      setLines(fetchSummary(result));
      onFetched();
    } catch (err) {
      setError(errorText(err, "Could not fetch the news"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title="Fetch news">
      <div className="flex flex-col gap-3">
        <fieldset className="flex flex-col gap-2 text-sm">
          <legend className="sr-only">Feeds</legend>
          {NEWS_FEEDS.map((feed) => (
            <label key={feed.id} className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={chosen.includes(feed.id)}
                disabled={!chosen.includes(feed.id) && chosen.length >= MAX_FEEDS}
                onChange={() => toggle(feed.id)}
              />
              {feed.label}
            </label>
          ))}
        </fieldset>
        <Button onClick={run} disabled={busy || chosen.length === 0}>
          {busy ? "Fetching…" : "Fetch now"}
        </Button>
        {lines.length > 0 && (
          <div className="flex flex-col gap-1 text-sm" role="status">
            <p className="text-success">{lines[0]}</p>
            {lines.slice(1).map((line) => (
              <p key={line} className="text-warning">
                {line}
              </p>
            ))}
          </div>
        )}
        <ErrorText>{error}</ErrorText>
        <p className="text-xs text-muted">
          Free public RSS feeds (up to {MAX_FEEDS} at a time). Articles are saved once; fetching again only adds
          new ones. Newspaper feeds give the headline and a short description only.
        </p>
      </div>
    </Card>
  );
}

function ArticleCard({ article, onChanged }: { article: Article; onChanged: (a: Article) => void }) {
  const data = articleData(article.data);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const link = safeUrl(data.url);
  const when = publishedLabel(data.published_at);

  async function makeNote() {
    setBusy(true);
    setError("");
    setNote("");
    try {
      const result = await unwrap(
        api.POST("/api/d/newspaper/articles/{item_id}/to-note", { params: { path: { item_id: article.id } } }),
      );
      setNote(result.created ? `${result.message} See the Notes tab.` : result.message);
    } catch (err) {
      setError(errorText(err, "Could not make a note"));
    } finally {
      setBusy(false);
    }
  }

  async function analyse() {
    setBusy(true);
    setError("");
    setNote("");
    try {
      const result = await unwrap(
        api.POST("/api/d/newspaper/articles/{item_id}/analyse", { params: { path: { item_id: article.id } } }),
      );
      if (!result.ai_connected) setNote(result.message);
      onChanged(result.article);
    } catch (err) {
      setError(errorText(err, "Could not analyse this article"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="flex flex-col gap-2 border-t border-border py-3 first:border-t-0 first:pt-0">
      <div className="flex flex-col gap-1">
        {link ? (
          <a href={link} target="_blank" rel="noopener noreferrer" className="font-medium break-words hover:text-accent">
            {article.title}
          </a>
        ) : (
          <span className="font-medium break-words">{article.title}</span>
        )}
        {when && <span className="text-xs text-muted">{when}</span>}
      </div>
      {article.body && data.analysis_status !== "done" && (
        <p className="line-clamp-3 text-sm break-words text-muted">{article.body}</p>
      )}
      {data.analysis_status === "done" && (
        <div className="flex flex-col gap-2 rounded-lg bg-background p-3 text-sm">
          <div className="flex flex-wrap gap-1">
            {data.gs_papers.map((p) => (
              <span key={p} className="rounded-full bg-accent-soft px-2 py-0.5 text-xs font-medium text-accent">
                {p}
              </span>
            ))}
            {data.upsc_relevance && (
              <span className="rounded-full border border-border px-2 py-0.5 text-xs text-muted">
                {data.upsc_relevance} relevance
              </span>
            )}
          </div>
          {data.summary && <p className="break-words">{data.summary}</p>}
          {data.upsc_question && (
            <p className="break-words">
              <span className="font-medium">Probable question: </span>
              {data.upsc_question}
            </p>
          )}
          {data.key_terms.length > 0 && (
            <p className="break-words text-muted">
              <span className="font-medium text-foreground">Key terms: </span>
              {data.key_terms.join(" · ")}
            </p>
          )}
        </div>
      )}
      {data.analysis_status === "needs_ai" && !note && (
        <p className="text-xs text-warning">Not analysed: AI needed (the mock AI writes no analysis).</p>
      )}
      {note && <p className="text-xs text-warning">{note}</p>}
      <ErrorText>{error}</ErrorText>
      <div className="flex flex-wrap gap-2">
        <Button variant="ghost" onClick={analyse} disabled={busy}>
          {busy ? "Working…" : data.analysis_status === "done" ? "Analyse again" : "Analyse"}
        </Button>
        <Button variant="ghost" onClick={makeNote} disabled={busy}>
          Make note
        </Button>
      </div>
    </li>
  );
}

function DigestView({ digest, onChanged }: { digest: Digest; onChanged: (a: Article) => void }) {
  const [filter, setFilter] = useState<PaperFilter>("all");
  const counts = filterCounts(digest.groups);
  const shown = filterGroups(digest.groups, filter);

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap gap-2" role="group" aria-label="Filter by GS paper">
        {FILTERS.map((f) => (
          <button
            key={f.id}
            type="button"
            aria-pressed={filter === f.id}
            onClick={() => setFilter(f.id)}
            className={cx(
              "rounded-full border px-3 py-1 text-xs font-medium",
              filter === f.id ? "border-accent bg-accent-soft text-accent" : "border-border text-muted hover:text-foreground",
            )}
          >
            {f.label} <span className="tabular-nums">{counts[f.id]}</span>
          </button>
        ))}
      </div>
      {shown.length === 0 ? (
        <Card>
          <Empty>
            {digest.total === 0
              ? "No articles fetched on this day. Use Fetch now to pull today's news."
              : "No article matches this filter. Analyse articles to map them to GS papers."}
          </Empty>
        </Card>
      ) : (
        shown.map((group) => (
          <Card key={group.source} title={`${group.label} (${group.articles.length})`}>
            <ul className="flex flex-col">
              {group.articles.map((a) => (
                <ArticleCard key={a.id} article={a} onChanged={onChanged} />
              ))}
            </ul>
          </Card>
        ))
      )}
    </div>
  );
}

type Tab = "digest" | "notes" | "monthly";
const TABS: { id: Tab; label: string }[] = [
  { id: "digest", label: "Digest" },
  { id: "notes", label: "Notes" },
  { id: "monthly", label: "Monthly" },
];

export default function NewspaperPage() {
  const [tab, setTab] = useState<Tab>("digest");
  return (
    <>
      <PageHeader
        title="Newspaper & Current Affairs"
        subtitle="Daily news digest, syllabus-tagged notes and a monthly compilation for UPSC."
      />
      <div className="px-4 pb-4 md:px-8">
        <div className="flex gap-2" role="tablist" aria-label="Newspaper views">
          {TABS.map((t) => (
            <button
              key={t.id}
              type="button"
              role="tab"
              aria-selected={tab === t.id}
              onClick={() => setTab(t.id)}
              className={cx(
                "rounded-lg border px-3 py-1.5 text-sm font-medium",
                tab === t.id ? "border-accent bg-accent-soft text-accent" : "border-border text-muted hover:text-foreground",
              )}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>
      {tab === "digest" && <DigestTab />}
      {tab !== "digest" && (
        <div className="flex min-w-0 flex-col gap-4 px-4 pb-8 md:px-8">
          {tab === "notes" ? <NotesTab /> : <MonthlyTab />}
        </div>
      )}
    </>
  );
}

function DigestTab() {
  const [day, setDay] = useState("");
  const digest = useApi(
    () => unwrap(api.GET("/api/d/newspaper/digest", { params: { query: day ? { date: day } : {} } })),
    day,
  );
  const [patched, setPatched] = useState<Record<number, Article>>({});

  // Show a freshly analysed article immediately, without refetching the whole digest.
  const current: Digest | undefined = digest.data && {
    ...digest.data,
    groups: digest.data.groups.map((g) => ({ ...g, articles: g.articles.map((a) => patched[a.id] ?? a) })),
  };

  return (
    <>
      <div className="grid gap-4 px-4 pb-8 md:px-8 lg:grid-cols-[1fr_20rem]">
        <div className="flex min-w-0 flex-col gap-4">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold">Digest {current ? current.date : ""}</h2>
              {current && <p className="text-sm text-muted">{plural(current.total, "article")} fetched</p>}
            </div>
            <div className="w-44">
              <Field label="Day">
                <Input type="date" value={day || current?.date || ""} onChange={(e) => setDay(e.target.value)} />
              </Field>
            </div>
          </div>
          <ErrorText>{digest.error}</ErrorText>
          {digest.loading && !current && <Spinner label="Loading the digest" />}
          {current && (
            <DigestView digest={current} onChanged={(a) => setPatched((p) => ({ ...p, [a.id]: a }))} />
          )}
        </div>
        <div className="flex flex-col gap-4">
          <FetchPanel
            onFetched={() => {
              setPatched({});
              digest.reload();
            }}
          />
          <Card title="How analysis works">
            <p className="text-sm text-muted">
              Analyse asks the AI for a summary, GS paper mapping, one probable UPSC question and key terms.
              With the mock AI nothing is invented: fields stay empty and the article is marked &quot;AI
              needed&quot;.
            </p>
            <p className="mt-2 text-sm text-muted">
              Make note files the article as a short note tagged to GS papers and syllabus nodes. Without AI
              it uses the first three sentences and keyword matching.
            </p>
          </Card>
        </div>
      </div>
    </>
  );
}
