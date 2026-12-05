"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { EmergencyCard } from "@/components/ui/EmergencyCard";

interface ResourceItem {
  resource_key: string;
  name: string;
  description: string;
  resource_type: string;
  area: string;
  phone_public: string | null;
  website_url: string | null;
  verified_at: string | null;
  emergency_priority: boolean;
}

export default function SupportDirectoryPage() {
  const [resources, setResources] = useState<ResourceItem[]>([]);
  const [area, setArea] = useState("");

  useEffect(() => {
    const q = area ? `?area=${encodeURIComponent(area)}` : "";
    apiFetch<{ items: ResourceItem[] }>(`/public/resources${q}`).then((d) => setResources(d.items)).catch(() => {});
  }, [area]);

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 space-y-6">
      <EmergencyCard />
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold">Support & Resource Directory</h1>
          <p className="text-sm text-[var(--sv-ink-muted)]">
            Verified organizations and helplines. Information is checked regularly; contact organizations to confirm.
          </p>
        </div>
        <input
          type="text"
          value={area}
          onChange={(e) => setArea(e.target.value)}
          placeholder="Filter by area (e.g. Addis Ababa)"
          className="rounded-lg border border-[var(--sv-border)] bg-[var(--sv-surface)] px-3 py-2 text-sm"
        />
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        {resources.map((r) => (
          <div key={r.resource_key} className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase text-[var(--sv-primary)]">{r.resource_type}</span>
              <span className="text-xs text-[var(--sv-ink-muted)]">{r.area}</span>
            </div>
            <h2 className="text-lg font-bold">{r.name}</h2>
            <p className="text-sm text-[var(--sv-ink-muted)]">{r.description}</p>
            <div className="pt-2 flex flex-wrap gap-3 text-xs font-semibold">
              {r.phone_public && <a href={`tel:${r.phone_public}`} className="underline">Call: {r.phone_public}</a>}
              {r.website_url && <a href={r.website_url} target="_blank" rel="noopener noreferrer" className="underline">Website</a>}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
