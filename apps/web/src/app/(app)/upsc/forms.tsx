"use client";

import { type FormEvent, type ReactNode, useState } from "react";

import { Button, ErrorText, Field, Input, inputClass } from "@/components/ui";
import { ApiError } from "@/lib/api";

const EXAM_TYPES = ["Prelims", "Mains", "Sociology Optional", "CSAT"] as const;
const STATUSES = [
  ["not_started", "Not started"],
  ["in_progress", "In progress"],
  ["completed", "Completed"],
] as const;

/** Shared submit/feedback handling for the three small UPSC forms. */
function useSubmit(save: () => Promise<unknown>, onDone: () => void) {
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setSaved(false);
    try {
      await save();
      setSaved(true);
      onDone();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save");
    } finally {
      setBusy(false);
    }
  }
  return { submit, error, saved, busy };
}

function SubjectTopic({
  subject,
  topic,
  setSubject,
  setTopic,
}: {
  subject: string;
  topic: string;
  setSubject: (v: string) => void;
  setTopic: (v: string) => void;
}) {
  return (
    <div className="grid grid-cols-2 gap-3">
      <Field label="Subject">
        <Input required maxLength={200} value={subject} onChange={(e) => setSubject(e.target.value)} placeholder="Polity" />
      </Field>
      <Field label="Topic">
        <Input required maxLength={200} value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="Preamble" />
      </Field>
    </div>
  );
}

function Footer({ error, saved, busy, label }: { error: string; saved: boolean; busy: boolean; label: ReactNode }) {
  return (
    <>
      <ErrorText>{error}</ErrorText>
      {saved && <p className="text-sm text-success">Saved.</p>}
      <Button type="submit" disabled={busy}>
        {label}
      </Button>
    </>
  );
}

export function PracticeForm({
  onSave,
  onDone,
}: {
  onSave: (body: {
    subject: string;
    topic: string;
    exam_type: (typeof EXAM_TYPES)[number];
    score: number;
    max_score: number;
    feedback: string;
  }) => Promise<unknown>;
  onDone: () => void;
}) {
  const [subject, setSubject] = useState("");
  const [topic, setTopic] = useState("");
  const [examType, setExamType] = useState<(typeof EXAM_TYPES)[number]>("Prelims");
  const [score, setScore] = useState("");
  const [maxScore, setMaxScore] = useState("");
  const [feedback, setFeedback] = useState("");
  const form = useSubmit(
    () =>
      onSave({ subject, topic, exam_type: examType, score: Number(score), max_score: Number(maxScore), feedback }),
    onDone,
  );
  return (
    <form onSubmit={form.submit} className="flex flex-col gap-3">
      <SubjectTopic subject={subject} topic={topic} setSubject={setSubject} setTopic={setTopic} />
      <div className="grid grid-cols-3 gap-3">
        <Field label="Exam">
          <select className={inputClass} value={examType} onChange={(e) => setExamType(e.target.value as typeof examType)}>
            {EXAM_TYPES.map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
        </Field>
        <Field label="Score">
          <Input required type="number" min={0} step="any" value={score} onChange={(e) => setScore(e.target.value)} />
        </Field>
        <Field label="Out of">
          <Input required type="number" min={0} step="any" value={maxScore} onChange={(e) => setMaxScore(e.target.value)} />
        </Field>
      </div>
      <Field label="Notes (optional)">
        <Input maxLength={2000} value={feedback} onChange={(e) => setFeedback(e.target.value)} />
      </Field>
      <Footer {...form} label="Log practice" />
    </form>
  );
}

export function TopicForm({
  onSave,
  onDone,
}: {
  onSave: (body: {
    subject: string;
    topic: string;
    status: (typeof STATUSES)[number][0];
    confidence: number;
  }) => Promise<unknown>;
  onDone: () => void;
}) {
  const [subject, setSubject] = useState("");
  const [topic, setTopic] = useState("");
  const [status, setStatus] = useState<(typeof STATUSES)[number][0]>("in_progress");
  const [confidence, setConfidence] = useState(2);
  const form = useSubmit(() => onSave({ subject, topic, status, confidence }), onDone);
  return (
    <form onSubmit={form.submit} className="flex flex-col gap-3">
      <SubjectTopic subject={subject} topic={topic} setSubject={setSubject} setTopic={setTopic} />
      <div className="grid grid-cols-2 gap-3">
        <Field label="Status">
          <select className={inputClass} value={status} onChange={(e) => setStatus(e.target.value as typeof status)}>
            {STATUSES.map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </Field>
        <Field label={`Confidence: ${confidence}/5`}>
          <input type="range" min={0} max={5} value={confidence} onChange={(e) => setConfidence(Number(e.target.value))} className="accent-accent" />
        </Field>
      </div>
      <Footer {...form} label="Update topic" />
    </form>
  );
}

export function RevisionForm({
  onSave,
  onDone,
}: {
  onSave: (body: { subject: string; topic: string; due_date: string }) => Promise<unknown>;
  onDone: () => void;
}) {
  const [subject, setSubject] = useState("");
  const [topic, setTopic] = useState("");
  const [dueDate, setDueDate] = useState("");
  const form = useSubmit(() => onSave({ subject, topic, due_date: dueDate }), onDone);
  return (
    <form onSubmit={form.submit} className="flex flex-col gap-3">
      <SubjectTopic subject={subject} topic={topic} setSubject={setSubject} setTopic={setTopic} />
      <Field label="Due date">
        <Input required type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
      </Field>
      <Footer {...form} label="Schedule revision" />
    </form>
  );
}
