"use client";

import Link from "next/link";

import { PageHeader } from "@/components/app-shell";
import { Card, ErrorText, Spinner } from "@/components/ui";
import { api, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

export default function DepartmentsPage() {
  const departments = useApi(() => unwrap(api.GET("/api/departments")));
  return (
    <>
      <PageHeader title="Departments" subtitle="Each department has its own workspace; chat routes questions to the right one." />
      <div className="grid gap-3 px-4 pb-8 sm:grid-cols-2 md:px-8 xl:grid-cols-3">
        {departments.loading && !departments.data && <Spinner />}
        <ErrorText>{departments.error}</ErrorText>
        {departments.data?.map((d) => (
          <Card key={d.id}>
            <div className="text-sm font-medium">{d.name}</div>
            <p className="mt-1 text-xs text-muted">{d.description}</p>
            <div className="mt-3 flex gap-3 text-xs">
              {d.has_workspace && (
                <Link href={d.id === "upsc" ? "/upsc" : `/d/${d.id}`} className="font-medium text-accent">
                  Open workspace →
                </Link>
              )}
              <Link href={`/chat?d=${d.id}`} className="text-muted hover:text-accent">
                Ask in chat
              </Link>
            </div>
          </Card>
        ))}
      </div>
    </>
  );
}
