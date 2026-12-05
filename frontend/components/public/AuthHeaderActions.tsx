"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { LayoutDashboard, LogIn, LogOut, Settings, UserPlus } from "lucide-react";
import { apiFetch } from "@/lib/api-client";
import { useI18n } from "@/lib/i18n/I18nProvider";

interface AuthUser {
  display_name: string;
  email: string;
}

export function AuthHeaderActions() {
  const { t } = useI18n();
  const router = useRouter();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [checked, setChecked] = useState(false);

  useEffect(() => {
    if (typeof document !== "undefined" && !document.cookie.includes("sv_csrf=")) {
      setUser(null);
      setChecked(true);
      return;
    }
    apiFetch<AuthUser>("/auth/me")
      .then((u) => setUser(u))
      .catch(() => setUser(null))
      .finally(() => setChecked(true));
  }, []);

  async function handleLogout() {
    await apiFetch("/auth/logout", { method: "POST" }).catch(() => {});
    setUser(null);
    router.refresh();
  }

  if (!checked || !user) {
    return (
      <div className="flex items-center gap-1.5 text-xs whitespace-nowrap">
        <Link
          href="/login"
          className="inline-flex items-center gap-1 rounded-lg border border-[var(--sv-border)] bg-[var(--sv-surface-alt)] px-2.5 py-1.5 font-semibold text-[#EEF6FF] hover:border-[var(--sv-primary)] transition"
        >
          <LogIn className="h-3.5 w-3.5 text-[#6A93F8]" />
          <span>{t.nav.login}</span>
        </Link>
        <Link
          href="/register"
          className="inline-flex items-center gap-1 rounded-lg bg-[var(--sv-primary)] px-2.5 py-1.5 font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] transition"
        >
          <UserPlus className="h-3.5 w-3.5" />
          <span>{t.nav.register}</span>
        </Link>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-1.5 text-xs whitespace-nowrap">
      <Link
        href="/app"
        className="inline-flex items-center gap-1 rounded-lg border border-[var(--sv-border)] bg-[var(--sv-surface-alt)] px-2.5 py-1.5 font-semibold text-[#EEF6FF] hover:border-[var(--sv-primary)]"
      >
        <LayoutDashboard className="h-3.5 w-3.5 text-[#6A93F8]" />
        <span>{t.nav.dashboard}</span>
      </Link>
      <Link
        href="/app/settings"
        aria-label={t.nav.settings}
        className="inline-flex items-center gap-1 rounded-lg border border-[var(--sv-border)] px-2.5 py-1.5 font-semibold text-[#B8D4FF] hover:border-[var(--sv-primary)] hover:text-[#EEF6FF]"
      >
        <Settings className="h-3.5 w-3.5" />
        <span className="hidden xl:inline">{user.display_name}</span>
      </Link>
      <button
        type="button"
        onClick={handleLogout}
        className="inline-flex items-center gap-1 rounded-lg border border-[var(--sv-border)] px-2.5 py-1.5 font-semibold text-[#B8D4FF] hover:border-rose-400/50 hover:text-rose-200"
      >
        <LogOut className="h-3.5 w-3.5" />
        <span className="hidden xl:inline">{t.nav.logout}</span>
      </button>
    </div>
  );
}
