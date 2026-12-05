"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api-client";

interface AuditRow {
  sequence_no: number;
  action: string;
  object_type: string;
  object_ref: string;
  event_hash: string;
  created_at: string;
}

export default function AdminAuditPage() {
  const [logs, setLogs] = useState<AuditRow[]>([]);
  const [chainStatus, setChainStatus] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<{ items: AuditRow[] }>("/admin/audit").then((d) => setLogs(d.items)).catch(() => {});
  }, []);

  async function verifyChain() {
    const r = await apiFetch<{ valid: boolean; checked_count: number }>("/admin/audit/verify", { method: "POST" });
    setChainStatus(r.valid ? `PASS (${r.checked_count} events verified)` : "FAIL");
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Audit Log & Chain Integrity</h1>
        <button type="button" onClick={verifyChain} className="rounded-xl bg-[var(--sv-primary)] px-4 py-2 text-sm font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] transition">
          Verify Audit Chain {chainStatus ? `— ${chainStatus}` : ""}
        </button>
      </div>
      <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[var(--sv-border)] uppercase text-[var(--sv-ink-muted)]">
            <tr>
              <th className="p-3">#</th>
              <th className="p-3">Action</th>
              <th className="p-3">Object</th>
              <th className="p-3">Event Hash</th>
              <th className="p-3">Timestamp</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((l) => (
              <tr key={l.sequence_no} className="border-b border-[var(--sv-border)] last:border-0">
                <td className="p-3 font-mono">{l.sequence_no}</td>
                <td className="p-3 font-semibold">{l.action}</td>
                <td className="p-3 font-mono">{l.object_type}:{l.object_ref}</td>
                <td className="p-3 font-mono">{l.event_hash.slice(0, 16)}...</td>
                <td className="p-3 text-[var(--sv-ink-muted)]">{l.created_at}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
