"use client";

import React, { useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { TFBGV_TYPES } from "@/lib/educational-library";
import { EmergencyCard } from "@/components/ui/EmergencyCard";

export default function TopicDetailPage() {
  const params = useParams<{ slug: string }>();
  const topic = TFBGV_TYPES.find((t) => t.slug === params?.slug);
  const [revealed, setRevealed] = useState(!topic?.contentWarning);

  if (!topic) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12 space-y-4">
        <h1 className="text-2xl font-bold">Topic not found</h1>
        <Link href="/learn" className="text-sm font-semibold text-[var(--sv-primary)] underline">
          ← Return to Learn about TFGBV
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 space-y-6">
      <Link href="/learn" className="text-xs font-semibold text-[var(--sv-primary)] hover:underline">
        ← Back to all TFGBV topics
      </Link>
      <h1 className="text-3xl font-bold">{topic.title}</h1>
      <p className="text-base text-[var(--sv-ink-muted)]">{topic.shortSummary}</p>

      {topic.contentWarning && !revealed ? (
        <div className="rounded-xl border border-amber-400/40 bg-amber-500/10 p-5 text-amber-100 space-y-3">
          <p className="text-sm font-semibold">Content Note: {topic.contentWarning}</p>
          <button
            type="button"
            onClick={() => setRevealed(true)}
            className="rounded-lg bg-[var(--sv-primary)] px-4 py-2 text-xs font-semibold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] transition"
          >
            Show content
          </button>
        </div>
      ) : (
        <div className="space-y-5">
          <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-2">
            <h2 className="text-xs font-bold uppercase tracking-wide text-[var(--sv-primary)]">Definition</h2>
            <p className="text-sm leading-relaxed">{topic.definition}</p>
          </section>

          <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-2">
            <h2 className="text-xs font-bold uppercase tracking-wide text-[var(--sv-primary)]">Realistic Example</h2>
            <p className="text-sm leading-relaxed">{topic.example}</p>
          </section>

          <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-2">
            <h2 className="text-xs font-bold uppercase tracking-wide text-[var(--sv-primary)]">Warning Signs</h2>
            <ul className="list-disc pl-5 text-sm space-y-1">
              {topic.warningSigns.map((s) => <li key={s}>{s}</li>)}
            </ul>
          </section>

          <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-2">
            <h2 className="text-xs font-bold uppercase tracking-wide text-[var(--sv-primary)]">Potential Impact</h2>
            <ul className="list-disc pl-5 text-sm space-y-1">
              {topic.potentialImpact.map((i) => <li key={i}>{i}</li>)}
            </ul>
          </section>

          <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-2">
            <h2 className="text-xs font-bold uppercase tracking-wide text-[var(--sv-primary)]">Recommended Safety Actions</h2>
            <ul className="list-disc pl-5 text-sm space-y-1">
              {topic.safetyActions.map((a) => <li key={a}>{a}</li>)}
            </ul>
          </section>

          <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-2">
            <h2 className="text-xs font-bold uppercase tracking-wide text-[var(--sv-primary)]">Evidence Preservation</h2>
            <ul className="list-disc pl-5 text-sm space-y-1">
              {topic.evidenceActions.map((e) => <li key={e}>{e}</li>)}
            </ul>
          </section>

          <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface-alt)] p-4 text-xs leading-relaxed">
            <strong>Context & Pattern Note:</strong> {topic.contextNote}
          </section>
        </div>
      )}

      <div className="flex flex-wrap gap-3 pt-2">
        <Link href="/safety" className="rounded-xl bg-[var(--sv-primary)] px-4 py-2 text-xs font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] transition">
          View Digital Safety Guides
        </Link>
        <Link href="/assistant" className="rounded-xl border border-[var(--sv-primary)] px-4 py-2 text-xs font-bold text-[var(--sv-primary)]">
          Ask AI Assistant about this
        </Link>
      </div>

      <EmergencyCard compact />
    </div>
  );
}
