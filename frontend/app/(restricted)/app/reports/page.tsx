"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api-client";

interface ReportRow {
  report_ref: string;
  mode: string;
  pdf_sha256: string;
  created_at: string;
}

export default function ReportsPage() {
  const [reports, setReports] = useState<ReportRow[]>([]);
  const [evRefs, setEvRefs] = useState("");

  async function load() {
    const d = await apiFetch<{ items: ReportRow[] }>("/reports/evidence");
    setReports(d.items);
  }

  useEffect(() => {
    load().catch(() => {});
  }, []);

  async function handleGenerate(e: React.FormEvent) {
    e.preventDefault();
    const refs = evRefs.split(",").map((s) => s.trim()).filter(Boolean);
    if (refs.length === 0) return;
    await apiFetch("/reports/evidence", { method: "POST", body: JSON.stringify({ evidence_refs: refs }) });
    setEvRefs("");
    await load();
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Evidence Reports</h1>
      <form onSubmit={handleGenerate} className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 flex gap-3">
        <input
          type="text"
          value={evRefs}
          onChange={(e) => setEvRefs(e.target.value)}
          placeholder="Evidence Refs (comma-separated, e.g. EV-1234ABCD)"
          className="flex-1 rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3 py-2 text-sm font-mono"
        />
        <button type="submit" className="rounded-xl bg-[var(--sv-primary)] px-4 py-2 text-sm font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] transition">
          Generate PDF Report
        </button>
      </form>
      <div className="space-y-3">
        {reports.map((r) => (
          <div key={r.report_ref} className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="font-mono font-bold">{r.report_ref} ({r.mode})</div>
              <div className="font-mono text-xs text-[var(--sv-ink-muted)]">PDF SHA-256: {r.pdf_sha256}</div>
            </div>
            <a
              href={`/api/v1/reports/evidence/${r.report_ref}/download`}
              className="rounded-lg bg-[var(--sv-primary)] px-3 py-1.5 text-xs font-semibold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] transition"
            >
              Download PDF
            </a>
          </div>
        ))}
      </div>
    </div>
  );
}
