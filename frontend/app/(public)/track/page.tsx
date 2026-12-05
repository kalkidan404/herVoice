"use client";

import React, { useState } from "react";
import { apiFetch } from "@/lib/api-client";

export default function TrackPage() {
  const [publicRef, setPublicRef] = useState("");
  const [trackingCode, setTrackingCode] = useState("");
  const [statusData, setStatusData] = useState<{ status: string; last_updated_at: string; message: string } | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleTrack(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setStatusData(null);
    try {
      const res = await apiFetch<{ status: string; last_updated_at: string; message: string }>("/reports/track", {
        method: "POST",
        body: JSON.stringify({ public_ref: publicRef, tracking_code: trackingCode }),
      });
      setStatusData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid reference or tracking code");
    }
  }

  return (
    <div className="mx-auto max-w-xl px-4 py-12 space-y-6">
      <title>Form — SafeVoice</title>
      <h1 className="text-3xl font-bold">Track Your Report</h1>
      <form onSubmit={handleTrack} className="space-y-4 rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6">
        <input
          type="text"
          value={publicRef}
          onChange={(e) => setPublicRef(e.target.value)}
          placeholder="Public Reference (e.g. TFG-1234ABCD)"
          className="w-full rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3 py-2 text-sm"
          required
        />
        <input
          type="password"
          value={trackingCode}
          onChange={(e) => setTrackingCode(e.target.value)}
          placeholder="One-time Tracking Code"
          className="w-full rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3 py-2 text-sm"
          required
        />
        {error && <p className="text-sm text-[#B3261E] font-semibold">{error}</p>}
        <button type="submit" className="w-full rounded-xl bg-[var(--sv-primary)] py-2.5 text-sm font-bold text-[var(--sv-on-primary)] sv-glow hover:bg-[var(--sv-primary-hover)] transition">
          Check Status
        </button>
      </form>
      {statusData && (
        <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-2">
          <div className="text-sm font-bold">Status: {statusData.status}</div>
          <p className="text-xs text-[var(--sv-ink-muted)]">{statusData.message}</p>
          <p className="text-xs text-[var(--sv-ink-muted)]">Last updated: {statusData.last_updated_at}</p>
        </div>
      )}
    </div>
  );
}
