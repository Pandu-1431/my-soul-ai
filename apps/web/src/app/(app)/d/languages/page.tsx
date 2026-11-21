"use client";

import { type FormEvent, useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { ApiError } from "@/lib/api";
import { deptApi, type DeptItem } from "@/lib/dept";
import { useApi } from "@/lib/use-api";

import { DrillCard, LookupCard, StatsRow } from "./vocab-panel";
import {
  type FlashcardData,
  GRADES,
  intervalLabel,
  type Language,
  LANGUAGE_LABELS,
  MAX_TEXT,
  type PracticeData,
  sm2,
} from "./review";

const languages = deptApi("languages");

type ReviewQueue = { today: string; due_count: number; total_cards: number; cards: DeptItem<FlashcardData>[] };

type CorrectReply = {
  corrected: string;
  explanations: string[];
  changed: boolean;
  ai_connected: boolean;
  notice: string | null;
  item: DeptItem<PracticeData>;
};

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function LanguageSelect({ value, onChange, allowAll }: { value: string; onChange: (v: string) => void; allowAll?: boolean }) {
  return (
    <select aria-label="Language" className={inputClass} value={value} onChange={(e) => onChange(e.target.value)}>
      {allowAll && <option value="">All languages</option>}
      <option value="en">{LANGUAGE_LABELS.en}</option>
      <option value="hi">{LANGUAGE_LABELS.hi}</option>
    </select>
  );
}

function ReviewSession({ version, onGraded }: { version: number; onGraded: () => void }) {
  const [filter, setFilter] = useState("");
  const queue = useApi(
    () => languages.call<ReviewQueue>("GET", filter ? `/review?language=${filter}` : "/review"),
    `${filter}|${version}`,
  );
  const [revealedId, setRevealedId] = useState<number | null>(null);
  const [reviewed, setReviewed] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const card = queue.data?.cards[0];
  const revealed = card !== undefined && revealedId === card.id;

  async function grade(quality: number) {
    if (!card) return;
    setBusy(true);
    setError("");
    try {
      await languages.call("POST", `/flashcards/${card.id}/grade`, { quality });
      setReviewed((n) => n + 1);
      setRevealedId(null);
      onGraded();
    } catch (err) {
      setError(message(err, "Could not save your grade"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title="Review" action={<div className="w-40"><LanguageSelect value={filter} onChange={setFilter} allowAll /></div>}>
      {queue.data && (
        <div className="mb-4 grid grid-cols-3 gap-2">
          <Stat label="Due now" value={queue.data.due_count} />
          <Stat label="Cards" value={queue.data.total_cards} />
          <Stat label="Reviewed" value={reviewed} hint="this session" />
        </div>
      )}
      <ErrorText>{queue.error || error}</ErrorText>
      {queue.loading && !queue.data && <Spinner />}
      {queue.data && !card && (
        <Empty>
          {queue.data.total_cards === 0 ? "No flashcards yet. Add your first card below." : "All caught up — nothing is due today."}
        </Empty>
      )}
      {card && (
        <div className="flex flex-col gap-3">
          <div className="rounded-xl border border-border bg-background p-6 text-center">
            <div className="mb-2 text-xs text-muted">{LANGUAGE_LABELS[card.data.language]} · front</div>
            <div className="text-xl font-semibold break-words">{card.data.front}</div>
            {revealed && (
              <>
                <hr className="my-4 border-border" />
                <div className="mb-2 text-xs text-muted">back</div>
                <div className="text-lg break-words">{card.data.back}</div>
              </>
            )}
          </div>
          {!revealed ? (
            <Button onClick={() => setRevealedId(card.id)}>Show answer</Button>
          ) : (
            <div>
              <p className="mb-2 text-xs text-muted">How well did you remember it? (0 = not at all, 5 = perfectly)</p>
              <div className="grid grid-cols-3 gap-2 sm:grid-cols-6">
                {GRADES.map((g) => (
                  <Button
                    key={g.quality}
                    variant={g.quality < 3 ? "ghost" : "primary"}
                    disabled={busy || queue.loading}
                    title={g.hint}
                    onClick={() => void grade(g.quality)}
                    className="flex flex-col gap-0.5 px-1"
                  >
                    <span className="tabular-nums">
                      {g.quality} · {g.label}
                    </span>
                    <span className="text-[10px] opacity-80">{intervalLabel(sm2(g.quality, card.data).interval_days)}</span>
                  </Button>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </Card>
  );
}

function AddCard({ onAdded }: { onAdded: () => void }) {
  const [language, setLanguage] = useState<Language>("en");
  const [front, setFront] = useState("");
  const [back, setBack] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await languages.create<Pick<FlashcardData, "language" | "front" | "back">>({
        kind: "flashcard",
        title: front.trim().slice(0, 300),
        data: { language, front, back },
      });
      setFront("");
      setBack("");
      onAdded();
    } catch (err) {
      setError(message(err, "Could not save the card"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="flex flex-col gap-3">
      <Field label="Language">
        <LanguageSelect value={language} onChange={(v) => setLanguage(v as Language)} />
      </Field>
      <Field label="Front (word, phrase or question)">
        <Input required maxLength={500} value={front} onChange={(e) => setFront(e.target.value)} />
      </Field>
      <Field label="Back (meaning or answer)">
        <Input required maxLength={500} value={back} onChange={(e) => setBack(e.target.value)} />
      </Field>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" disabled={busy}>
        {busy ? "Saving…" : "Add card"}
      </Button>
    </form>
  );
}

function CardList({ version, onChanged }: { version: number; onChanged: () => void }) {
  const cards = useApi(() => languages.list<FlashcardData>({ kind: "flashcard" }), String(version));
  const [error, setError] = useState("");

  async function remove(card: DeptItem<FlashcardData>) {
    if (!window.confirm(`Delete the card "${card.data.front}"?`)) return;
    try {
      await languages.remove(card.id);
      onChanged();
    } catch (err) {
      setError(message(err, "Could not delete the card"));
    }
  }

  return (
    <details className="mt-4">
      <summary className="cursor-pointer text-sm text-accent">All cards ({cards.data?.length ?? "…"})</summary>
      <ErrorText>{cards.error || error}</ErrorText>
      {cards.data?.length === 0 && <Empty>No cards yet.</Empty>}
      <ul className="mt-2 flex flex-col divide-y divide-border">
        {cards.data?.map((c) => (
          <li key={c.id} className="flex items-center gap-2 py-2 text-sm">
            <div className="min-w-0 flex-1">
              <div className="truncate">
                <span className="font-medium">{c.data.front}</span> → {c.data.back}
              </div>
              <div className="text-xs text-muted">
                {LANGUAGE_LABELS[c.data.language]} · due {c.data.due} · every {intervalLabel(Math.max(c.data.interval_days, 1))}
              </div>
            </div>
            <Button variant="danger" className="px-2 py-1 text-xs" aria-label={`Delete ${c.data.front}`} onClick={() => void remove(c)}>
              ✕
            </Button>
          </li>
        ))}
      </ul>
    </details>
  );
}

function GrammarChecker() {
  const history = useApi(() => languages.list<PracticeData>({ kind: "practice" }));
  const [language, setLanguage] = useState<Language>("en");
  const [text, setText] = useState("");
  const [result, setResult] = useState<CorrectReply | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function check(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      setResult(await languages.call<CorrectReply>("POST", "/correct", { text, language }));
      history.reload();
    } catch (err) {
      setError(message(err, "Could not check the text"));
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: number) {
    try {
      await languages.remove(id);
      history.reload();
    } catch (err) {
      setError(message(err, "Could not delete that entry"));
    }
  }

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_20rem]">
      <Card title="Grammar checker">
        <form onSubmit={check} className="flex flex-col gap-3">
          <Field label="Language">
            <LanguageSelect value={language} onChange={(v) => setLanguage(v as Language)} />
          </Field>
          <Field label="Your text">
            <textarea
              rows={5}
              required
              maxLength={MAX_TEXT}
              className={inputClass}
              placeholder={language === "hi" ? "यहाँ लिखें…" : "Write a few sentences…"}
              value={text}
              onChange={(e) => setText(e.target.value)}
            />
          </Field>
          <div className="flex items-center justify-between gap-2">
            <span className={cx("text-xs tabular-nums", text.length >= MAX_TEXT ? "text-danger" : "text-muted")}>
              {text.length} / {MAX_TEXT}
            </span>
            <Button type="submit" disabled={busy || !text.trim()}>
              {busy ? "Checking…" : "Check grammar"}
            </Button>
          </div>
          <ErrorText>{error}</ErrorText>
        </form>
        {result && (
          <div className="mt-4 flex flex-col gap-2">
            {result.notice && (
              <p role="status" className="rounded-lg bg-accent-soft p-3 text-xs text-warning">
                {!result.ai_connected && "Mock / offline AI: "}
                {result.notice}
              </p>
            )}
            <div className="rounded-lg bg-background p-3">
              <div className="mb-1 text-xs text-muted">
                {result.changed ? "Corrected" : result.ai_connected ? "Looks correct — no changes" : "Unchanged"}
              </div>
              <p className="text-sm break-words whitespace-pre-wrap">{result.corrected}</p>
            </div>
            {result.explanations.length > 0 && (
              <ul className="list-disc pl-5 text-sm text-muted">
                {result.explanations.map((e, i) => (
                  <li key={i}>{e}</li>
                ))}
              </ul>
            )}
          </div>
        )}
      </Card>
      <Card title="Practice history" className="self-start">
        {history.loading && !history.data && <Spinner />}
        <ErrorText>{history.error}</ErrorText>
        {history.data?.length === 0 && <Empty>Checked texts are saved here.</Empty>}
        <ul className="flex flex-col divide-y divide-border">
          {history.data?.map((p) => (
            <li key={p.id} className="py-2 text-sm">
              <div className="flex items-start gap-2">
                <details className="min-w-0 flex-1">
                  <summary className="cursor-pointer truncate">
                    <span className="mr-1 rounded-full bg-accent-soft px-1.5 py-0.5 text-[10px] text-accent">
                      {LANGUAGE_LABELS[p.data.language]}
                    </span>
                    {p.title}
                  </summary>
                  <p className="mt-1 text-xs break-words whitespace-pre-wrap">{p.data.corrected}</p>
                  {p.data.notes && <p className="mt-1 text-xs break-words whitespace-pre-wrap text-muted">{p.data.notes}</p>}
                </details>
                <Button variant="danger" className="px-2 py-1 text-xs" aria-label={`Delete ${p.title}`} onClick={() => void remove(p.id)}>
                  ✕
                </Button>
              </div>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}

export default function LanguagesPage() {
  const [version, setVersion] = useState(0);
  const bump = () => setVersion((v) => v + 1);
  return (
    <>
      <PageHeader title="Languages" subtitle="English and Hindi: dictionary lookups into flashcards, spaced repetition, timed UPSC drills and a grammar coach." />
      <div className="flex flex-col gap-4 px-4 pb-8 md:px-8">
        <StatsRow version={version} />
        <div className="grid gap-4 lg:grid-cols-[1fr_20rem]">
          <ReviewSession version={version} onGraded={bump} />
          <Card title="Add a flashcard" className="self-start">
            <AddCard onAdded={bump} />
            <CardList version={version} onChanged={bump} />
          </Card>
        </div>
        <div className="grid gap-4 lg:grid-cols-2">
          <LookupCard onSaved={bump} />
          <DrillCard onSaved={bump} />
        </div>
        <GrammarChecker />
      </div>
    </>
  );
}
