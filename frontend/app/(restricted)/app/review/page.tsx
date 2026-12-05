"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api-client";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { StatusBadge } from "@/components/ui/StatusBadge";

interface QueueItem {
  id: string;
  evidence_ref: string;
  status: string;
  mode: string;
  created_at: string;
}

export default function ReviewQueuePage() {
  const [items, setItems] = useState<QueueItem[]>([]);

  useEffect(() => {
    apiFetch<{ items: QueueItem[] }>("/review/queue").then((d) => setItems(d.items)).catch(() => {});
  }, []);

  const hasDemo = items.some((i) => i.mode === "DEMO");

  return (
    <div className="space-y-4">
      {hasDemo && <DemoBanner />}
      <h1 className="text-2xl font-bold">Human Review Queue</h1>
      <div className="overflow-x-auto rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)]">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-[var(--sv-border)] text-xs uppercase text-[var(--sv-ink-muted)]">
            <tr>
              <th className="p-3">Evidence Ref</th>
              <th className="p-3">Status</th>
              <th className="p-3">Mode</th>
              <th className="p-3">Action</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id} className="border-b border-[var(--sv-border)] last:border-0">
                <td className="p-3 font-mono font-semibold">{item.evidence_ref}</td>
                <td className="p-3"><StatusBadge status={item.status} /></td>
                <td className="p-3 text-xs">{item.mode}</td>
                <td className="p-3">
                  <Link href={`/app/evidence/${item.evidence_ref}`} className="text-xs font-bold text-[var(--sv-primary)] underline">
                    Inspect & Review →
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
