"use client";

import React from "react";
import { PhoneCall, ShieldAlert } from "lucide-react";
import { useI18n } from "@/lib/i18n/I18nProvider";

export function EmergencyCard({ compact = false }: { compact?: boolean }) {
  const { t } = useI18n();
  return (
    <div className="rounded-xl border border-[#F87171]/55 bg-[#241226]/90 p-4 text-[#EEF6FF] shadow-[0_0_18px_rgba(248,113,113,0.18)]">
      <div className="flex items-start gap-3">
        <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-[#FCA5A5]" />
        <div className="space-y-1">
          <h3 className="text-sm font-bold text-[#FCA5A5]">
            {t.support.emergencyTitle}
          </h3>
          <p className="text-sm text-[#EEF6FF]">
            {t.support.emergencyBody}{" "}
            <a href="tel:991" className="font-bold text-[#B8D4FF] underline hover:text-[#6A93F8]">
              991
            </a>
          </p>
          {!compact && (
            <div className="pt-2 flex flex-wrap gap-3 text-xs text-[#B8D4FF]">
              <span className="inline-flex items-center gap-1 font-semibold">
                <PhoneCall className="h-3.5 w-3.5 text-[#FCA5A5]" /> EWLA Legal Aid: +251 11 550 8775
              </span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
