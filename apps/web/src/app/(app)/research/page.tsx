"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { type FormEvent, Suspense, useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Markdown } from "@/components/markdown";
import { Button, Card, cx, Empty, ErrorText, Input, Spinner } from "@/components/ui";
import { api, ApiError, unwrap } from "@/lib/api";
import { shortTime } from "@/lib/format";
import { useApi } from "@/lib/use-api";

// GET /api/research/reports/{id} returns free-form JSON; this mirrors app/research/store.py.
type Report = {
  id: number;
  question: string;
  answer: string;
  method: string;
  ai_connected: boolean;
  created_at: string;
  sources: { ref: string; title: string; url: string; provider: string; excerpt: string }[];
  claims: { id: number; text: string; status: Status; supporting: string[]; contradicting: string[] }[];
};
type Status = "confirmed" | "developing" | "disputed" | "unverified";

const LABELS: Record<Status, { text: string; className: string; rule: string }> = {
  confirmed: { text: "Confirmed", className: "bg-success/15 text-success", rule: "2+ different websites agree, none disagree" },
  developing: { text: "Developing", className: "bg-warning/15 text-warning", rule: "supported by one website only" },
  disputed: { text: "Disputed", className: "bg-danger/15 text-danger", rule: "sources disagree" },
  unverified: { text: "Unverified", className: "bg-border text-muted", rule: "no source supports it" },
};

function NewResearch({ onDone }: { onDone: (reportId: number | null) => void }) {
  const [question, setQuestion] = useState("");
  const [papers, setPapers] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const body = { question, limit: 3 };
      const result = (await unwrap(
        papers
          ? api.POST("/api/research/multi-verify", { body })
          : api.POST("/api/research/auto-verify", { body }),
      )) as { report_id?: number; status: string };
      if (result.status === "no_sources") setError("No usable sources found. Try different words.");
      setQuestion("");
      onDone(result.report_id ?? null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Research failed. Try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-3">
      <Input required maxLength={300} placeholder="e.g. Panchayati raj in India" value={question} onChange={(e) => setQuestion(e.target.value)} />
      <label className="flex items-center gap-2 text-sm text-muted">
        <input type="checkbox" checked={papers} onChange={(e) => setPapers(e.target.checked)} className="accent-accent" />
        Also search academic papers (OpenAlex)
      </label>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" disabled={busy}>
        {busy ? "Researching… (can take ~30 s)" : "Research"}
      </Button>
    </form>
  );
}

function ReportView({ id, onDeleted }: { id: number; onDeleted: () => void }) {
  const report = useApi(
    () => unwrap(api.GET("/api/research/reports/{report_id}", { params: { path: { report_id: id } } })) as Promise<Report>,
    String(id),
  );
  if (report.loading && !report.data) return <Spinner />;
  if (report.error) return <ErrorText>{report.error}</ErrorText>;
  const r = report.data;
  if (!r) return null;

  async function remove() {
    if (!window.confirm("Delete this research report?")) return;
    await api.DELETE("/api/research/reports/{report_id}", { params: { path: { report_id: id } } });
    onDeleted();
  }

  return (
    <div className="flex flex-col gap-4">
      <Card title={r.question} action={<Button variant="danger" onClick={() => void remove()}>Delete</Button>}>
        {!r.ai_connected && <p className="mb-2 text-xs text-warning">Mock AI: answer and claims are placeholders.</p>}
        <Markdown>{r.answer}</Markdown>
      </Card>

      <Card title="Claims">
        {r.claims.length === 0 ? (
          <Empty>No claims extracted{r.ai_connected ? "" : " (needs real AI)"}.</Empty>
        ) : (
          <ul className="flex flex-col gap-2">
            {r.claims.map((c) => (
              <li key={c.id} className="rounded-lg bg-background p-3 text-sm">
                <span className={cx("mr-2 rounded px-1.5 py-0.5 text-xs font-medium", LABELS[c.status].className)}>
                  {LABELS[c.status].text}
                </span>
                {c.text}
                <div className="mt-1 text-xs text-muted">
                  {c.supporting.length > 0 && `Supported by ${c.supporting.join(", ")}`}
                  {c.contradicting.length > 0 && ` · Contradicted by ${c.contradicting.join(", ")}`}
                </div>
              </li>
            ))}
          </ul>
        )}
        <details className="mt-3 text-xs text-muted">
          <summary className="cursor-pointer">How labels are decided</summary>
          <ul className="mt-2 flex flex-col gap-1">
            {(Object.keys(LABELS) as Status[]).map((s) => (
              <li key={s}>
                <b>{LABELS[s].text}</b>: {LABELS[s].rule}. Labels compare the sources only; nothing is independently verified.
              </li>
            ))}
          </ul>
        </details>
      </Card>

      <Card title="Sources">
        <ol className="flex flex-col gap-3 text-sm">
          {r.sources.map((s) => (
            <li key={s.ref}>
              <div className="font-medium">
                [{s.ref}]{" "}
                {s.url ? (
                  <a href={s.url} target="_blank" rel="noopener noreferrer" className="text-accent hover:underline">
                    {s.title}
                  </a>
                ) : (
                  s.title
                )}
                {s.provider && <span className="ml-2 text-xs text-muted">{s.provider}</span>}
              </div>
              <p className="mt-0.5 line-clamp-3 text-xs text-muted">{s.excerpt}</p>
            </li>
          ))}
        </ol>
      </Card>
    </div>
  );
}

function ResearchScreen() {
  const router = useRouter();
  const selected = Number(useSearchParams().get("r")) || null;
  const reports = useApi(() => unwrap(api.GET("/api/research/reports", { params: { query: { limit: 50 } } })));
  const open = (id: number | null) => {
    reports.reload();
    router.replace(id ? `/research?r=${id}` : "/research");
  };

  return (
    <>
      <PageHeader title="Research" subtitle="Find sources, compare them, and keep labelled findings." />
      <div className="grid gap-4 px-4 pb-8 md:px-8 lg:grid-cols-[20rem_1fr]">
        <div className="flex flex-col gap-4">
          <Card title="New research">
            <NewResearch onDone={open} />
          </Card>
          <Card title="Saved">
            {reports.data?.length === 0 && <Empty>Nothing saved yet.</Empty>}
            <ul className="flex flex-col">
              {reports.data?.map((r) => (
                <li key={r.id}>
                  <Link
                    href={`/research?r=${r.id}`}
                    className={cx(
                      "block rounded-lg px-2 py-2 text-sm",
                      r.id === selected ? "bg-accent-soft text-accent" : "hover:bg-background",
                    )}
                  >
                    <div className="truncate">{r.question}</div>
                    <div className="text-xs text-muted">{shortTime(r.created_at)}</div>
                  </Link>
                </li>
              ))}
            </ul>
          </Card>
        </div>
        {/* On phones an open report comes first; on wide screens it sits beside the list. */}
        <div className={cx(selected !== null && "order-first lg:order-none")}>
          {selected ? (
            <ReportView id={selected} onDeleted={() => open(null)} />
          ) : (
            <Empty>Pick a report or start new research.</Empty>
          )}
        </div>
      </div>
    </>
  );
}

export default function ResearchPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <ResearchScreen />
    </Suspense>
  );
}
