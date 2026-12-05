"use client";

import React, { Suspense, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import Link from "next/link";
import { AlertTriangle, Check, Clock, Copy, ExternalLink, ShieldCheck, Users } from "lucide-react";
import { SAFETY_GUIDES } from "@/lib/safety-guides-library";
import { EmergencyCard } from "@/components/ui/EmergencyCard";

function SafetyGuideDetailContent() {
  const params = useParams<{ slug: string }>();
  const searchParams = useSearchParams();
  const fromFilter = searchParams.get("from");
  const backHref = fromFilter ? `/safety?platform=${encodeURIComponent(fromFilter)}` : "/safety";

  const guide = SAFETY_GUIDES.find((g) => g.slug === params?.slug);
  const [copied, setCopied] = useState(false);

  if (!guide) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12 space-y-4">
        <h1 className="text-2xl font-bold">Safety guide not found</h1>
        <Link href={backHref} className="text-sm font-semibold text-[var(--sv-primary)] underline">
          ← Return to Digital Safety Guides
        </Link>
      </div>
    );
  }

  function handleCopyLink() {
    if (typeof window !== "undefined" && navigator.clipboard) {
      navigator.clipboard.writeText(window.location.href).then(() => {
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      }).catch(() => {});
    }
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link href={backHref} className="text-xs font-semibold text-[var(--sv-primary)] hover:underline">
          ← Back to {fromFilter ? `${fromFilter.toUpperCase()} guides` : "all Digital Safety Guides"}
        </Link>
        <button
          type="button"
          onClick={handleCopyLink}
          className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--sv-border)] bg-[var(--sv-surface)] px-3 py-1.5 text-xs font-semibold hover:border-[var(--sv-primary)]"
        >
          {copied ? <Check className="h-3.5 w-3.5 text-[#1B6B3A]" /> : <Copy className="h-3.5 w-3.5" />}
          <span>{copied ? "Link copied" : "Copy guide link"}</span>
        </button>
      </div>

      <header className="space-y-3">
        <div className="flex flex-wrap items-center gap-3 text-xs font-semibold text-[var(--sv-primary)]">
          <span className="rounded-full bg-[var(--sv-surface-alt)] border border-[var(--sv-border)] px-2.5 py-0.5 uppercase">
            {guide.platform}
          </span>
          <span className="inline-flex items-center gap-1 text-[var(--sv-ink-muted)]">
            <Clock className="h-3.5 w-3.5" /> {guide.readingTime}
          </span>
          <span className="inline-flex items-center gap-1 text-[var(--sv-ink-muted)]">
            <Users className="h-3.5 w-3.5" /> {guide.audience}
          </span>
        </div>
        <h1 className="text-3xl font-bold">{guide.title}</h1>
        <p className="text-base text-[var(--sv-ink-muted)]">{guide.description}</p>
      </header>

      {/* Step-by-step instructions */}
      <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6 space-y-4">
        <h2 className="text-sm font-bold uppercase tracking-wide text-[var(--sv-primary)]">
          Step-by-Step Instructions
        </h2>
        <ol className="space-y-3">
          {guide.steps.map((step, idx) => (
            <li key={idx} className="flex items-start gap-3 text-sm leading-relaxed">
              <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[var(--sv-primary)] text-xs font-bold text-[var(--sv-on-primary)]">
                {idx + 1}
              </span>
              <span>{step}</span>
            </li>
          ))}
        </ol>
      </section>

      {/* Safety considerations */}
      <section className="rounded-xl border border-amber-400/40 bg-amber-500/10 p-5 text-amber-100 space-y-2">
        <h2 className="text-xs font-bold uppercase tracking-wide flex items-center gap-1.5">
          <AlertTriangle className="h-4 w-4" /> Safety Considerations
        </h2>
        <ul className="list-disc pl-5 text-sm space-y-1">
          {guide.safetyConsiderations.map((s) => <li key={s}>{s}</li>)}
        </ul>
      </section>

      {/* Evidence-preservation recommendations */}
      <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-2">
        <h2 className="text-xs font-bold uppercase tracking-wide text-[var(--sv-primary)] flex items-center gap-1.5">
          <ShieldCheck className="h-4 w-4" /> Evidence Preservation Tips
        </h2>
        <ul className="list-disc pl-5 text-sm space-y-1">
          {guide.evidenceTips.map((e) => <li key={e}>{e}</li>)}
        </ul>
      </section>

      {/* Official reference links & review date */}
      <footer className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface-alt)] p-5 space-y-3 text-xs">
        <div className="font-bold uppercase text-[var(--sv-primary)]">Official Platform Help References</div>
        <div className="flex flex-wrap gap-3">
          {guide.officialLinks.map((lnk) => (
            <a
              key={lnk.url}
              href={lnk.url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 font-semibold underline text-[var(--sv-primary)]"
            >
              {lnk.label} <ExternalLink className="h-3 w-3" />
            </a>
          ))}
        </div>
        <div className="text-[var(--sv-ink-muted)]">Last reviewed: {guide.lastReviewed}</div>
      </footer>

      <EmergencyCard compact />
    </div>
  );
}

export default function SafetyGuideDetailPage() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-3xl px-4 py-12 text-sm">Loading guide...</div>}>
      <SafetyGuideDetailContent />
    </Suspense>
  );
}
