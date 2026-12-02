"use client";

import { useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Markdown } from "@/components/markdown";
import { Button, Card, cx, Empty, ErrorText, inputClass, Spinner } from "@/components/ui";
import { api, apiFetch, ApiError, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

type Card_ = Schemas["DrillCard"];
type Result = Schemas["DrillResult"];

type ThinkerData = {
  name: string;
  concepts: string[];
  works: string[];
  indian_examples: string[];
  critics: string[];
};
type ThinkerItem = { id: number; title: string; data: ThinkerData };

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function List({ title, items }: { title: string; items: string[] }) {
  if (items.length === 0) return null;
  return (
    <div className="mt-2">
      <div className="text-xs font-medium text-muted">{title}</div>
      <ul className="mt-0.5 list-disc pl-5 text-sm">
        {items.map((x) => (
          <li key={x}>{x}</li>
        ))}
      </ul>
    </div>
  );
}

function Drill({ initial, onDone }: { initial?: { thinker_id: number; concept: string }; onDone: () => void }) {
  const [card, setCard] = useState<Card_ | null>(null);
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [showHints, setShowHints] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function next(pick?: { thinker_id: number; concept: string }) {
    setBusy(true);
    setError("");
    setResult(null);
    setAnswer("");
    setShowHints(false);
    try {
      setCard(await unwrap(api.POST("/api/d/upsc/sociology/drill", { body: pick ?? {} })));
    } catch (e) {
      setError(message(e, "Could not get a question"));
    } finally {
      setBusy(false);
    }
  }

  async function check() {
    if (!card) return;
    setBusy(true);
    setError("");
    try {
      setResult(
        await unwrap(
          api.POST("/api/d/upsc/sociology/check", {
            body: { thinker_id: card.thinker_id, concept: card.concept, answer },
          }),
        ),
      );
      onDone();
    } catch (e) {
      setError(message(e, "Could not check that"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title="Concept to Indian example drill">
      {!card && (
        <div className="flex flex-col gap-2">
          <p className="text-sm text-muted">One concept at a time, least practised first. Write the answer yourself, then check it.</p>
          <Button onClick={() => void next(initial)} disabled={busy}>
            {busy ? "Getting a question…" : "Give me a question"}
          </Button>
        </div>
      )}
      {card && (
        <div className="flex flex-col gap-3">
          <div>
            <div className="text-xs text-muted">
              {card.thinker} · {card.concept} · {card.made_by === "ai" ? "AI question" : "built-in question"}
            </div>
            <p className="mt-1 text-sm font-medium">{card.question}</p>
          </div>
          <textarea
            className={cx(inputClass, "min-h-32")}
            value={answer}
            maxLength={4000}
            aria-label="Your answer"
            placeholder="Write 40+ words: the concept, one Indian example, why it fits."
            onChange={(e) => setAnswer(e.target.value)}
          />
          <div className="flex flex-wrap gap-2">
            <Button onClick={() => void check()} disabled={busy || !answer.trim()}>
              {busy ? "Checking…" : "Check my answer"}
            </Button>
            <Button variant="ghost" onClick={() => setShowHints((v) => !v)}>
              {showHints ? "Hide" : "Show"} my examples
            </Button>
            <Button variant="ghost" onClick={() => void next()} disabled={busy}>
              Next question
            </Button>
          </div>
          {showHints && (
            <ul className="list-disc pl-5 text-sm text-muted">
              {card.hints.map((h) => (
                <li key={h}>{h}</li>
              ))}
            </ul>
          )}
        </div>
      )}
      <ErrorText>{error}</ErrorText>
      {result && (
        <div className="mt-4 border-t border-border pt-3">
          <div className="text-sm font-medium">Score {Math.round(result.score * 100)}% on the four basic checks</div>
          <ul className="mt-2 flex flex-col gap-1 text-sm">
            {result.checks.map((c) => (
              <li key={c.name} className="flex gap-2">
                <span aria-hidden className={c.passed ? "text-success" : "text-danger"}>
                  {c.passed ? "✓" : "✗"}
                </span>
                <span>
                  {c.name}
                  {!c.passed && <span className="text-muted"> — {c.tip}</span>}
                </span>
              </li>
            ))}
          </ul>
          {result.ai_feedback && (
            <div className="mt-3 rounded-lg bg-background p-3">
              <div className="mb-1 text-xs text-muted">Examiner view (AI; verify facts yourself)</div>
              <Markdown>{result.ai_feedback}</Markdown>
            </div>
          )}
        </div>
      )}
    </Card>
  );
}

export default function SociologyPage() {
  const thinkers = useApi(() =>
    apiFetch<ThinkerItem[]>("GET", "/api/d/upsc/items?kind=thinker&limit=100").then((rows) =>
      [...rows].sort((a, b) => a.id - b.id),
    ),
  );
  const overlap = useApi(() => unwrap(api.GET("/api/d/upsc/sociology/overlap")));
  const [seedNote, setSeedNote] = useState("");
  const [open, setOpen] = useState<number | null>(null);
  const [seeding, setSeeding] = useState(false);
  const [error, setError] = useState("");

  async function seed() {
    setSeeding(true);
    setError("");
    try {
      const out = await unwrap(api.POST("/api/d/upsc/sociology/seed"));
      setSeedNote(out.note);
      thinkers.reload();
      overlap.reload();
    } catch (e) {
      setError(message(e, "Could not load the starter notes"));
    } finally {
      setSeeding(false);
    }
  }

  const links = new Map(overlap.data?.map((o) => [o.thinker_id, o]));

  return (
    <>
      <PageHeader title="Sociology optional studio" subtitle="Thinkers, concepts, Indian examples, and where each appears in the syllabus." />
      <div className="grid grid-cols-[minmax(0,1fr)] gap-4 px-4 pb-8 md:px-8 lg:grid-cols-[minmax(0,1fr)_26rem]">
        <div className="flex flex-col gap-3">
          {thinkers.loading && !thinkers.data && <Spinner />}
          <ErrorText>{thinkers.error || error}</ErrorText>
          {thinkers.data?.length === 0 && (
            <Card>
              <Empty>No thinkers yet.</Empty>
              <Button className="w-full" onClick={() => void seed()} disabled={seeding}>
                {seeding ? "Loading…" : "Load the starter set (11 thinkers)"}
              </Button>
            </Card>
          )}
          {seedNote && <p className="text-xs text-muted">{seedNote}</p>}
          {thinkers.data?.map((t) => {
            const isOpen = open === t.id;
            const link = links.get(t.id);
            return (
              <section key={t.id} className="rounded-xl border border-border bg-surface p-4">
                <button className="flex w-full items-center justify-between gap-2 text-left" aria-expanded={isOpen} onClick={() => setOpen(isOpen ? null : t.id)}>
                  <span className="text-sm font-semibold">{t.title}</span>
                  <span className="text-xs text-muted">{t.data.concepts.length} concepts</span>
                </button>
                {isOpen && (
                  <div className="mt-2">
                    <List title="Concepts" items={t.data.concepts} />
                    <List title="Works" items={t.data.works} />
                    <List title="Indian examples" items={t.data.indian_examples} />
                    <List title="Critics" items={t.data.critics} />
                    {link && (link.optional_nodes.length > 0 || link.gs_nodes.length > 0) && (
                      <div className="mt-2">
                        <div className="text-xs font-medium text-muted">Syllabus</div>
                        <ul className="mt-0.5 flex flex-col gap-0.5 text-sm">
                          {[...link.optional_nodes, ...link.gs_nodes].map((n) => (
                            <li key={n.code}>
                              <code className="text-xs">{n.code}</code> {n.official_text}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                    <p className="mt-3 text-xs text-muted">Starter notes come from standard textbooks: check them against your own sources.</p>
                  </div>
                )}
              </section>
            );
          })}
        </div>
        <div className="self-start">
          <Drill onDone={() => undefined} />
        </div>
      </div>
    </>
  );
}
