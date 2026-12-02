"use client";

import Link from "next/link";
import { useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Button, Card, cx, Empty, ErrorText, Spinner } from "@/components/ui";
import { api, type Schemas, unwrap } from "@/lib/api";
import { shortTime } from "@/lib/format";
import { useApi } from "@/lib/use-api";

import { Compose } from "./compose";

type Approval = Schemas["ApprovalOut"];

const STATUS_STYLE: Record<string, string> = {
  pending: "bg-accent-soft text-accent",
  executed: "bg-success/15 text-success",
  failed: "bg-danger/15 text-danger",
  rejected: "bg-border text-muted",
  expired: "bg-border text-muted",
  approved: "bg-warning/15 text-warning",
};

function minutesLeft(iso: string): number {
  return Math.max(0, Math.round((new Date(iso).getTime() - Date.now()) / 60000));
}

/** The approval API returns {detail: {code, message}} when it refuses. */
function refusal(error: unknown): string {
  const detail = (error as { detail?: { message?: string } } | undefined)?.detail;
  return detail?.message ?? "Could not complete that";
}

function PendingCard({ approval, onDone }: { approval: Approval; onDone: () => void }) {
  const [busy, setBusy] = useState<"approve" | "reject" | null>(null);
  const [error, setError] = useState("");

  async function decide(kind: "approve" | "reject") {
    setBusy(kind);
    setError("");
    const path = { params: { path: { approval_id: approval.id } } };
    const { error: refused, response } =
      kind === "approve"
        ? await api.POST("/api/approvals/{approval_id}/approve", {
            ...path,
            // Approval is bound to exactly the content shown on this card.
            body: { fingerprint: approval.fingerprint },
          })
        : await api.POST("/api/approvals/{approval_id}/reject", path);
    setBusy(null);
    if (!response.ok) setError(refusal(refused));
    onDone();
  }

  return (
    <li className="rounded-xl border border-border bg-surface p-4">
      <div className="text-sm font-medium">{approval.preview}</div>
      <div className="mt-1 text-xs text-muted">
        {approval.action_type}
        {approval.department_id && ` · from ${approval.department_id}`} · expires in{" "}
        {minutesLeft(approval.expires_at)} min · code <code>{approval.fingerprint.slice(0, 8)}</code>
      </div>
      <details className="mt-2 text-xs text-muted">
        <summary className="cursor-pointer">Exact content</summary>
        <pre className="mt-1 overflow-x-auto rounded-lg bg-background p-2">
          {JSON.stringify(approval.payload, null, 2)}
        </pre>
      </details>
      <ErrorText>{error}</ErrorText>
      <div className="mt-3 flex gap-2">
        <Button onClick={() => void decide("approve")} disabled={busy !== null}>
          {busy === "approve" ? "Running…" : "Approve & run"}
        </Button>
        <Button variant="ghost" onClick={() => void decide("reject")} disabled={busy !== null}>
          Reject
        </Button>
      </div>
    </li>
  );
}

export default function ApprovalsPage() {
  const pending = useApi(() => unwrap(api.GET("/api/approvals", { params: { query: { status: "pending" } } })));
  const history = useApi(() =>
    unwrap(api.GET("/api/approvals", { params: { query: { status: "all", limit: 30 } } })),
  );
  const refresh = () => {
    pending.reload();
    history.reload();
  };

  async function proposeTest() {
    await api.POST("/api/approvals", {
      body: {
        action_type: "memory.create",
        payload: { title: "Approval engine test", content: "Created only after I approved it.", type: "temporary" },
      },
    });
    refresh();
  }

  return (
    <>
      <PageHeader title="Approvals" subtitle="Nothing is done on your behalf without your explicit approval." />
      <div className="grid gap-4 px-4 pb-8 md:px-8 lg:grid-cols-[1fr_22rem]">
        <div className="flex flex-col gap-4">
          {pending.loading && !pending.data && <Spinner />}
          <ErrorText>{pending.error}</ErrorText>
          {pending.data?.length === 0 && (
            <Card>
              <Empty>No pending approvals.</Empty>
            </Card>
          )}
          <ul className="flex flex-col gap-3">
            {pending.data?.map((a) => (
              <PendingCard key={a.id} approval={a} onDone={refresh} />
            ))}
          </ul>
          <Card title="History" action={<Link href="/audit" className="text-xs text-accent">Audit log</Link>}>
            {history.data?.filter((a) => a.status !== "pending").length === 0 && <Empty>Nothing decided yet.</Empty>}
            <ul className="flex flex-col divide-y divide-border">
              {history.data
                ?.filter((a) => a.status !== "pending")
                .map((a) => (
                  <li key={a.id} className="flex items-start gap-3 py-2 text-sm">
                    <span className={cx("mt-0.5 rounded px-1.5 py-0.5 text-[11px]", STATUS_STYLE[a.status])}>{a.status}</span>
                    <span className="min-w-0 flex-1">{a.preview}</span>
                    <span className="shrink-0 text-xs text-muted">{shortTime(a.decided_at ?? a.created_at)}</span>
                  </li>
                ))}
            </ul>
          </Card>
        </div>
        <div className="flex flex-col gap-4 self-start">
        <Compose onProposed={refresh} />
        <Card title="How approvals work">
          <ol className="flex list-decimal flex-col gap-1.5 pl-4 text-sm text-muted">
            <li>A department prepares an exact action.</li>
            <li>You see a preview and its code here.</li>
            <li>Approving runs it once, only if the content still matches that code and it hasn&apos;t expired (30 min).</li>
            <li>The result is checked and every step is recorded in the audit log, which cannot be edited.</li>
          </ol>
          <Button variant="ghost" className="mt-4 w-full" onClick={() => void proposeTest()}>
            Try it: propose a test action
          </Button>
        </Card>
        </div>
      </div>
    </>
  );
}
