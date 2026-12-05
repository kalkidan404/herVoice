import React from "react";
import Link from "next/link";
import { AlertTriangle, BookOpen, CheckCircle2, ExternalLink, ShieldAlert, ShieldCheck } from "lucide-react";
import {
  DOCUMENTED_CASES,
  EVIDENCE_PRESERVATION_GUIDE,
  TFBGV_TYPES,
  UNDERSTANDING_TFGBV,
  WARNING_SIGNS_CHECKLIST,
} from "@/lib/educational-library";
import { EmergencyCard } from "@/components/ui/EmergencyCard";
import { EverydayScenariosSection } from "@/components/public/EverydayScenariosSection";

export default function LearnIndexPage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-10 space-y-14">
      {/* Header + In-page navigation */}
      <header className="space-y-4">
        <span className="inline-block rounded-full bg-[var(--sv-surface-alt)] border border-[var(--sv-border)] px-3 py-1 text-xs font-semibold text-[var(--sv-primary)]">
          Educational Resource Library
        </span>
        <h1 className="text-3xl font-bold md:text-4xl">Learn about Online Gender-Based Violence</h1>
        <p className="max-w-3xl text-base text-[var(--sv-ink-muted)] leading-relaxed">
          Plain-language information to help you understand technology-facilitated gender-based violence (TFGBV),
          recognize warning signs, preserve evidence safely, and explore documented real-world research.
        </p>
        <nav aria-label="Page sections" className="flex flex-wrap gap-2 pt-2">
          {[
            { href: "#understanding", label: "Understanding TFGBV" },
            { href: "#types", label: "Types of Online Abuse (11)" },
            { href: "#warning-signs", label: "Warning Signs" },
            { href: "#evidence", label: "Evidence Preservation" },
            { href: "#everyday-scenarios", label: "Everyday Scenarios (10)" },
            { href: "#cases", label: "Research Reports (5)" },
          ].map((item) => (
            <a
              key={item.href}
              href={item.href}
              className="rounded-full border border-[var(--sv-border)] bg-[var(--sv-surface)] px-3.5 py-1.5 text-xs font-semibold hover:border-[var(--sv-primary)]"
            >
              {item.label}
            </a>
          ))}
        </nav>
      </header>

      {/* A. Understanding TFGBV */}
      <section id="understanding" className="space-y-6">
        <h2 className="text-2xl font-bold">A. Understanding TFGBV</h2>
        <div className="grid gap-4 md:grid-cols-2">
          <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-2">
            <h3 className="text-sm font-bold text-[var(--sv-primary)]">What online gender-based violence means</h3>
            <p className="text-sm leading-relaxed">{UNDERSTANDING_TFGBV.whatItMeans}</p>
          </div>
          <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-2">
            <h3 className="text-sm font-bold text-[var(--sv-primary)]">How technology facilitates abuse</h3>
            <p className="text-sm leading-relaxed">{UNDERSTANDING_TFGBV.howTechFacilitates}</p>
          </div>
          <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-2">
            <h3 className="text-sm font-bold text-[var(--sv-primary)]">Online abuse and offline harm</h3>
            <p className="text-sm leading-relaxed">{UNDERSTANDING_TFGBV.onlineOfflineLink}</p>
          </div>
          <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-2">
            <h3 className="text-sm font-bold text-[var(--sv-primary)]">Why women and girls are disproportionately affected</h3>
            <p className="text-sm leading-relaxed">{UNDERSTANDING_TFGBV.whyDisproportionate}</p>
          </div>
        </div>

        <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface-alt)] p-5 space-y-3">
          <h3 className="text-sm font-bold text-[var(--sv-primary)]">How online abuse can affect daily life</h3>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {UNDERSTANDING_TFGBV.impacts.map((imp) => (
              <div key={imp.area} className="rounded-lg bg-[var(--sv-surface)] border border-[var(--sv-border)] p-3 space-y-1">
                <div className="text-xs font-bold">{imp.area}</div>
                <p className="text-xs text-[var(--sv-ink-muted)]">{imp.detail}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* B. Types of online gender-based violence */}
      <section id="types" className="space-y-5">
        <div>
          <h2 className="text-2xl font-bold">B. Types of Online Gender-Based Violence</h2>
          <p className="mt-1 text-sm text-[var(--sv-ink-muted)]">
            Not every disagreement or critical comment is gender-based violence. Context, repetition, power imbalance,
            and intent to intimidate or silence matter. Select any topic to read examples, warning signs, and actions.
          </p>
        </div>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {TFBGV_TYPES.map((t) => (
            <Link
              key={t.slug}
              href={`/learn/${t.slug}`}
              className="group rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 hover:border-[var(--sv-primary)] transition flex flex-col justify-between gap-3"
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <BookOpen className="h-4 w-4 text-[var(--sv-primary)]" />
                  {t.contentWarning && (
                    <span className="rounded bg-amber-500/15 border border-amber-400/40 px-2 py-0.5 text-[11px] font-semibold text-amber-200">
                      Content note
                    </span>
                  )}
                </div>
                <h3 className="text-base font-bold group-hover:text-[var(--sv-primary)]">{t.title}</h3>
                <p className="text-xs text-[var(--sv-ink-muted)] leading-relaxed">{t.shortSummary}</p>
              </div>
              <span className="text-xs font-semibold text-[var(--sv-primary)]">Read full guide →</span>
            </Link>
          ))}
        </div>
      </section>

      {/* C. Warning Signs */}
      <section id="warning-signs" className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6 space-y-4">
        <div className="flex items-center gap-2">
          <ShieldAlert className="h-5 w-5 text-[var(--sv-primary)]" />
          <h2 className="text-2xl font-bold">C. Recognizing Warning Signs</h2>
        </div>
        <p className="text-sm text-[var(--sv-ink-muted)]">
          If you recognize one or more of these patterns, you are not overreacting—support and safety planning can help.
        </p>
        <ul className="grid gap-3 md:grid-cols-2">
          {WARNING_SIGNS_CHECKLIST.map((sign) => (
            <li key={sign} className="flex items-start gap-2.5 rounded-xl bg-[var(--sv-surface-alt)] p-3.5 text-sm">
              <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-[var(--sv-primary)]" />
              <span>{sign}</span>
            </li>
          ))}
        </ul>
      </section>

      {/* D. Evidence Preservation */}
      <section id="evidence" className="space-y-5">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-5 w-5 text-[var(--sv-primary)]" />
          <h2 className="text-2xl font-bold">D. Preserving Evidence Safely</h2>
        </div>
        <div className="grid gap-5 md:grid-cols-2">
          <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-3">
            <h3 className="text-sm font-bold text-[#1B6B3A]">What to preserve</h3>
            <ul className="space-y-2 text-sm">
              {EVIDENCE_PRESERVATION_GUIDE.whatToPreserve.map((item) => (
                <li key={item} className="flex items-start gap-2">
                  <CheckCircle2 className="h-4 w-4 shrink-0 mt-0.5 text-[#1B6B3A]" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
          <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-3">
            <h3 className="text-sm font-bold text-[#B3261E]">What to avoid</h3>
            <ul className="space-y-2 text-sm">
              {EVIDENCE_PRESERVATION_GUIDE.whatToAvoid.map((item) => (
                <li key={item} className="flex items-start gap-2">
                  <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-[#B3261E]" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
        <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface-alt)] p-4 text-xs leading-relaxed">
          <strong>Important distinction:</strong> {EVIDENCE_PRESERVATION_GUIDE.integrityDistinction}
        </div>
      </section>

      {/* Everyday Scenarios (Fictional Interactive Scenarios) */}
      <EverydayScenariosSection backContext="learn" />

      {/* E. Documented Real-World Cases & Research Reports */}
      <section id="cases" className="space-y-5">
        <div>
          <h2 className="text-2xl font-bold">E. Documented Real-World Cases & Research</h2>
          <p className="mt-1 text-xs text-[var(--sv-ink-muted)]">
            Note: These summaries are drawn from published research and human-rights investigations for educational
            awareness. They do not replace legal advice.
          </p>
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          {DOCUMENTED_CASES.map((c) => (
            <article key={c.id} className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-semibold text-[var(--sv-primary)]">
                <span>{c.region} • {c.year}</span>
                <span className="rounded-full bg-[var(--sv-surface-alt)] px-2.5 py-0.5">{c.recordType}</span>
              </div>
              <h3 className="text-base font-bold">{c.title}</h3>
              <p className="text-xs leading-relaxed text-[var(--sv-ink-muted)]">{c.summary}</p>
              <div className="flex flex-wrap gap-1.5">
                {c.abuseTypes.map((t) => (
                  <span key={t} className="rounded border border-[var(--sv-border)] px-2 py-0.5 text-[11px]">
                    {t}
                  </span>
                ))}
              </div>
              <a
                href={c.sourceUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--sv-primary)] underline"
              >
                Source: {c.sourceName} <ExternalLink className="h-3 w-3" />
              </a>
            </article>
          ))}
        </div>
      </section>

      {/* Helpful callouts */}
      <section className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold">Have questions or need practical steps?</h2>
          <p className="text-xs text-[var(--sv-ink-muted)]">
            Ask our AI Awareness Assistant or explore step-by-step platform safety checklists.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Link href="/assistant" className="rounded-xl bg-[var(--sv-primary)] px-4 py-2 text-xs font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] transition">
            Ask AI Assistant
          </Link>
          <Link href="/safety" className="rounded-xl border border-[var(--sv-primary)] px-4 py-2 text-xs font-bold text-[var(--sv-primary)]">
            Digital Safety Guides
          </Link>
        </div>
      </section>

      <EmergencyCard compact />
    </div>
  );
}
