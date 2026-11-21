"use client";

import { type FormEvent, useEffect, useState } from "react";

import { Markdown } from "@/components/markdown";
import { Button, Card, cx, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { clock, fillersPer100, requiredPace, wordCount, wpm } from "./drills";

type Lang = "en" | "hi";
type DrillKind = Schemas["DrillPromptIn"]["kind"];
type WritingKind = Schemas["WritingFeedbackIn"]["kind"];
const ITEMS = "/api/d/languages/items";
const KINDS: { id: DrillKind; label: string }[] = [
  { id: "gs", label: "GS answer" },
  { id: "sociology", label: "Sociology answer" },
  { id: "essay", label: "Essay" },
  { id: "paper_a", label: "Paper A (Indian language)" },
  { id: "paper_b", label: "Paper B (English)" },
  { id: "interview", label: "Interview (speaking)" },
];

function errorText(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

export function StatsRow({ version }: { version: number }) {
  const stats = useApi(() => unwrap(api.GET("/api/d/languages/stats")), String(version));
  const s = stats.data;
  return (
    <div>
      <ErrorText>{stats.error}</ErrorText>
      {stats.loading && !s && <Spinner />}
      {s && (
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          <Stat label="Due today" value={s.due_today} hint={`next 7 days: ${s.due_next_7.slice(1).reduce((n, d) => n + d.count, 0)}`} />
          <Stat label="Retention (30 d)" value={s.retention_30d === null ? "—" : `${s.retention_30d}%`} hint="aim 85–90%" />
          <Stat label="Review streak" value={`${s.review_streak} d`} />
          <Stat label="Cards" value={s.total_cards} hint={`${s.reviews_30d} reviews in 30 days`} />
        </div>
      )}
    </div>
  );
}

export function LookupCard({ onSaved }: { onSaved: () => void }) {
  const [word, setWord] = useState("");
  const [language, setLanguage] = useState<Lang>("en");
  const [result, setResult] = useState<Schemas["LookupResult"] | null>(null);
  const [meaning, setMeaning] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function look(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const r = await unwrap(api.GET("/api/d/languages/lookup", { params: { query: { word: word.trim(), language } } }));
      setResult(r);
      setMeaning(r.meaning);
    } catch (err) {
      setError(errorText(err, "Lookup failed"));
    } finally {
      setBusy(false);
    }
  }

  async function save() {
    if (!result) return;
    setError("");
    try {
      await unwrap(
        api.POST("/api/d/languages/vocab", {
          body: {
            word: result.word,
            language: result.language,
            meaning: meaning.trim(),
            example: result.example,
            pos: result.pos,
            source: result.found && meaning === result.meaning ? result.source : "manual",
            source_url: result.source_url,
          },
        }),
      );
      setMessage(`Saved "${result.word}" as a flashcard.`);
      setResult(null);
      setWord("");
      onSaved();
    } catch (err) {
      setError(errorText(err, "Could not save"));
    }
  }

  return (
    <Card title="Word lookup">
      <form onSubmit={look} className="flex flex-col gap-2 sm:flex-row">
        <Input required aria-label="Word" maxLength={60} placeholder="resilient / संकल्प" value={word} onChange={(e) => setWord(e.target.value)} />
        <select aria-label="Language" className={cx(inputClass, "sm:w-32")} value={language} onChange={(e) => setLanguage(e.target.value as Lang)}>
          <option value="en">English</option>
          <option value="hi">Hindi</option>
        </select>
        <Button type="submit" disabled={busy}>
          {busy ? "Looking…" : "Look up"}
        </Button>
      </form>
      {message && <p className="mt-2 text-sm text-success">{message}</p>}
      <ErrorText>{error}</ErrorText>
      {result && (
        <div className="mt-3 flex flex-col gap-2 text-sm">
          <div>
            <span className="text-lg font-semibold">{result.word}</span> <span className="text-muted">{result.phonetic} {result.pos && `· ${result.pos}`}</span>
          </div>
          {!result.found && <p className="text-warning">No dictionary entry found. Write your own meaning to save it.</p>}
          {result.errors.map((e) => (
            <p key={e} className="text-xs text-warning">
              {e}
            </p>
          ))}
          <Field label="Meaning (card back)">
            <Input maxLength={500} value={meaning} onChange={(e) => setMeaning(e.target.value)} />
          </Field>
          {result.example && <p className="italic text-muted">{result.example}</p>}
          {result.synonyms.length > 0 && <p className="text-xs text-muted">Related: {result.synonyms.join(", ")}</p>}
          <p className="text-[11px] text-muted">
            Source: {result.attribution}
            {result.source_url && (
              <>
                {" · "}
                <a className="underline" href={result.source_url} target="_blank" rel="noreferrer noopener">
                  entry
                </a>
              </>
            )}
          </p>
          <Button onClick={() => void save()} disabled={!meaning.trim()}>
            Save as card
          </Button>
        </div>
      )}
    </Card>
  );
}

function useTimer(running: boolean): [number, () => void] {
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    if (!running) return;
    const started = Date.now() - elapsed * 1000;
    const id = window.setInterval(() => setElapsed((Date.now() - started) / 1000), 500);
    return () => window.clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [running]);
  return [elapsed, () => setElapsed(0)];
}

export function DrillCard({ onSaved }: { onSaved: () => void }) {
  const [kind, setKind] = useState<DrillKind>("gs");
  const [language, setLanguage] = useState<Lang>("en");
  const [prompt, setPrompt] = useState<Schemas["DrillPromptOut"] | null>(null);
  const [running, setRunning] = useState(false);
  const [elapsed, resetTimer] = useTimer(running);
  const [text, setText] = useState("");
  const [limit, setLimit] = useState("250");
  const [spokenWords, setSpokenWords] = useState("");
  const [fillers, setFillers] = useState("0");
  const [feedback, setFeedback] = useState<Schemas["WritingFeedbackOut"] | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const speaking = kind === "interview";
  const minutes = Math.max(elapsed / 60, 0.1);

  async function getPrompt() {
    setBusy(true);
    setError("");
    try {
      setPrompt(await unwrap(api.POST("/api/d/languages/drills/prompt", { body: { kind, language } })));
      resetTimer();
      setFeedback(null);
    } catch (err) {
      setError(errorText(err, "Could not get a prompt"));
    } finally {
      setBusy(false);
    }
  }

  async function check() {
    setBusy(true);
    setError("");
    try {
      setFeedback(
        await unwrap(
          api.POST("/api/d/languages/drills/feedback", {
            body: { kind: kind as WritingKind, language, prompt: prompt?.prompt ?? "", text, minutes: Number(minutes.toFixed(2)), limit_words: Number(limit) },
          }),
        ),
      );
    } catch (err) {
      setError(errorText(err, "Could not check"));
    } finally {
      setBusy(false);
    }
  }

  async function save() {
    setError("");
    try {
      const data = speaking
        ? { language, prompt: prompt?.prompt ?? "", seconds: Math.max(1, Math.round(elapsed)), words: Number(spokenWords) || 0, fillers: Number(fillers) || 0 }
        : { language, kind, prompt: prompt?.prompt ?? "", limit_words: Number(limit), words: wordCount(text), minutes: Number(minutes.toFixed(2)) };
      await unwrap(api.POST(ITEMS, { body: { kind: speaking ? "speaking_drill" : "writing_drill", title: (prompt?.prompt ?? kind).slice(0, 300), data } }));
      setMessage("Drill saved.");
      onSaved();
    } catch (err) {
      setError(errorText(err, "Could not save the drill"));
    }
  }

  const words = speaking ? Number(spokenWords) || 0 : wordCount(text);
  const pace = speaking ? wpm(words, elapsed) : words / minutes;
  const need = speaking ? null : requiredPace(Number(limit));
  const per100 = speaking ? fillersPer100(Number(fillers) || 0, words) : null;

  return (
    <Card title="Timed drill">
      <div className="flex flex-col gap-2 sm:flex-row">
        <select aria-label="Drill kind" className={inputClass} value={kind} onChange={(e) => setKind(e.target.value as DrillKind)}>
          {KINDS.map((k) => (
            <option key={k.id} value={k.id}>
              {k.label}
            </option>
          ))}
        </select>
        <select aria-label="Drill language" className={cx(inputClass, "sm:w-32")} value={language} onChange={(e) => setLanguage(e.target.value as Lang)}>
          <option value="en">English</option>
          <option value="hi">Hindi</option>
        </select>
        <Button onClick={() => void getPrompt()} disabled={busy}>
          New prompt
        </Button>
      </div>
      <ErrorText>{error}</ErrorText>
      {prompt && (
        <div className="mt-3 flex flex-col gap-2 text-sm">
          <p className="rounded-lg bg-background p-3">{prompt.prompt}</p>
          {prompt.notice && <p className="text-xs text-warning">{prompt.notice}</p>}
          <div className="flex items-center gap-3">
            <span className="text-2xl font-semibold tabular-nums">{clock(elapsed)}</span>
            <Button variant="ghost" onClick={() => setRunning((r) => !r)}>
              {running ? "Stop" : "Start"}
            </Button>
          </div>
          {speaking ? (
            <div className="grid grid-cols-2 gap-2">
              <Field label="Words spoken (count from a recording)">
                <Input inputMode="numeric" value={spokenWords} onChange={(e) => setSpokenWords(e.target.value)} />
              </Field>
              <Field label="Filler words (um, like…)">
                <Input inputMode="numeric" value={fillers} onChange={(e) => setFillers(e.target.value)} />
              </Field>
            </div>
          ) : (
            <>
              <Field label="Word limit">
                <select className={inputClass} value={limit} onChange={(e) => setLimit(e.target.value)}>
                  <option value="150">150 words (7 min)</option>
                  <option value="250">250 words (11 min)</option>
                  <option value="1000">1000 words (essay)</option>
                </select>
              </Field>
              <textarea aria-label="Your answer" className={inputClass} rows={8} value={text} onChange={(e) => setText(e.target.value)} />
            </>
          )}
          <p className="text-xs text-muted tabular-nums">
            {words} words · {pace.toFixed(1)} words/min
            {need !== null && ` · need ${need.toFixed(1)} (${pace < need ? "slow" : "on pace"})`}
            {per100 !== null && ` · ${per100.toFixed(2)} fillers per 100 words`}
          </p>
          <div className="flex flex-wrap gap-2">
            {!speaking && (
              <Button variant="ghost" onClick={() => void check()} disabled={busy || !text.trim()} title="Sends the answer to the AI only when a real AI is connected">
                Check structure
              </Button>
            )}
            <Button onClick={() => void save()}>Save drill</Button>
          </div>
          {message && <p className="text-xs text-success">{message}</p>}
          {feedback && (
            <div className="rounded-lg bg-background p-3">
              {feedback.notice ? <p className="text-xs text-warning">{feedback.notice}</p> : <p className="text-xs text-muted">Sent to AI.</p>}
              <Markdown>{feedback.feedback}</Markdown>
              <ul className="mt-2 list-disc pl-5 text-xs text-muted">
                {feedback.checklist.map((c) => (
                  <li key={c}>{c}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </Card>
  );
}
