"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { StatusBadge } from "@/components/ui/StatusBadge";

interface JobRow {
  id: string;
  platform: string;
  target_url: string;
  status: string;
  mode: string;
  quota_units: number;
}

export default function CollectionPage() {
  const [jobs, setJobs] = useState<JobRow[]>([]);
  const [url, setUrl] = useState("https://www.youtube.com/watch?v=DEMO_VIDEO_01");
  const [platform, setPlatform] = useState("demo");

  async function load() {
    const d = await apiFetch<{ items: JobRow[] }>("/collection/jobs");
    setJobs(d.items);
  }

  useEffect(() => {
    load().catch(() => {});
  }, []);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    await apiFetch("/collection/jobs", {
      method: "POST",
      body: JSON.stringify({
        platform,
        target_type: "VIDEO",
        target_url: url,
        scope: { max_comments: 100 },
        mode: platform === "demo" ? "DEMO" : "REAL",
      }),
    });
    await load();
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Scoped OSINT Collection</h1>
      <form onSubmit={handleCreate} className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 flex flex-wrap gap-3">
        <select value={platform} onChange={(e) => setPlatform(e.target.value)} className="rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3 py-2 text-sm">
          <option value="demo">Demo Fixtures (DEMO)</option>
          <option value="youtube">YouTube Data API v3</option>
        </select>
        <input type="url" value={url} onChange={(e) => setUrl(e.target.value)} className="flex-1 rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3 py-2 text-sm" required />
        <button type="submit" className="rounded-xl bg-[var(--sv-primary)] px-4 py-2 text-sm font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] transition">
          Start Collection Job
        </button>
      </form>

      <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-[var(--sv-border)] text-xs uppercase text-[var(--sv-ink-muted)]">
            <tr>
              <th className="p-3">Platform</th>
              <th className="p-3">Target URL</th>
              <th className="p-3">Status</th>
              <th className="p-3">Mode</th>
            </tr>
          </thead>
          <tbody>
            {jobs.map((j) => (
              <tr key={j.id} className="border-b border-[var(--sv-border)] last:border-0">
                <td className="p-3 font-semibold">{j.platform}</td>
                <td className="p-3 text-xs font-mono">{j.target_url}</td>
                <td className="p-3"><StatusBadge status={j.status} /></td>
                <td className="p-3 text-xs">{j.mode}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
