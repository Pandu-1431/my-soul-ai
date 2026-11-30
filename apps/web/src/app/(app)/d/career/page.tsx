"use client";

import { type FormEvent, useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Markdown } from "@/components/markdown";
import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner, Stat } from "@/components/ui";
import { ApiError } from "@/lib/api";
import { deptApi, type DeptItem } from "@/lib/dept";
import { useApi } from "@/lib/use-api";

import {
  type ApplicationData,
  formatRate,
  groupByStage,
  type InterviewNoteData,
  isHttpsUrl,
  type Pipeline,
  type PracticeReply,
  type ResumeSectionData,
  type Section,
  SECTIONS,
  type Stage,
  STAGE_LABELS,
  stageChange,
  STAGES,
  todayIndia,
} from "./board";

const career = deptApi("career");

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function AddApplication({ onAdded }: { onAdded: () => void }) {
  const [company, setCompany] = useState("");
  const [role, setRole] = useState("");
  const [stage, setStage] = useState<Stage>("wishlist");
  const [appliedOn, setAppliedOn] = useState("");
  const [link, setLink] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    if (link.trim() && !isHttpsUrl(link.trim())) {
      setError("The job link must start with https://");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await career.create<ApplicationData>({
        kind: "application",
        title: `${role.trim()} at ${company.trim()}`,
        data: { company, role, stage, applied_on: appliedOn || null, link: link.trim() || null },
      });
      setCompany("");
      setRole("");
      setAppliedOn("");
      setLink("");
      onAdded();
    } catch (err) {
      setError(message(err, "Could not save the application"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="flex flex-col gap-3">
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Company">
          <Input required maxLength={200} value={company} onChange={(e) => setCompany(e.target.value)} />
        </Field>
        <Field label="Role">
          <Input required maxLength={200} value={role} onChange={(e) => setRole(e.target.value)} />
        </Field>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Stage">
          <select className={inputClass} value={stage} onChange={(e) => setStage(e.target.value as Stage)}>
            {STAGES.map((s) => (
              <option key={s} value={s}>
                {STAGE_LABELS[s]}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Applied on (optional)">
          <Input type="date" value={appliedOn} onChange={(e) => setAppliedOn(e.target.value)} />
        </Field>
      </div>
      <Field label="Job link (optional, https)">
        <Input type="url" maxLength={500} placeholder="https://" value={link} onChange={(e) => setLink(e.target.value)} />
      </Field>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" disabled={busy}>
        {busy ? "Saving…" : "Add application"}
      </Button>
    </form>
  );
}

function ApplicationBoard({ onChanged }: { onChanged: () => void }) {
  const apps = useApi(() => career.list<ApplicationData>({ kind: "application" }));
  const [error, setError] = useState("");
  const [adding, setAdding] = useState(false);
  const active = (apps.data ?? []).filter((a) => a.status !== "archived");
  const groups = groupByStage(active);

  async function move(item: DeptItem<ApplicationData>, stage: Stage) {
    setError("");
    try {
      await career.update<Partial<ApplicationData>>(item.id, { data: stageChange(item.data, stage, todayIndia()) });
      apps.reload();
      onChanged();
    } catch (err) {
      setError(message(err, "Could not move the application"));
    }
  }

  async function remove(item: DeptItem<ApplicationData>) {
    if (!window.confirm(`Delete "${item.title}"?`)) return;
    setError("");
    try {
      await career.remove(item.id);
      apps.reload();
      onChanged();
    } catch (err) {
      setError(message(err, "Could not delete the application"));
    }
  }

  return (
    <Card
      title="Applications"
      action={
        <Button variant="ghost" onClick={() => setAdding((a) => !a)}>
          {adding ? "Close" : "+ Add"}
        </Button>
      }
    >
      {adding && (
        <div className="mb-4 rounded-lg bg-background p-3">
          <AddApplication
            onAdded={() => {
              setAdding(false);
              apps.reload();
              onChanged();
            }}
          />
        </div>
      )}
      <ErrorText>{apps.error || error}</ErrorText>
      {apps.loading && !apps.data && <Spinner />}
      {apps.data && active.length === 0 && <Empty>No applications yet. Add the first job you are interested in.</Empty>}
      {active.length > 0 && (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
          {STAGES.map((stage) => (
            <div key={stage} className="flex min-w-0 flex-col gap-2 rounded-lg bg-background p-2">
              <div className="flex items-center justify-between px-1 text-xs font-medium text-muted">
                <span>{STAGE_LABELS[stage]}</span>
                <span className="tabular-nums">{groups[stage].length}</span>
              </div>
              {groups[stage].map((item) => (
                <div key={item.id} className="rounded-lg border border-border bg-surface p-2 text-sm">
                  <div className="font-medium break-words">{item.data.role}</div>
                  <div className="text-xs break-words text-muted">{item.data.company}</div>
                  {item.data.applied_on && <div className="mt-1 text-xs text-muted">Applied {item.data.applied_on}</div>}
                  {item.data.link && (
                    <a
                      href={item.data.link}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="mt-1 block truncate text-xs text-accent"
                    >
                      Job post ↗
                    </a>
                  )}
                  <div className="mt-2 flex items-center gap-1">
                    <select
                      aria-label={`Move ${item.title}`}
                      className={cx(inputClass, "py-1 text-xs")}
                      value={item.data.stage}
                      onChange={(e) => void move(item, e.target.value as Stage)}
                    >
                      {STAGES.map((s) => (
                        <option key={s} value={s}>
                          {STAGE_LABELS[s]}
                        </option>
                      ))}
                    </select>
                    <Button
                      variant="danger"
                      className="px-2 py-1 text-xs"
                      aria-label={`Delete ${item.title}`}
                      onClick={() => void remove(item)}
                    >
                      ✕
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}

function PipelineStats({ version }: { version: number }) {
  const pipeline = useApi(() => career.call<Pipeline>("GET", "/pipeline"), String(version));
  const p = pipeline.data;
  return (
    <Card title="Pipeline">
      <ErrorText>{pipeline.error}</ErrorText>
      {pipeline.loading && !p && <Spinner />}
      {p && (
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
          {STAGES.map((s) => (
            <Stat key={s} label={STAGE_LABELS[s]} value={p.counts[s]} />
          ))}
          <Stat
            label="Response rate"
            value={formatRate(p.response_rate)}
            hint={p.applied_or_later ? `${p.responses} of ${p.applied_or_later} applied` : "Nothing applied yet"}
          />
        </div>
      )}
    </Card>
  );
}

const SECTION_LABELS: Record<Section, string> = {
  summary: "Summary",
  experience: "Experience",
  education: "Education",
  skills: "Skills",
  projects: "Projects",
  achievements: "Achievements",
};

function ResumeBuilder() {
  const sections = useApi(() => career.list<ResumeSectionData>({ kind: "resume_section" }));
  const [version, setVersion] = useState(0);
  const resume = useApi(() => career.call<{ markdown: string; section_count: number }>("GET", "/resume"), String(version));
  const [section, setSection] = useState<Section>("summary");
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [order, setOrder] = useState(0);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);

  function refresh() {
    sections.reload();
    setVersion((v) => v + 1);
  }

  async function add(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await career.create<ResumeSectionData>({ kind: "resume_section", title, body, data: { section, order } });
      setTitle("");
      setBody("");
      refresh();
    } catch (err) {
      setError(message(err, "Could not save the section"));
    } finally {
      setBusy(false);
    }
  }

  async function remove(item: DeptItem<ResumeSectionData>) {
    if (!window.confirm(`Delete "${item.title}"?`)) return;
    try {
      await career.remove(item.id);
      refresh();
    } catch (err) {
      setError(message(err, "Could not delete the section"));
    }
  }

  async function copy() {
    if (!resume.data?.markdown) return;
    try {
      await navigator.clipboard.writeText(resume.data.markdown);
      setCopied(true);
    } catch {
      setError("Copy is not available in this browser");
    }
  }

  const sorted = [...(sections.data ?? [])]
    .filter((s) => s.status !== "archived")
    .sort(
      (a, b) =>
        SECTIONS.indexOf(a.data.section) - SECTIONS.indexOf(b.data.section) ||
        a.data.order - b.data.order ||
        a.id - b.id,
    );

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <Card title="Resume builder">
        <form onSubmit={add} className="flex flex-col gap-3">
          <div className="grid grid-cols-2 gap-3">
            <Field label="Section">
              <select className={inputClass} value={section} onChange={(e) => setSection(e.target.value as Section)}>
                {SECTIONS.map((s) => (
                  <option key={s} value={s}>
                    {SECTION_LABELS[s]}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Order (0 = first)">
              <Input type="number" min={0} max={1000} value={order} onChange={(e) => setOrder(Number(e.target.value))} />
            </Field>
          </div>
          <Field label="Heading">
            <Input
              required
              maxLength={300}
              placeholder="e.g. Data Analyst, Acme (2024–2026)"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </Field>
          <Field label="Details (Markdown: use - for bullet points)">
            <textarea rows={4} maxLength={20000} className={inputClass} value={body} onChange={(e) => setBody(e.target.value)} />
          </Field>
          <ErrorText>{error || sections.error}</ErrorText>
          <Button type="submit" disabled={busy}>
            {busy ? "Saving…" : "Add to resume"}
          </Button>
        </form>
        {sections.loading && !sections.data && <Spinner />}
        {sorted.length > 0 && (
          <ul className="mt-4 flex flex-col divide-y divide-border">
            {sorted.map((s) => (
              <li key={s.id} className="flex items-center gap-2 py-2 text-sm">
                <span className="shrink-0 rounded-full bg-accent-soft px-2 py-0.5 text-[11px] text-accent">
                  {SECTION_LABELS[s.data.section]} · {s.data.order}
                </span>
                <span className="min-w-0 flex-1 truncate">{s.title}</span>
                <Button variant="danger" className="px-2 py-1 text-xs" aria-label={`Delete ${s.title}`} onClick={() => void remove(s)}>
                  ✕
                </Button>
              </li>
            ))}
          </ul>
        )}
      </Card>
      <Card
        title="Preview"
        action={
          resume.data?.markdown ? (
            <Button variant="ghost" onClick={() => void copy()}>
              {copied ? "Copied" : "Copy Markdown"}
            </Button>
          ) : undefined
        }
      >
        <ErrorText>{resume.error}</ErrorText>
        {resume.loading && !resume.data && <Spinner />}
        {resume.data && !resume.data.markdown && <Empty>Add sections on the left to build your resume.</Empty>}
        {resume.data?.markdown && (
          <div className="min-w-0 overflow-x-auto">
            <Markdown>{resume.data.markdown}</Markdown>
          </div>
        )}
      </Card>
    </div>
  );
}

function InterviewPractice() {
  const notes = useApi(() => career.list<InterviewNoteData>({ kind: "interview_note" }));
  const [role, setRole] = useState("");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [reply, setReply] = useState<PracticeReply | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState<"" | "ask" | "feedback" | "save">("");

  async function ask(withAnswer: boolean) {
    setBusy(withAnswer ? "feedback" : "ask");
    setError("");
    try {
      const result = await career.call<PracticeReply>("POST", "/interview-practice", {
        role,
        ...(withAnswer ? { question, answer } : {}),
      });
      setReply(result);
      if (!withAnswer) {
        setQuestion(result.question);
        setAnswer("");
      }
    } catch (err) {
      setError(message(err, "Could not reach the interview coach"));
    } finally {
      setBusy("");
    }
  }

  async function save() {
    setBusy("save");
    setError("");
    try {
      const feedback = reply?.mode === "feedback" && reply.feedback ? `\n\nFeedback:\n${reply.feedback}` : "";
      await career.create<InterviewNoteData>({
        kind: "interview_note",
        title: question.slice(0, 300),
        data: { role, question, answer_notes: (answer + feedback).slice(0, 10000) },
      });
      notes.reload();
    } catch (err) {
      setError(message(err, "Could not save the note"));
    } finally {
      setBusy("");
    }
  }

  async function removeNote(id: number) {
    try {
      await career.remove(id);
      notes.reload();
    } catch (err) {
      setError(message(err, "Could not delete the note"));
    }
  }

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_20rem]">
      <Card title="Interview practice">
        <div className="flex flex-col gap-3">
          <Field label="Role you are preparing for">
            <Input maxLength={200} placeholder="e.g. Data analyst" value={role} onChange={(e) => setRole(e.target.value)} />
          </Field>
          <Button variant="ghost" disabled={!role.trim() || busy !== ""} onClick={() => void ask(false)}>
            {busy === "ask" ? "Thinking…" : "Ask me a question"}
          </Button>
          <Field label="Question">
            <textarea rows={2} maxLength={1000} className={inputClass} value={question} onChange={(e) => setQuestion(e.target.value)} />
          </Field>
          <Field label="Your answer">
            <textarea rows={5} maxLength={5000} className={inputClass} value={answer} onChange={(e) => setAnswer(e.target.value)} />
          </Field>
          <div className="flex flex-col gap-2 sm:flex-row">
            <Button
              className="flex-1"
              disabled={!role.trim() || !question.trim() || !answer.trim() || busy !== ""}
              onClick={() => void ask(true)}
            >
              {busy === "feedback" ? "Reviewing…" : "Get feedback"}
            </Button>
            <Button variant="ghost" disabled={!role.trim() || !question.trim() || busy !== ""} onClick={() => void save()}>
              {busy === "save" ? "Saving…" : "Save as note"}
            </Button>
          </div>
          <ErrorText>{error}</ErrorText>
          {reply?.notice && (
            <p className="rounded-lg bg-accent-soft p-3 text-xs text-warning" role="status">
              {reply.ai_connected ? "" : "Mock / offline AI: "}
              {reply.notice}
            </p>
          )}
          {reply?.mode === "feedback" && reply.feedback && (
            <div className="rounded-lg bg-background p-3">
              <div className="mb-1 text-xs font-medium text-muted">Feedback</div>
              <Markdown>{reply.feedback}</Markdown>
            </div>
          )}
        </div>
      </Card>
      <Card title="Saved notes" className="self-start">
        <ErrorText>{notes.error}</ErrorText>
        {notes.loading && !notes.data && <Spinner />}
        {notes.data?.length === 0 && <Empty>Practise a question and save it here.</Empty>}
        <ul className="flex flex-col divide-y divide-border">
          {notes.data?.map((n) => (
            <li key={n.id} className="py-2 text-sm">
              <div className="flex items-start gap-2">
                <div className="min-w-0 flex-1">
                  <div className="font-medium break-words">{n.data.question}</div>
                  <div className="text-xs text-muted">{n.data.role}</div>
                </div>
                <Button variant="danger" className="px-2 py-1 text-xs" aria-label={`Delete note ${n.title}`} onClick={() => void removeNote(n.id)}>
                  ✕
                </Button>
              </div>
              {n.data.answer_notes && (
                <details className="mt-1">
                  <summary className="cursor-pointer text-xs text-accent">Answer notes</summary>
                  <p className="mt-1 text-xs break-words whitespace-pre-wrap text-muted">{n.data.answer_notes}</p>
                </details>
              )}
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}

export default function CareerPage() {
  const [version, setVersion] = useState(0);
  return (
    <>
      <PageHeader title="Career" subtitle="Track applications, build your resume and practise interviews." />
      <div className="flex flex-col gap-4 px-4 pb-8 md:px-8">
        <PipelineStats version={version} />
        <ApplicationBoard onChanged={() => setVersion((v) => v + 1)} />
        <ResumeBuilder />
        <InterviewPractice />
      </div>
    </>
  );
}
