"use client";

import { useRouter } from "next/navigation";

import { PageHeader } from "@/components/app-shell";
import { AiRoutingSwitch, MemorySharingSwitch } from "@/components/setting-switch";
import { Button, Card } from "@/components/ui";
import { useAuth } from "@/lib/auth";

export default function SettingsPage() {
  const { user, logout } = useAuth();
  const router = useRouter();
  return (
    <>
      <PageHeader title="Settings" subtitle="Privacy and how MY SOUL AI decides where your questions go." />
      <div className="flex max-w-2xl flex-col gap-4 px-4 pb-8 md:px-8">
        <MemorySharingSwitch />
        <AiRoutingSwitch />
        <Card title="Account">
          <div className="flex items-center justify-between gap-3 text-sm">
            <span className="truncate text-muted">{user?.email}</span>
            <Button variant="ghost" onClick={() => void logout().then(() => router.replace("/login"))}>
              Log out
            </Button>
          </div>
        </Card>
      </div>
    </>
  );
}
