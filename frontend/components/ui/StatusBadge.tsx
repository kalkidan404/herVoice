import React from "react";

export function StatusBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    NEWLY_DETECTED: "bg-[#2949A6]/35 text-[#B8D4FF] border-[#6A93F8]/45",
    PENDING_REVIEW: "bg-amber-500/15 text-amber-200 border-amber-400/40",
    UNDER_REVIEW: "bg-[#6A93F8]/20 text-[#EEF6FF] border-[#6A93F8]/50",
    RELEVANT_EVIDENCE: "bg-emerald-500/15 text-emerald-200 border-emerald-400/40",
    REJECTED: "bg-slate-500/20 text-slate-300 border-slate-400/30",
    RECORDING: "bg-rose-600/85 text-[#EEF6FF] border-rose-400/60",
    COMPLETED: "bg-emerald-500/15 text-emerald-200 border-emerald-400/40",
    PARTIALLY_COMPLETED: "bg-amber-500/15 text-amber-200 border-amber-400/40",
    FAILED: "bg-rose-500/20 text-rose-200 border-rose-400/45",
    PENDING: "bg-[#15224B] text-[#B8D4FF] border-[#2949A6]/60",
    PROCESSING: "bg-[#2949A6]/40 text-[#EEF6FF] border-[#6A93F8]/50",
  };
  const cls = styles[status] || "bg-[var(--sv-surface-alt)] text-[var(--sv-ink)] border-[var(--sv-border)]";
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cls}`}>
      {status}
    </span>
  );
}
