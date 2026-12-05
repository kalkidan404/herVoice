"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, BookOpen, Shield, FileText, HeartHandshake } from "lucide-react";
import { apiFetch } from "@/lib/api-client";
import { EmergencyCard } from "@/components/ui/EmergencyCard";

interface HomeData {
  stats: { stat_key: string; label: string; value: string; unit: string; source_url: string; source_publisher: string; source_date: string }[];
  featured_cases: { slug: string; title: string; country: string; case_kind: string; tfgbv_types: string[] }[];
  topics: { slug: string; title: string; summary: string }[];
  resources: { resource_key: string; name: string; resource_type: string; area: string; phone_public: string | null }[];
}

export default function HomePage() {
  const [data, setData] = useState<HomeData | null>(null);

  useEffect(() => {
    apiFetch<HomeData>("/public/home").then(setData).catch(() => setData(null));
  }, []);

  return (
    <div className="space-y-12 pb-16">
      {/* Hero with Bioluminescent Midnight Abyss -> Deep Indigo -> Sapphire gradient */}
      <section className="sv-gradient-hero border-b border-[var(--sv-border)] px-4 py-16 text-[#EEF6FF]">
        <div className="mx-auto max-w-6xl grid gap-8 md:grid-cols-12 items-center">
          <div className="md:col-span-8 space-y-5">
            <span className="inline-block rounded-full bg-[#2949A6]/40 border border-[#6A93F8]/40 px-3 py-1 text-xs font-semibold tracking-wide text-[#B8D4FF]">
              Safe, Human-Centered Support & Documentation
            </span>
            <h1 className="text-3xl font-bold leading-tight md:text-5xl text-[#EEF6FF]">
              Online abuse against women is real abuse. Learn, stay safe, get support, and report.
            </h1>
            <p className="max-w-2xl text-base text-[#B8D4FF]">
              You are not alone. SafeVoice helps you understand technology-facilitated gender-based violence,
              protect your accounts, find verified local support, and preserve evidence safely.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link
                href="/report"
                className="inline-flex items-center gap-2 rounded-xl bg-[#6A93F8] px-5 py-3 text-sm font-bold text-[#090E21] sv-glow hover:bg-[#84A6FF] transition"
              >
                Report an incident <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/support"
                className="inline-flex items-center gap-2 rounded-xl border border-[#6A93F8]/45 bg-[#15224B]/70 px-5 py-3 text-sm font-semibold text-[#EEF6FF] hover:border-[#6A93F8] sv-glow-sm transition"
              >
                Get support now
              </Link>
            </div>
          </div>
          <div className="md:col-span-4 flex justify-center">
            <div className="flex items-end gap-3 h-40 p-6 rounded-2xl bg-[#090E21]/55 border border-[#6A93F8]/35 sv-glow-sm">
              <div className="w-5 h-28 rounded-full sv-bar-outer" />
              <div className="w-6 h-32 rounded-full sv-bar-center" />
              <div className="w-5 h-28 rounded-full sv-bar-outer" />
            </div>
          </div>
        </div>
      </section>

      {/* Sourced Statistics */}
      {data && data.stats.length > 0 && (
        <section className="mx-auto max-w-6xl px-4">
          <h2 className="text-xl font-bold mb-4">Why this matters</h2>
          <div className="grid gap-4 md:grid-cols-3">
            {data.stats.map((s) => (
              <div key={s.stat_key} className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5">
                <div className="text-3xl font-extrabold text-[var(--sv-primary)]">{s.value}</div>
                <p className="mt-1 text-sm font-medium">{s.label}</p>
                <a
                  href={s.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-3 inline-block text-xs text-[var(--sv-ink-muted)] underline"
                >
                  Source: {s.source_publisher} ({s.source_date})
                </a>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Forms of online abuse */}
      <section className="mx-auto max-w-6xl px-4">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold">Forms of online abuse</h2>
          <Link href="/learn" className="text-sm font-semibold text-[var(--sv-primary)] hover:underline">
            View all 10 topics →
          </Link>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-5">
          {(data?.topics || []).slice(0, 10).map((t) => (
            <Link
              key={t.slug}
              href={`/learn/${t.slug}`}
              className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-4 hover:border-[var(--sv-primary)] transition"
            >
              <BookOpen className="h-4 w-4 text-[var(--sv-primary)] mb-2" />
              <div className="text-sm font-semibold">{t.title}</div>
            </Link>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section className="mx-auto max-w-6xl px-4">
        <h2 className="text-xl font-bold mb-4">How SafeVoice works</h2>
        <div className="grid gap-4 md:grid-cols-4">
          {[
            { icon: BookOpen, title: "1. Learn", desc: "Understand TFGBV patterns with plain-language, sourced guides." },
            { icon: Shield, title: "2. Protect", desc: "Follow step-by-step platform privacy and security checklists." },
            { icon: FileText, title: "3. Report", desc: "Submit anonymously with a one-time tracking code." },
            { icon: HeartHandshake, title: "4. Human Review", desc: "AI assists triage; trained human reviewers make every decision." },
          ].map((step) => (
            <div key={step.title} className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5">
              <step.icon className="h-5 w-5 text-[var(--sv-primary)] mb-2" />
              <h3 className="font-bold text-sm">{step.title}</h3>
              <p className="mt-1 text-xs text-[var(--sv-ink-muted)]">{step.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Emergency fallback */}
      <section className="mx-auto max-w-6xl px-4">
        <EmergencyCard />
      </section>
    </div>
  );
}
