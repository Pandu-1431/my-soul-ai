"use client";

import Link from "next/link";

import { PageHeader } from "@/components/app-shell";
import { Card, Empty, ErrorText, Spinner, Stat } from "@/components/ui";
import { api, unwrap } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { percent, plural, shortTime } from "@/lib/format";
import { useApi } from "@/lib/use-api";

type Analytics = {
  practice: { attempts: number; accuracy_percent: number | null };
  topics: { total: number; completed: number };
  revisions: { pending: number; overdue: number };
};
type Plan = { tasks: { priority: number; subject: string; topic: string; reason: string }[] };

export default function HomePage() {
  const { user } = useAuth();
  const home = useApi(async () => {
    const [conversations, memories, departments, analytics, plan] = await Promise.all([
      unwrap(api.GET("/api/conversations", { params: { query: { limit: 5 } } })),
      unwrap(api.GET("/api/memories", { params: { query: { limit: 100 } } })),
      unwrap(api.GET("/api/departments")),
      unwrap(api.GET("/api/upsc/analytics")) as Promise<Analytics>,
      unwrap(api.GET("/api/upsc/study-plan", { params: { query: { limit: 3 } } })) as Promise<Plan>,
    ]);
    return { conversations, memories, departments, analytics, plan };
  });

  return (
    <>
      <PageHeader
        title={`Welcome back${user?.display_name ? `, ${user.display_name}` : ""}`}
        subtitle="Your central brain, departments and UPSC 2027 preparation."
      />
      <div className="grid gap-4 px-4 pb-8 md:grid-cols-2 md:px-8 xl:grid-cols-3">
        {home.loading && <Spinner />}
        <ErrorText>{home.error}</ErrorText>
        {home.data && (
          <>
            <Card title="UPSC at a glance" action={<Link href="/upsc" className="text-xs text-accent">Open</Link>}>
              <div className="grid grid-cols-2 gap-2">
                <Stat label="Accuracy" value={percent(home.data.analytics.practice.accuracy_percent)} hint={plural(home.data.analytics.practice.attempts, "attempt")} />
                <Stat label="Topics done" value={`${home.data.analytics.topics.completed}/${home.data.analytics.topics.total}`} />
                <Stat label="Revisions due" value={home.data.analytics.revisions.pending} />
                <Stat label="Overdue" value={home.data.analytics.revisions.overdue} />
              </div>
            </Card>

            <Card title="Today's focus">
              <ul className="flex flex-col gap-2">
                {home.data.plan.tasks.map((task) => (
                  <li key={`${task.subject}-${task.topic}`} className="rounded-lg bg-background p-3 text-sm">
                    <div className="font-medium">
                      {task.subject} · {task.topic}
                    </div>
                    <div className="text-xs text-muted">{task.reason}</div>
                  </li>
                ))}
              </ul>
            </Card>

            <Card title="Recent conversations" action={<Link href="/chat" className="text-xs text-accent">New chat</Link>}>
              {home.data.conversations.length === 0 ? (
                <Empty>No conversations yet.</Empty>
              ) : (
                <ul className="flex flex-col divide-y divide-border">
                  {home.data.conversations.map((c) => (
                    <li key={c.id}>
                      <Link href={`/chat?c=${c.id}`} className="flex items-center justify-between gap-3 py-2 text-sm hover:text-accent">
                        <span className="truncate">{c.title}</span>
                        <span className="shrink-0 text-xs text-muted">{shortTime(c.updated_at)}</span>
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            <Card title="Memory" action={<Link href="/memories" className="text-xs text-accent">Manage</Link>}>
              <Stat label="Saved memories" value={home.data.memories.length} hint="Used to personalise answers" />
            </Card>

            <Card
              title="Departments"
              className="md:col-span-2"
              action={<Link href="/departments" className="text-xs text-accent">All workspaces</Link>}
            >
              <div className="flex flex-wrap gap-2">
                {home.data.departments.map((d) => (
                  <Link
                    key={d.id}
                    href={d.has_workspace ? (d.id === "upsc" ? "/upsc" : `/d/${d.id}`) : `/chat?d=${d.id}`}
                    title={d.description}
                    className="rounded-full border border-border px-3 py-1 text-xs hover:border-accent hover:text-accent"
                  >
                    {d.name}
                  </Link>
                ))}
              </div>
            </Card>
          </>
        )}
      </div>
    </>
  );
}
