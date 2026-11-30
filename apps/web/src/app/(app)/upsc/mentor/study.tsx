"use client";

import { useState } from "react";

import { Markdown } from "@/components/markdown";
import { Button, Card, cx, ErrorText, inputClass, Spinner } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { wordCount } from "../upsc-lib";
import { answeredCount, emptyChoices, KIND_LABELS, LEVEL_LABELS, levelClass, masteryChange, optionLetter, setChoice } from "./mentor-lib";

type Session = Schemas["SessionOut"];
type Grade = Schemas["GradeOut"];

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

export function LevelChip({ level }: { level: Schemas["UnitLevel"]["level"] }) {
  return <span className={cx("shrink-0 rounded px-1.5 py-0.5 text-xs font-medium", levelClass(level))}>{LEVEL_LABELS[level]}</span>;
}

export function Citations({ items }: { items: Schemas["Citation"][] }) {
  if (items.length === 0) return <p className="text-xs text-muted">No knowledge-base sources matched. Re-index or add notes.</p>;
  return (
    <ol className="flex flex-col gap-1.5 text-xs">
      {items.map((c) => (
        <li key={c.ref} className="min-w-0 break-words">
          <span className="font-mono text-accent">[{c.ref}]</span> <span className="text-muted">{KIND_LABELS[c.source_kind] ?? c.source_kind}</span> · <span className="font-medium">{c.title}</span>
          <span className="text-muted"> ({c.method === "vector" ? "similar" : "keyword match"})</span>
          <p className="line-clamp-2 text-muted">{c.excerpt}</p>
        </li>
      ))}
    </ol>
  );
}

/** A lesson on one syllabus line: examiner lens, PYQ angles, core, traps, citations. */
export function LessonView({ code, onPractice, onClose }: { code: string; onPractice: (code: string) => void; onClose: () => void }) {
  const first = useApi(() => unwrap(api.POST("/api/d/upsc/mentor/lesson", { body: { node_code: code, refresh: false } })));
  const [fresh, setFresh] = useState<Schemas["LessonOut"] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const lesson = fresh ?? first.data;

  async function regenerate() {
    setBusy(true);
    setError("");
    try {
      setFresh(await unwrap(api.POST("/api/d/upsc/mentor/lesson", { body: { node_code: code, refresh: true } })));
    } catch (err) {
      setError(message(err, "Could not load the lesson"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card
      title={`Lesson · ${code}`}
      action={
        <button className="text-xs text-muted hover:text-foreground" onClick={onClose}>
          Close
        </button>
      }
    >
      {first.loading && !lesson && <Spinner label="Preparing the lesson" />}
      <ErrorText>{first.error || error}</ErrorText>
      {lesson && (
        <div className="flex flex-col gap-3">
          <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
            <LevelChip level={lesson.level} />
            <span>
              {lesson.paper} · {lesson.unit}
            </span>
            <span>{lesson.made_by === "ai" ? (lesson.cached ? "Saved AI lesson" : "AI lesson") : "Built without AI"}</span>
          </div>
          <p className="text-sm">{lesson.text}</p>
          <p className="rounded-lg bg-background p-2 text-xs text-muted">{lesson.notice}</p>
          <div className="min-w-0 break-words">
            <Markdown>{lesson.markdown}</Markdown>
          </div>
          {lesson.pyqs.length > 0 && (
            <div>
              <h3 className="mb-1 text-xs font-semibold">Your PYQs on this line</h3>
              <ul className="flex flex-col gap-1 text-xs text-muted">
                {lesson.pyqs.map((q) => (
                  <li key={q.id} className="break-words">
                    {q.year} {q.paper} ({q.marks} marks): {q.title}
                  </li>
                ))}
              </ul>
            </div>
          )}
          <div>
            <h3 className="mb-1 text-xs font-semibold">Sources</h3>
            <Citations items={lesson.citations} />
          </div>
          <div className="flex flex-wrap gap-2">
            <Button onClick={() => onPractice(code)}>Practise this</Button>
            <Button variant="ghost" disabled={busy} onClick={() => void regenerate()}>
              {busy ? "Working…" : "New lesson"}
            </Button>
          </div>
        </div>
      )}
    </Card>
  );
}

/** A placement check or practice set: answer, submit, read the examiner's feedback. */
export function SessionView({ session, onDone, onClose }: { session: Session; onDone: () => void; onClose: () => void }) {
  const [choices, setChoices] = useState(() => emptyChoices(session.questions.length));
  const [text, setText] = useState("");
  const [grade, setGrade] = useState<Grade | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const mcq = session.format === "mcq";

  async function submit() {
    setBusy(true);
    setError("");
    try {
      const path = session.purpose === "placement" ? "/api/d/upsc/mentor/placement/{item_id}/grade" : "/api/d/upsc/mentor/practice/{item_id}/grade";
      const body = mcq ? { choices } : { answer_text: text };
      setGrade(await unwrap(api.POST(path, { params: { path: { item_id: session.id } }, body })));
      onDone();
    } catch (err) {
      setError(message(err, "Could not grade"));
    } finally {
      setBusy(false);
    }
  }

  const results = new Map((grade?.results ?? []).map((r) => [r.index, r]));
  return (
    <Card
      title={session.purpose === "placement" ? `Placement check · ${session.unit}` : `Practice · ${session.questions[0]?.node_code ?? ""}`}
      action={
        <button className="text-xs text-muted hover:text-foreground" onClick={onClose}>
          Close
        </button>
      }
    >
      <div className="flex flex-col gap-4">
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
          <LevelChip level={session.level} />
          <span>{session.paper}</span>
        </div>
        <p className="rounded-lg bg-background p-2 text-xs text-muted">{session.notice}</p>
        {session.questions.map((q) => {
          const result = results.get(q.index);
          return (
            <fieldset key={q.index} className="flex min-w-0 flex-col gap-2">
              <legend className="mb-1 break-words text-sm font-medium">
                {q.index + 1}. {q.question}
                {q.marks && <span className="ml-1 text-xs font-normal text-muted">({q.marks} marks, {q.word_limit} words)</span>}
              </legend>
              {mcq &&
                q.options.map((option, i) => {
                  const correct = result && result.answer_index === i;
                  const wrongPick = result && result.chosen === i && !result.correct;
                  return (
                    <label
                      key={i}
                      className={cx(
                        "flex cursor-pointer items-start gap-2 rounded-lg border p-2 text-sm",
                        correct ? "border-success" : wrongPick ? "border-danger" : "border-border",
                      )}
                    >
                      <input type="radio" className="mt-1" name={`q${q.index}`} disabled={!!grade} checked={choices[q.index] === i} onChange={() => setChoices((c) => setChoice(c, q.index, i))} />
                      <span className="min-w-0 break-words">
                        <span className="font-mono text-xs text-muted">{optionLetter(i)}.</span> {option}
                      </span>
                    </label>
                  );
                })}
              {!mcq && (
                <>
                  <textarea rows={10} maxLength={20000} className={inputClass} disabled={!!grade} value={text} onChange={(e) => setText(e.target.value)} placeholder="Intro, body with sub-headings, data or example, conclusion." />
                  <span className="text-xs text-muted">
                    {wordCount(text)} / {q.word_limit} words
                  </span>
                </>
              )}
              {result && (
                <div className="rounded-lg bg-background p-2 text-xs">
                  {result.correct !== null && <p className={result.correct ? "text-success" : "text-danger"}>{result.correct ? "Correct" : result.chosen === null ? `Skipped · answer ${optionLetter(result.answer_index ?? 0)}` : `Wrong · answer ${optionLetter(result.answer_index ?? 0)}`}</p>}
                  <p className="mt-1 break-words">{result.explanation}</p>
                  {result.trap && <p className="mt-1 break-words text-muted">Examiner&apos;s trap: {result.trap}</p>}
                </div>
              )}
            </fieldset>
          );
        })}
        <ErrorText>{error}</ErrorText>
        {!grade && (
          <div className="flex flex-wrap items-center gap-3">
            <Button disabled={busy || (!mcq && !text.trim())} onClick={() => void submit()}>
              {busy ? "Grading…" : "Submit"}
            </Button>
            {mcq && (
              <span className="text-xs text-muted">
                {answeredCount(choices)} of {choices.length} answered (blank = skipped)
              </span>
            )}
          </div>
        )}
        {grade && <GradeSummary grade={grade} />}
      </div>
    </Card>
  );
}

function GradeSummary({ grade }: { grade: Grade }) {
  return (
    <div className="flex flex-col gap-2 rounded-lg border border-border p-3 text-sm">
      {grade.promoted && <p className="font-semibold text-success">Promoted to {LEVEL_LABELS[grade.unit_level_after]} in this unit.</p>}
      <p>
        Score <span className="font-semibold">{Math.round(grade.score * 100)}%</span> · unit {LEVEL_LABELS[grade.unit_level_before]} → {LEVEL_LABELS[grade.unit_level_after]} (mean {Math.round(grade.unit_mean_before * 100)}% → {Math.round(grade.unit_mean_after * 100)}%)
      </p>
      <div className="min-w-0 break-words">
        <Markdown>{grade.feedback}</Markdown>
      </div>
      <ul className="flex flex-wrap gap-x-3 gap-y-1 text-xs text-muted">
        {grade.mastery.map((m) => (
          <li key={m.code}>
            {m.code}: {masteryChange(m.before ?? null, m.after ?? null)}
          </li>
        ))}
      </ul>
      <p className="text-xs text-muted">{grade.notice}</p>
    </div>
  );
}
