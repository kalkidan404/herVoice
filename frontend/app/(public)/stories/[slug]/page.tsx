"use client";

import React, { Suspense } from "react";
import { useParams, useSearchParams } from "next/navigation";
import Link from "next/link";
import { FICTIONAL_SCENARIOS } from "@/lib/scenarios-library";
import { ScenarioInteractivePlayer } from "@/components/public/ScenarioInteractivePlayer";
import { EmergencyCard } from "@/components/ui/EmergencyCard";

function ScenarioDetailContent() {
  const params = useParams<{ slug: string }>();
  const searchParams = useSearchParams();
  const from = searchParams.get("from");
  const backHref = from === "learn" ? "/learn#everyday-scenarios" : "/stories";
  const backLabel =
    from === "learn"
      ? "← Back to Learn & Everyday Scenarios"
      : "← Back to Everyday Scenarios";

  const scenario = FICTIONAL_SCENARIOS.find((s) => s.slug === params?.slug);

  if (!scenario) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12 space-y-4">
        <h1 className="text-2xl font-bold">Scenario not found</h1>
        <Link href={backHref} className="text-sm font-semibold text-[var(--sv-primary)] underline">
          {backLabel}
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 space-y-6">
      <Link href={backHref} className="text-xs font-semibold text-[var(--sv-primary)] hover:underline">
        {backLabel}
      </Link>

      <header className="space-y-3">
        <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-[var(--sv-primary)]">
          <span>Scenario {scenario.number} of {FICTIONAL_SCENARIOS.length}</span>
          <span>•</span>
          <span>Fictional Interactive Walkthrough</span>
        </div>
        <h1 className="text-3xl font-bold leading-tight">{scenario.title}</h1>
        <p className="text-base leading-relaxed text-[var(--sv-ink-muted)]">
          {scenario.summary}
        </p>
        <div className="flex flex-wrap gap-1.5 pt-1">
          {scenario.themes.map((theme) => (
            <span
              key={theme}
              className="rounded-full bg-[var(--sv-surface-alt)] border border-[var(--sv-border)] px-3 py-0.5 text-xs font-medium"
            >
              {theme}
            </span>
          ))}
        </div>
      </header>

      <ScenarioInteractivePlayer scenario={scenario} />

      <EmergencyCard compact />
    </div>
  );
}

export default function ScenarioDetailPage() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-4xl px-4 py-10 text-sm">Loading scenario...</div>}>
      <ScenarioDetailContent />
    </Suspense>
  );
}
