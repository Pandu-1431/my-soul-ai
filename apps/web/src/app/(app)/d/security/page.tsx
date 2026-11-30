"use client";

import Link from "next/link";
import { useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Button, Card, cx, Empty, ErrorText, Field, Input, Spinner, Stat } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { shortTime } from "@/lib/format";
import { useApi } from "@/lib/use-api";

import { CONFIRM_PHRASE, COUNT_LABELS, exportFilename, totalItems } from "./privacy";

type Session = Schemas["LoginSessionOut"];

function message(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

function Overview() {
  const overview = useApi(() => unwrap(api.GET("/api/d/security/overview")));
  const data = overview.data;
  return (
    <Card title="Privacy overview" action={overview.loading && data && <Spinner label="Updating" />}>
      {!data && overview.loading && <Spinner />}
      <ErrorText>{overview.error}</ErrorText>
      {data && (
        <div className="flex flex-col gap-4">
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <Stat label="Content items" value={totalItems(data.counts)} />
            <Stat label="Signed-in devices" value={data.active_sessions} />
            <Stat label="Waiting approvals" value={data.pending_approvals} />
            <Stat label="Audit entries" value={data.counts.audit_entries ?? 0} hint="kept forever" />
          </div>
          <ul className="flex flex-col gap-2 text-sm">
            <li className="flex items-start gap-2">
              <span aria-hidden className={data.share_memories_with_ai ? "text-warning" : "text-success"}>
                ●
              </span>
              <span>
                {data.share_memories_with_ai
                  ? "Saved memories are shared with the AI provider when relevant."
                  : "Saved memories stay private: they are never sent to the AI provider."}
              </span>
            </li>
            <li className="flex items-start gap-2">
              <span aria-hidden className="text-muted">
                ●
              </span>
              <span>
                {data.ai_routing
                  ? "AI routing is on: unclear questions are sent to the AI to pick a department."
                  : "AI routing is off: departments are chosen by keywords only."}
              </span>
            </li>
          </ul>
          <details className="text-sm">
            <summary className="cursor-pointer text-muted">What is stored</summary>
            <dl className="mt-2 grid grid-cols-[1fr_auto] gap-x-4 gap-y-1">
              {COUNT_LABELS.map(([key, label]) => (
                <div key={key} className="contents">
                  <dt className="text-muted">{label}</dt>
                  <dd className="text-right tabular-nums">{data.counts[key] ?? 0}</dd>
                </div>
              ))}
            </dl>
          </details>
          <div className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
            <Link href="/settings" className="text-accent">
              Privacy settings →
            </Link>
            <Link href="/approvals" className="text-accent">
              Approvals →
            </Link>
            <Link href="/audit" className="text-accent">
              Audit log →
            </Link>
          </div>
        </div>
      )}
    </Card>
  );
}

function Sessions({ onChanged }: { onChanged: () => void }) {
  const sessions = useApi(() => unwrap(api.GET("/api/d/security/sessions")));
  const [busy, setBusy] = useState<number | "others" | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const others = sessions.data?.filter((s) => !s.current).length ?? 0;

  async function signOut(s: Session) {
    setBusy(s.id);
    setError("");
    setNotice("");
    try {
      await unwrap(api.DELETE("/api/d/security/sessions/{session_id}", { params: { path: { session_id: s.id } } }));
      setNotice("That device has been signed out.");
    } catch (err) {
      setError(message(err, "Could not sign that device out"));
    } finally {
      setBusy(null);
      sessions.reload();
      onChanged();
    }
  }

  async function signOutOthers() {
    if (!window.confirm("Sign out every other device? You stay signed in here.")) return;
    setBusy("others");
    setError("");
    setNotice("");
    try {
      const { revoked } = await unwrap(api.POST("/api/d/security/sessions/revoke-others"));
      setNotice(revoked === 1 ? "1 device signed out." : `${revoked} devices signed out.`);
    } catch (err) {
      setError(message(err, "Could not sign out other devices"));
    } finally {
      setBusy(null);
      sessions.reload();
      onChanged();
    }
  }

  return (
    <Card
      title="Signed-in devices"
      action={
        others > 0 && (
          <Button variant="ghost" onClick={() => void signOutOthers()} disabled={busy !== null}>
            {busy === "others" ? "Signing out…" : "Sign out others"}
          </Button>
        )
      }
    >
      {!sessions.data && sessions.loading && <Spinner />}
      {sessions.data?.length === 0 && <Empty>No active sessions.</Empty>}
      <ul className="flex flex-col divide-y divide-border">
        {sessions.data?.map((s) => (
          <li key={s.id} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-2.5 text-sm">
            <div className="min-w-0 flex-1">
              <div className="font-medium">
                Session #{s.id}
                {s.current && (
                  <span className="ml-2 rounded-full bg-accent-soft px-2 py-0.5 text-xs text-accent">This device</span>
                )}
              </div>
              <div className="text-xs text-muted">
                Signed in {shortTime(s.created_at)} · last active {shortTime(s.last_seen_at)} · expires{" "}
                {new Date(s.expires_at).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}
              </div>
            </div>
            {s.current ? (
              <Link href="/settings" className="text-xs text-muted hover:text-accent">
                Log out in Settings
              </Link>
            ) : (
              <Button variant="danger" onClick={() => void signOut(s)} disabled={busy !== null}>
                {busy === s.id ? "Signing out…" : "Sign out"}
              </Button>
            )}
          </li>
        ))}
      </ul>
      {notice && <p className="mt-2 text-sm text-success">{notice}</p>}
      <ErrorText>{error || sessions.error}</ErrorText>
    </Card>
  );
}

function DownloadData() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function download() {
    setBusy(true);
    setError("");
    try {
      const { data, response } = await api.GET("/api/d/security/export", { parseAs: "blob" });
      if (!response.ok || !data) throw new ApiError(response.status, `Export failed (${response.status})`);
      const url = URL.createObjectURL(data);
      const link = document.createElement("a");
      link.href = url;
      link.download = exportFilename(response.headers.get("content-disposition"));
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) {
      setError(message(err, "Could not download your data. Check your connection."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title="Download my data">
      <p className="text-sm text-muted">
        One JSON file with everything stored for you: account and settings, memories, conversations, UPSC progress,
        research with sources and claims, department records, approvals and the audit log. Passwords and login tokens
        are never included.
      </p>
      <Button className="mt-3" onClick={() => void download()} disabled={busy}>
        {busy ? "Preparing…" : "Download my data"}
      </Button>
      <ErrorText>{error}</ErrorText>
    </Card>
  );
}

function DeleteEverything({ onDeleted }: { onDeleted: () => void }) {
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<Schemas["DeleteEverythingOut"] | null>(null);
  const ready = typed === CONFIRM_PHRASE;

  async function erase() {
    if (!ready) return;
    setBusy(true);
    setError("");
    try {
      setResult(
        await unwrap(api.POST("/api/d/security/delete-everything", { body: { confirm: CONFIRM_PHRASE } })),
      );
      setTyped("");
      onDeleted();
    } catch (err) {
      setError(message(err, "Nothing was deleted. Check your connection and try again."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title="Delete everything" className="border-danger/40">
      <div className="flex flex-col gap-3 text-sm">
        <p>
          Permanently deletes your memories, conversations, UPSC progress, research, department records and cancels
          waiting approvals. <strong>This cannot be undone.</strong> Download your data first if you may want it.
        </p>
        <p className="text-muted">
          Kept: your account and settings, signed-in devices, past approvals and the audit log (which can never be
          edited, and records this deletion).
        </p>
        <Field label={`Type ${CONFIRM_PHRASE} to confirm`}>
          <Input
            value={typed}
            onChange={(e) => setTyped(e.target.value)}
            autoComplete="off"
            spellCheck={false}
            placeholder={CONFIRM_PHRASE}
            aria-invalid={typed !== "" && !ready}
          />
        </Field>
        <Button
          className={cx("bg-danger text-white hover:opacity-90", !ready && "opacity-50")}
          onClick={() => void erase()}
          disabled={!ready || busy}
        >
          {busy ? "Deleting…" : "Delete all my data"}
        </Button>
        <ErrorText>{error}</ErrorText>
        {result && (
          <div role="status" className="rounded-lg bg-background p-3">
            <p className="font-medium text-success">Deleted {totalItems(result.deleted)} items.</p>
            <p className="mt-1 text-xs text-muted">
              {COUNT_LABELS.filter(([key]) => (result.deleted[key] ?? 0) > 0)
                .map(([key, label]) => `${label}: ${result.deleted[key]}`)
                .join(" · ") || "There was nothing to delete."}
            </p>
            <p className="mt-1 text-xs text-muted">Kept: {result.kept.join(", ")}.</p>
          </div>
        )}
      </div>
    </Card>
  );
}

export default function SecurityPage() {
  // Remount the overview after a deletion or sign-out so its numbers refresh.
  const [version, setVersion] = useState(0);
  return (
    <>
      <PageHeader
        title="Security, Privacy & Approvals"
        subtitle="See what is stored, which devices are signed in, take your data with you, or erase it."
      />
      <div className="grid gap-4 px-4 pb-8 md:px-8 lg:grid-cols-2">
        <div className="flex min-w-0 flex-col gap-4">
          <Overview key={version} />
          <Sessions onChanged={() => setVersion((v) => v + 1)} />
        </div>
        <div className="flex min-w-0 flex-col gap-4">
          <DownloadData />
          <DeleteEverything onDeleted={() => setVersion((v) => v + 1)} />
        </div>
      </div>
    </>
  );
}
