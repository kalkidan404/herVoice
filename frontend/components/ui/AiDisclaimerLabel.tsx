import React from "react";
import { Info } from "lucide-react";
import { AI_DISCLAIMER } from "@/lib/api-client";

export function AiDisclaimerLabel() {
  return (
    <div className="inline-flex items-center gap-2 rounded-md border border-[var(--sv-border)] bg-[var(--sv-surface-alt)] px-3 py-1.5 text-xs font-semibold text-[var(--sv-ink)]">
      <Info className="h-3.5 w-3.5 shrink-0 text-[var(--sv-primary)]" />
      <span>{AI_DISCLAIMER}</span>
    </div>
  );
}
