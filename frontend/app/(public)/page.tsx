"use client";

import React from "react";
import Link from "next/link";
import { ArrowRight, BookOpen, Camera, HeartHandshake, MessageCircle, Shield, Sparkles } from "lucide-react";
import { EmergencyCard } from "@/components/ui/EmergencyCard";
import { useI18n } from "@/lib/i18n/I18nProvider";

export default function HomePage() {
  const { t } = useI18n();

  return (
    <div className="space-y-10 pb-14">
      {/* Clean, focused Hero */}
      <section className="sv-gradient-hero border-b border-[var(--sv-border)] px-4 py-14 text-[#EEF6FF]">
        <div className="mx-auto max-w-5xl space-y-6">
          <span className="inline-block rounded-full bg-[#2949A6]/40 border border-[#6A93F8]/40 px-3 py-1 text-xs font-semibold text-[#B8D4FF]">
            {t.home.badge}
          </span>
          <h1 className="text-3xl font-bold leading-tight md:text-5xl text-[#EEF6FF]">
            {t.home.headline}
          </h1>
          <p className="max-w-2xl text-base text-[#B8D4FF] leading-relaxed">
            {t.home.subheadline}
          </p>

          <div className="flex flex-wrap gap-3 pt-1">
            <Link
              href="/support"
              className="inline-flex items-center gap-2 rounded-xl bg-[#6A93F8] px-5 py-3 text-sm font-bold text-[#090E21] sv-glow hover:bg-[#84A6FF] transition"
            >
              <HeartHandshake className="h-4 w-4" />
              {t.home.primaryGetSupport}
            </Link>
            <Link
              href="/app/capture"
              className="inline-flex items-center gap-2 rounded-xl border border-[#6A93F8]/50 bg-[#15224B]/80 px-5 py-3 text-sm font-semibold text-[#EEF6FF] hover:border-[#6A93F8] sv-glow-sm transition"
            >
              <Camera className="h-4 w-4 text-[#6A93F8]" />
              {t.home.primaryCapture}
            </Link>
            <Link
              href="/learn"
              className="inline-flex items-center gap-2 rounded-xl border border-[var(--sv-border)] bg-[#090E21]/60 px-5 py-3 text-sm font-semibold text-[#B8D4FF] hover:border-[#6A93F8] hover:text-[#EEF6FF] transition"
            >
              {t.home.primaryLearn}
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          <p className="text-xs text-[#B8D4FF]/90">{t.home.privacyNote}</p>
        </div>
      </section>

      {/* Four clear, everyday cards */}
      <section className="mx-auto max-w-5xl px-4 grid gap-4 sm:grid-cols-2">
        <Link
          href="/learn"
          className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6 space-y-2 hover:border-[var(--sv-primary)] sv-glow-sm transition"
        >
          <BookOpen className="h-5 w-5 text-[#6A93F8]" />
          <h2 className="text-lg font-bold text-[#EEF6FF]">{t.home.cardLearnTitle}</h2>
          <p className="text-sm text-[var(--sv-ink-muted)] leading-relaxed">{t.home.cardLearnDesc}</p>
        </Link>

        <Link
          href="/stories"
          className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6 space-y-2 hover:border-[var(--sv-primary)] sv-glow-sm transition"
        >
          <Sparkles className="h-5 w-5 text-[#6A93F8]" />
          <h2 className="text-lg font-bold text-[#EEF6FF]">{t.home.cardScenariosTitle}</h2>
          <p className="text-sm text-[var(--sv-ink-muted)] leading-relaxed">{t.home.cardScenariosDesc}</p>
        </Link>

        <Link
          href="/safety"
          className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6 space-y-2 hover:border-[var(--sv-primary)] sv-glow-sm transition"
        >
          <Shield className="h-5 w-5 text-[#6A93F8]" />
          <h2 className="text-lg font-bold text-[#EEF6FF]">{t.home.cardSafetyTitle}</h2>
          <p className="text-sm text-[var(--sv-ink-muted)] leading-relaxed">{t.home.cardSafetyDesc}</p>
        </Link>

        <Link
          href="/assistant"
          className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6 space-y-2 hover:border-[var(--sv-primary)] sv-glow-sm transition"
        >
          <MessageCircle className="h-5 w-5 text-[#6A93F8]" />
          <h2 className="text-lg font-bold text-[#EEF6FF]">{t.home.cardAssistantTitle}</h2>
          <p className="text-sm text-[var(--sv-ink-muted)] leading-relaxed">{t.home.cardAssistantDesc}</p>
        </Link>
      </section>

      <section className="mx-auto max-w-5xl px-4">
        <EmergencyCard />
      </section>
    </div>
  );
}
