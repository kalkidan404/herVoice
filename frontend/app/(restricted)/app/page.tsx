"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api-client";

interface Summary {
  incidents_total: number;
  evidence_pending: number;
  collection_jobs: number;
  recording_sessions: number;
  reports_total: number;
}

export default function DashboardPage() {
  const [summary, setSummary] = useState<Summary | null>(null);

  useEffect(() => {
    apiFetch<Summary>("/dashboard/summary").then(setSummary).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Investigator Dashboard</h1>
          <p className="text-xs text-[var(--sv-ink-muted)]">What do we know, and how do we know it?</p>
        </div>
        <Link
          href="/app/capture"
          className="rounded-xl bg-[var(--sv-primary)] px-4 py-2 text-sm font-bold text-[var(--sv-on-primary)] sv-glow hover:bg-[var(--sv-primary-hover)] transition"
        >
          Start Live Screen Capture
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {[
          { label: "Incidents", val: summary?.incidents_total ?? "—" },
          { label: "Pending Review", val: summary?.evidence_pending ?? "—" },
          { label: "Collection Jobs", val: summary?.collection_jobs ?? "—" },
          { label: "Live Recordings", val: summary?.recording_sessions ?? "—" },
          { label: "Reports", val: summary?.reports_total ?? "—" },
        ].map((card) => (
          <div key={card.label} className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-4">
            <div className="text-xs font-semibold text-[var(--sv-ink-muted)]">{card.label}</div>
            <div className="mt-1 text-2xl font-bold text-[var(--sv-primary)]">{card.val}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
