import React from "react";
import Link from "next/link";
import { Camera } from "lucide-react";
import { SafeVoiceLogo } from "@/components/brand/SafeVoiceLogo";
import { AuthHeaderActions } from "@/components/public/AuthHeaderActions";
import { QuickExitButton } from "@/components/ui/QuickExitButton";
import { ThemeToggle } from "@/components/ui/ThemeToggle";

export default function PublicLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen flex flex-col bg-[var(--sv-bg)] text-[var(--sv-ink)] overflow-x-hidden">
      <header className="sticky top-0 z-40 border-b border-[var(--sv-border)] bg-[var(--sv-surface)]/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3">
          <Link href="/" className="shrink-0">
            <SafeVoiceLogo variant="primary" />
          </Link>
          <nav aria-label="Public navigation" className="hidden lg:flex items-center gap-3.5 text-xs xl:text-sm font-medium whitespace-nowrap">
            <Link href="/learn" className="hover:text-[var(--sv-primary)]">Learn</Link>
            <Link href="/stories" className="hover:text-[var(--sv-primary)]">Everyday Scenarios</Link>
            <Link href="/safety" className="hover:text-[var(--sv-primary)]">Stay Safe</Link>
            <Link href="/support" className="hover:text-[var(--sv-primary)]">Get Support</Link>
            <Link href="/assistant" className="hover:text-[var(--sv-primary)]">Assistant</Link>
            <Link href="/track" className="hover:text-[var(--sv-primary)]">Track</Link>
            <Link
              href="/app/capture"
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--sv-border)] bg-[var(--sv-surface-alt)] px-2.5 py-1.5 font-semibold text-[var(--sv-accent)] hover:border-[var(--sv-primary)] sv-glow-sm transition"
            >
              <Camera className="h-3.5 w-3.5" /> Capture
            </Link>
            <Link
              href="/report"
              className="rounded-lg bg-[var(--sv-primary)] px-3 py-1.5 font-semibold text-[var(--sv-on-primary)] sv-glow hover:bg-[var(--sv-primary-hover)] transition"
            >
              Report
            </Link>
          </nav>
          <div className="flex shrink-0 items-center gap-2">
            <AuthHeaderActions />
            <ThemeToggle />
            <QuickExitButton />
          </div>
        </div>
      </header>

      <main className="flex-1">{children}</main>

      <footer className="border-t border-[var(--sv-border)] bg-[var(--sv-surface)] py-8 text-sm text-[var(--sv-ink-muted)]">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 md:flex-row md:items-center md:justify-between">
          <div>
            <SafeVoiceLogo variant="compact" />
            <p className="mt-1 text-xs">
              Emergency in Ethiopia: Call <strong>991</strong> (Police). SafeVoice is not an emergency service.
            </p>
          </div>
          <div className="flex flex-wrap gap-4 text-xs font-medium">
            <Link href="/about" className="hover:underline">About & AI Transparency</Link>
            <Link href="/privacy" className="hover:underline">Privacy & Data Retention</Link>
            <Link href="/track" className="hover:underline">Track a Report</Link>
            <Link href="/login" className="hover:underline">Staff Sign In</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
