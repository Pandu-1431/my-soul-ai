"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";

import { useAuth } from "@/lib/auth";

import { cx, Spinner } from "./ui";

const NAV = [
  { href: "/", label: "Home", icon: "◎" },
  { href: "/command", label: "Command", icon: "❖" },
  { href: "/chat", label: "Chat", icon: "✦" },
  { href: "/upsc", label: "UPSC", icon: "▲" },
  { href: "/research", label: "Research", icon: "◇" },
  { href: "/memories", label: "Memory", icon: "◆" },
  { href: "/approvals", label: "Approvals", icon: "✓" },
];

function isActive(pathname: string, href: string): boolean {
  return href === "/" ? pathname === "/" : pathname.startsWith(href);
}

/** Signed-in frame: sidebar on wide screens, bottom tab bar on phones. */
export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, loading, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !user) router.replace(`/login?next=${encodeURIComponent(pathname)}`);
  }, [loading, user, pathname, router]);

  // The page is always rendered (so Next.js can prerender it for instant navigation)
  // but stays hidden until the session is confirmed. Its data requests run in
  // parallel; if the session is missing they get 401 and redirect to /login.
  const signedIn = !loading && user !== null;

  return (
    <div className="flex min-h-dvh flex-1">
      {!signedIn && (
        <div className="fixed inset-0 z-20 flex items-center justify-center bg-background">
          <Spinner />
        </div>
      )}
      <aside className="sticky top-0 hidden h-dvh w-56 shrink-0 flex-col border-r border-border bg-surface p-4 md:flex">
        <div className="mb-6 text-lg font-semibold tracking-tight">MY SOUL AI</div>
        <nav className="flex flex-col gap-1">
          {NAV.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={cx(
                "flex items-center gap-3 rounded-lg px-3 py-2 text-sm",
                isActive(pathname, item.href)
                  ? "bg-accent-soft font-medium text-accent"
                  : "text-muted hover:bg-background hover:text-foreground",
              )}
            >
              <span aria-hidden>{item.icon}</span>
              {item.label}
            </Link>
          ))}
        </nav>
        <div className="mt-auto border-t border-border pt-4 text-xs text-muted">
          <Link href="/departments" className="mb-2 block text-foreground hover:text-accent">
            Departments
          </Link>
          <Link href="/settings" className="mb-2 block text-foreground hover:text-accent">
            Settings
          </Link>
          <div className="truncate">{user?.email}</div>
          <button
            onClick={() => void logout().then(() => router.replace("/login"))}
            className="mt-2 text-foreground hover:text-accent"
          >
            Log out
          </button>
        </div>
      </aside>

      <main className="min-w-0 flex-1 pb-20 md:pb-0" aria-hidden={!signedIn}>
        {children}
      </main>

      <nav className="fixed inset-x-0 bottom-0 z-10 flex border-t border-border bg-surface pb-[env(safe-area-inset-bottom)] md:hidden">
        {NAV.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className={cx(
              "flex flex-1 flex-col items-center gap-0.5 py-2 text-[11px]",
              isActive(pathname, item.href) ? "text-accent" : "text-muted",
            )}
          >
            <span aria-hidden className="text-base">
              {item.icon}
            </span>
            {item.label}
          </Link>
        ))}
      </nav>
    </div>
  );
}

export function PageHeader({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <header className="flex items-start gap-3 px-4 pt-6 pb-4 md:px-8">
      <div className="min-w-0 flex-1">
        <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-muted">{subtitle}</p>}
      </div>
      {/* Phones have no sidebar, so Settings lives in every page header there. */}
      <Link href="/settings" aria-label="Settings" className="rounded-lg p-2 text-lg text-muted hover:text-accent md:hidden">
        ⚙
      </Link>
    </header>
  );
}
