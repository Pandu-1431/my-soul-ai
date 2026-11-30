"use client";

import { PageHeader } from "@/components/app-shell";
import { Card, cx, Empty, ErrorText, Spinner } from "@/components/ui";
import { api, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

const EVENT_STYLE: Record<string, string> = {
  "approval.executed": "text-success",
  "approval.failed": "text-danger",
  "approval.blocked": "text-danger",
};

export default function AuditPage() {
  const log = useApi(() => unwrap(api.GET("/api/audit", { params: { query: { limit: 200 } } })));
  return (
    <>
      <PageHeader title="Audit log" subtitle="Every approval step, in order. Entries can never be edited or deleted." />
      <div className="px-4 pb-8 md:px-8">
        <Card>
          {log.loading && !log.data && <Spinner />}
          <ErrorText>{log.error}</ErrorText>
          {log.data?.length === 0 && <Empty>No entries yet.</Empty>}
          <ol className="flex flex-col divide-y divide-border text-sm">
            {log.data?.map((entry) => (
              <li key={entry.id} className="flex flex-wrap items-baseline gap-x-3 gap-y-0.5 py-2">
                <span className="w-36 shrink-0 text-xs text-muted tabular-nums">
                  {new Date(entry.created_at).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" })}
                </span>
                <span className={cx("font-medium", EVENT_STYLE[entry.event])}>{entry.event}</span>
                {entry.approval_id && <span className="text-xs text-muted">#{entry.approval_id}</span>}
                <span className="text-xs text-muted">by {entry.actor}</span>
                {Object.keys(entry.details).length > 0 && (
                  <code className="text-xs text-muted">{JSON.stringify(entry.details)}</code>
                )}
              </li>
            ))}
          </ol>
        </Card>
      </div>
    </>
  );
}
