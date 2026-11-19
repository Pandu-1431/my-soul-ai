import { PageHeader } from "@/components/app-shell";
import { Card } from "@/components/ui";

const STEPS = [
  "A department prepares the exact action (email, calendar event, post…)",
  "You see a precise preview here",
  "You approve once; the approval expires and is tied to that exact content",
  "MY SOUL AI performs it, checks the result and records it in the audit log",
];

export default function ApprovalsPage() {
  return (
    <>
      <PageHeader
        title="Approvals"
        subtitle="Nothing leaves MY SOUL AI on your behalf without your explicit approval."
      />
      <div className="px-4 pb-8 md:px-8">
        <Card title="Inbox">
          <p className="text-sm text-muted">
            No pending approvals. External actions are not connected yet; the approval engine
            arrives in phase M7, before any connector.
          </p>
          <ol className="mt-4 flex flex-col gap-2 text-sm">
            {STEPS.map((step, i) => (
              <li key={step} className="flex gap-3">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-accent-soft text-xs text-accent">
                  {i + 1}
                </span>
                {step}
              </li>
            ))}
          </ol>
        </Card>
      </div>
    </>
  );
}
