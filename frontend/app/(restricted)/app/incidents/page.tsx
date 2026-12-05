"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { StatusBadge } from "@/components/ui/StatusBadge";

interface IncidentRow {
  id: string;
  public_ref: string;
  mode: string;
  status: string;
  incident_type: string;
  created_at: string;
}

export default function IncidentsPage() {
  const [items, setItems] = useState<IncidentRow[]>([]);

  useEffect(() => {
    apiFetch<{ items: IncidentRow[] }>("/incidents").then((d) => setItems(d.items)).catch(() => {});
  }, []);

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Incidents</h1>
      <div className="overflow-x-auto rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)]">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-[var(--sv-border)] text-xs uppercase text-[var(--sv-ink-muted)]">
            <tr>
              <th className="p-3">Reference</th>
              <th className="p-3">Type</th>
              <th className="p-3">Status</th>
              <th className="p-3">Mode</th>
              <th className="p-3">Created</th>
            </tr>
          </thead>
          <tbody>
            {items.map((i) => (
              <tr key={i.id} className="border-b border-[var(--sv-border)] last:border-0">
                <td className="p-3 font-mono font-semibold">{i.public_ref}</td>
                <td className="p-3">{i.incident_type}</td>
                <td className="p-3"><StatusBadge status={i.status} /></td>
                <td className="p-3 text-xs">{i.mode}</td>
                <td className="p-3 text-xs text-[var(--sv-ink-muted)]">{i.created_at}</td>
              </tr>
            ))}
            {items.length === 0 && (
              <tr><td colSpan={5} className="p-6 text-center text-xs text-[var(--sv-ink-muted)]">No incidents recorded yet.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
