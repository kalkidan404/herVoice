"use client";

import React, { Suspense, useMemo } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Clock, ShieldCheck } from "lucide-react";
import {
  GuidePlatform,
  PLATFORM_FILTERS,
  SAFETY_GUIDES,
} from "@/lib/safety-guides-library";
import { EmergencyCard } from "@/components/ui/EmergencyCard";

function SafetyGuidesContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const rawFilter = searchParams.get("platform") || "all";
  const activeFilter = PLATFORM_FILTERS.some((f) => f.key === rawFilter)
    ? (rawFilter as "all" | GuidePlatform)
    : "all";

  const filteredGuides = useMemo(() => {
    if (activeFilter === "all") return SAFETY_GUIDES;
    return SAFETY_GUIDES.filter((g) => g.platform === activeFilter);
  }, [activeFilter]);

  function selectFilter(key: "all" | GuidePlatform) {
    if (key === "all") {
      router.push("/safety", { scroll: false });
    } else {
      router.push(`/safety?platform=${key}`, { scroll: false });
    }
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 space-y-8">
      <header className="space-y-2">
        <span className="inline-block rounded-full bg-[var(--sv-surface-alt)] border border-[var(--sv-border)] px-3 py-1 text-xs font-semibold text-[var(--sv-primary)]">
          Practical Safety Checklists
        </span>
        <h1 className="text-3xl font-bold md:text-4xl">Digital Safety Guides</h1>
        <p className="max-w-2xl text-sm text-[var(--sv-ink-muted)] leading-relaxed">
          Step-by-step checklists to secure your accounts, report abuse, and preserve evidence safely.
          Select a platform below to filter guides.
        </p>
      </header>

      {/* Working Platform Filter Buttons */}
      <div role="group" aria-label="Filter guides by platform" className="flex flex-wrap items-center gap-2">
        {PLATFORM_FILTERS.map((f) => {
          const count =
            f.key === "all"
              ? SAFETY_GUIDES.length
              : SAFETY_GUIDES.filter((g) => g.platform === f.key).length;
          const isActive = activeFilter === f.key;
          return (
            <button
              key={f.key}
              type="button"
              aria-pressed={isActive}
              onClick={() => selectFilter(f.key)}
              className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-bold border transition ${
                isActive
                  ? "bg-[var(--sv-primary)] text-[var(--sv-on-primary)] border-[var(--sv-primary)] sv-glow-sm"
                  : "bg-[var(--sv-surface)] text-[var(--sv-ink)] border-[var(--sv-border)] hover:border-[var(--sv-primary)]"
              }`}
            >
              <span>{f.label}</span>
              <span
                className={`rounded-full px-1.5 py-0.2 text-[10px] ${
                  isActive ? "bg-[#090E21]/20 text-[#090E21]" : "bg-[var(--sv-surface-alt)] text-[var(--sv-ink-muted)]"
                }`}
              >
                {count}
              </span>
            </button>
          );
        })}
      </div>

      {/* Results count */}
      <div className="text-xs font-semibold text-[var(--sv-ink-muted)]">
        Showing {filteredGuides.length} {filteredGuides.length === 1 ? "guide" : "guides"}
        {activeFilter !== "all" ? ` for ${activeFilter.toUpperCase()}` : " across all platforms"}
      </div>

      {/* Guide Cards Grid */}
      {filteredGuides.length === 0 ? (
        <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-8 text-center space-y-3">
          <p className="text-sm font-semibold">No guides available for this filter yet.</p>
          <button
            type="button"
            onClick={() => selectFilter("all")}
            className="rounded-lg bg-[var(--sv-primary)] px-4 py-2 text-xs font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] transition"
          >
            Show all platforms
          </button>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {filteredGuides.map((g) => (
            <Link
              key={g.slug}
              href={`/safety/${g.slug}${activeFilter !== "all" ? `?from=${activeFilter}` : ""}`}
              className="group rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 hover:border-[var(--sv-primary)] transition flex flex-col justify-between gap-4"
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-bold uppercase text-[var(--sv-primary)]">{g.platform}</span>
                  <span className="inline-flex items-center gap-1 text-[var(--sv-ink-muted)]">
                    <Clock className="h-3 w-3" /> {g.readingTime}
                  </span>
                </div>
                <h2 className="text-base font-bold group-hover:text-[var(--sv-primary)]">{g.title}</h2>
                <p className="text-xs text-[var(--sv-ink-muted)] leading-relaxed">{g.description}</p>
              </div>
              <div className="flex items-center justify-between pt-2 border-t border-[var(--sv-border)] text-xs font-semibold text-[var(--sv-primary)]">
                <span className="inline-flex items-center gap-1">
                  <ShieldCheck className="h-3.5 w-3.5" /> {g.steps.length} steps
                </span>
                <span>Open guide →</span>
              </div>
            </Link>
          ))}
        </div>
      )}

      <EmergencyCard compact />
    </div>
  );
}

export default function SafetyGuidesPage() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-6xl px-4 py-12 text-sm">Loading safety guides...</div>}>
      <SafetyGuidesContent />
    </Suspense>
  );
}
