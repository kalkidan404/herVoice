import React from "react";
import Link from "next/link";
import { ArrowRight, MessageSquare, Sparkles } from "lucide-react";
import {
  EVERYDAY_SCENARIOS_INTRO,
  EVERYDAY_SCENARIOS_TITLE,
  FICTIONAL_NOTICE,
  FICTIONAL_SCENARIOS,
} from "@/lib/scenarios-library";

export function EverydayScenariosSection({
  backContext = "learn",
}: {
  backContext?: "learn" | "stories";
}) {
  return (
    <section id="everyday-scenarios" className="space-y-6">
      <div className="rounded-2xl sv-gradient-hero border border-[var(--sv-border)] p-6 md:p-8 text-[#EEF6FF] space-y-3">
        <div className="inline-flex items-center gap-2 rounded-full bg-[#090E21]/60 border border-[#6A93F8]/35 px-3 py-1 text-xs font-semibold text-[#B8D4FF]">
          <Sparkles className="h-3.5 w-3.5 text-[#6A93F8]" />
          <span>Interactive Fictional Scenarios</span>
        </div>
        <h2 className="text-2xl font-bold md:text-3xl text-[#EEF6FF]">
          {EVERYDAY_SCENARIOS_TITLE}
        </h2>
        <p className="max-w-3xl text-sm text-[#B8D4FF] leading-relaxed">
          {EVERYDAY_SCENARIOS_INTRO}
        </p>
      </div>

      <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface-alt)] p-4 text-xs leading-relaxed text-[var(--sv-ink)]">
        <strong>Fictional Content Notice:</strong> {FICTIONAL_NOTICE}
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        {FICTIONAL_SCENARIOS.map((scenario) => (
          <article
            key={scenario.slug}
            className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6 flex flex-col justify-between gap-4 hover:border-[var(--sv-primary)] transition"
          >
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <span className="font-bold text-[var(--sv-primary)]">
                  Scenario {scenario.number} • Fictional
                </span>
                <span className="inline-flex items-center gap-1 rounded-full bg-[var(--sv-surface-alt)] border border-[var(--sv-border)] px-2.5 py-0.5 text-[11px] font-medium text-[var(--sv-ink-muted)]">
                  <MessageSquare className="h-3 w-3" />
                  {scenario.syntheticContext.platformLabel}
                </span>
              </div>

              <h3 className="text-lg font-bold leading-snug">{scenario.title}</h3>
              <p className="text-sm leading-relaxed text-[var(--sv-ink-muted)]">
                {scenario.summary}
              </p>

              <div className="flex flex-wrap gap-1.5">
                {scenario.themes.map((theme) => (
                  <span
                    key={theme}
                    className="rounded-full bg-[var(--sv-surface-alt)] border border-[var(--sv-border)] px-2.5 py-0.5 text-[11px] font-medium"
                  >
                    {theme}
                  </span>
                ))}
              </div>
            </div>

            <div className="pt-3 border-t border-[var(--sv-border)] flex flex-wrap items-center justify-between gap-3">
              <span className="text-xs text-[var(--sv-ink-muted)]">
                Interactive decision walkthrough + Let&apos;s Talk About It
              </span>
              <Link
                href={`/stories/${scenario.slug}?from=${backContext}`}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--sv-primary)] px-4 py-2 text-xs font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] transition"
              >
                Explore Scenario <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
