"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Camera, Menu, X } from "lucide-react";
import { SafeVoiceLogo } from "@/components/brand/SafeVoiceLogo";
import { AuthHeaderActions } from "@/components/public/AuthHeaderActions";
import { QuickExitButton } from "@/components/ui/QuickExitButton";
import { ThemeToggle } from "@/components/ui/ThemeToggle";
import { LanguageSwitcher, useI18n } from "@/lib/i18n/I18nProvider";

export default function PublicLayout({ children }: { children: React.ReactNode }) {
  const { t } = useI18n();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="min-h-screen flex flex-col bg-[var(--sv-bg)] text-[var(--sv-ink)] overflow-x-hidden">
      <header className="sticky top-0 z-40 border-b border-[var(--sv-border)] bg-[var(--sv-surface)]/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-2 px-3 sm:px-4 py-2.5">
          <Link href="/" className="shrink-0">
            <span className="sm:hidden">
              <SafeVoiceLogo variant="icon" />
            </span>
            <span className="hidden sm:inline-flex">
              <SafeVoiceLogo variant="compact" />
            </span>
          </Link>

          <nav aria-label="Public navigation" className="hidden lg:flex items-center gap-2.5 xl:gap-3.5 text-xs font-medium whitespace-nowrap">
            <Link href="/learn" className="hover:text-[var(--sv-primary)]">{t.nav.learn}</Link>
            <Link href="/stories" className="hover:text-[var(--sv-primary)]">{t.nav.scenarios}</Link>
            <Link href="/safety" className="hover:text-[var(--sv-primary)]">{t.nav.safety}</Link>
            <Link href="/support" className="hover:text-[var(--sv-primary)]">{t.nav.support}</Link>
            <Link href="/assistant" className="hover:text-[var(--sv-primary)]">{t.nav.assistant}</Link>
            <Link
              href="/app/capture"
              className="inline-flex items-center gap-1 rounded-lg border border-[var(--sv-border)] bg-[var(--sv-surface-alt)] px-2.5 py-1.5 font-semibold text-[var(--sv-accent)] hover:border-[var(--sv-primary)] sv-glow-sm transition"
            >
              <Camera className="h-3.5 w-3.5" /> {t.nav.capture}
            </Link>
          </nav>

          <div className="flex shrink-0 items-center gap-1.5">
            <LanguageSwitcher />
            <div className="hidden md:flex items-center gap-1.5">
              <AuthHeaderActions />
              <span className="hidden xl:inline-flex">
                <ThemeToggle />
              </span>
            </div>
            <QuickExitButton />
            <button
              type="button"
              onClick={() => setMobileOpen((o) => !o)}
              aria-label="Toggle navigation menu"
              className="lg:hidden rounded-lg border border-[var(--sv-border)] p-1.5 text-[#EEF6FF] shrink-0"
            >
              {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {mobileOpen && (
          <div className="lg:hidden border-t border-[var(--sv-border)] bg-[var(--sv-surface)] px-4 py-3 space-y-2 text-sm">
            <div className="grid grid-cols-2 gap-2">
              <Link href="/learn" onClick={() => setMobileOpen(false)} className="rounded-lg bg-[var(--sv-bg)] px-3 py-2">{t.nav.learn}</Link>
              <Link href="/stories" onClick={() => setMobileOpen(false)} className="rounded-lg bg-[var(--sv-bg)] px-3 py-2">{t.nav.scenarios}</Link>
              <Link href="/safety" onClick={() => setMobileOpen(false)} className="rounded-lg bg-[var(--sv-bg)] px-3 py-2">{t.nav.safety}</Link>
              <Link href="/support" onClick={() => setMobileOpen(false)} className="rounded-lg bg-[var(--sv-bg)] px-3 py-2">{t.nav.support}</Link>
              <Link href="/assistant" onClick={() => setMobileOpen(false)} className="rounded-lg bg-[var(--sv-bg)] px-3 py-2">{t.nav.assistant}</Link>
              <Link href="/app/capture" onClick={() => setMobileOpen(false)} className="rounded-lg bg-[var(--sv-bg)] px-3 py-2">{t.nav.capture}</Link>
            </div>
            <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-[var(--sv-border)]">
              <AuthHeaderActions />
              <ThemeToggle />
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">{children}</main>

      <footer className="border-t border-[var(--sv-border)] bg-[var(--sv-surface)] py-8 text-sm text-[var(--sv-ink-muted)]">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 md:flex-row md:items-center md:justify-between">
          <div>
            <SafeVoiceLogo variant="compact" />
            <p className="mt-1 text-xs">
              {t.support.emergencyBody}
            </p>
          </div>
          <div className="flex flex-wrap gap-4 text-xs font-medium">
            <Link href="/about" className="hover:underline">About &amp; AI Transparency</Link>
            <Link href="/privacy" className="hover:underline">Privacy &amp; Data Retention</Link>
            <Link href="/track" className="hover:underline">Track a Report</Link>
            <Link href="/login" className="hover:underline">{t.nav.login}</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
