"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  FileText,
  FolderSearch,
  LayoutDashboard,
  ListChecks,
  LogOut,
  Settings,
  ShieldCheck,
  Video,
} from "lucide-react";
import { SafeVoiceLogo } from "@/components/brand/SafeVoiceLogo";
import { QuickExitButton } from "@/components/ui/QuickExitButton";
import { ThemeToggle } from "@/components/ui/ThemeToggle";
import { apiFetch } from "@/lib/api-client";
import { LanguageSwitcher } from "@/lib/i18n/I18nProvider";

const NAV_ITEMS = [
  { href: "/app", label: "Dashboard", icon: LayoutDashboard, perm: null },
  { href: "/app/incidents", label: "Incidents", icon: FolderSearch, perm: "incident.read" },
  { href: "/app/review", label: "Review Queue", icon: ListChecks, perm: "review.manage" },
  { href: "/app/capture", label: "Live Capture", icon: Video, perm: "evidence.read" },
  { href: "/app/collection", label: "OSINT Collection", icon: FolderSearch, perm: "collection.manage" },
  { href: "/app/reports", label: "Reports", icon: FileText, perm: "report.manage" },
  { href: "/app/admin", label: "Admin & Audit", icon: ShieldCheck, perm: "audit.read" },
  { href: "/app/settings", label: "Account Settings", icon: Settings, perm: null },
];

export default function RestrictedAppLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [authChecked, setAuthChecked] = useState(false);
  const [userInfo, setUserInfo] = useState<{ display_name: string; email: string; permissions: string[] } | null>(null);

  useEffect(() => {
    apiFetch<{ display_name: string; email: string; permissions: string[] }>("/auth/me")
      .then((u) => {
        setUserInfo(u);
        setAuthChecked(true);
      })
      .catch(() => {
        router.replace(`/login?next=${encodeURIComponent(pathname || "/app")}`);
      });
  }, [pathname, router]);

  async function handleLogout() {
    await apiFetch("/auth/logout", { method: "POST" }).catch(() => {});
    router.push("/login");
  }

  if (!authChecked) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[var(--sv-bg)] text-sm text-[var(--sv-ink-muted)]">
        Verifying staff session...
      </div>
    );
  }

  return (
    <div className="min-h-screen flex bg-[var(--sv-bg)] text-[var(--sv-ink)]">
      <aside className="w-60 shrink-0 border-r border-[var(--sv-border)] bg-[var(--sv-surface)] flex flex-col justify-between p-4">
        <div className="space-y-6">
          <Link href="/app" className="block">
            <SafeVoiceLogo variant="compact" />
          </Link>
          <nav aria-label="Restricted sidebar" className="space-y-1">
            {NAV_ITEMS.filter(
              (item) => !item.perm || (userInfo?.permissions || []).includes(item.perm),
            ).map((item) => {
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium ${
                    active
                      ? "bg-[#2949A6] text-[#EEF6FF] border border-[#6A93F8]/50 sv-glow-sm"
                      : "hover:bg-[var(--sv-surface-alt)] text-[var(--sv-ink-muted)] hover:text-[#EEF6FF]"
                  }`}
                >
                  <item.icon className="h-4 w-4" />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="space-y-3 pt-4 border-t border-[var(--sv-border)]">
          {userInfo && (
            <div className="rounded-lg bg-[var(--sv-bg)] border border-[var(--sv-border)] px-3 py-2 text-xs">
              <div className="font-bold text-[#EEF6FF] truncate">{userInfo.display_name}</div>
              <div className="text-[10px] text-[var(--sv-ink-muted)] truncate">{userInfo.email}</div>
            </div>
          )}
          <LanguageSwitcher />
          <ThemeToggle />
          <button
            type="button"
            onClick={handleLogout}
            className="w-full flex items-center gap-2 rounded-lg border border-[var(--sv-border)] px-3 py-2 text-xs font-semibold hover:bg-[var(--sv-surface-alt)]"
          >
            <LogOut className="h-3.5 w-3.5" /> Sign Out
          </button>
        </div>
      </aside>

      <main className="flex-1 p-6 max-w-[1600px]">
        <QuickExitButton floating />
        {children}
      </main>
    </div>
  );
}
