import React from "react";
import { AlertTriangle } from "lucide-react";

export function DemoBanner() {
  return (
    <div className="flex items-center justify-center gap-2 bg-[#B3261E] px-4 py-1.5 text-xs font-bold tracking-wide text-white">
      <AlertTriangle className="h-3.5 w-3.5" />
      <span>DEMONSTRATION DATA — not real, not live collection</span>
    </div>
  );
}
