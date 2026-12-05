"use client";

import React, { useEffect } from "react";
import { LogOut } from "lucide-react";
import { useI18n } from "@/lib/i18n/I18nProvider";

type CleanupFn = () => void;
const cleanupHandlers = new Set<CleanupFn>();

export function registerQuickExitCleanup(fn: CleanupFn): () => void {
  cleanupHandlers.add(fn);
  return () => {
    cleanupHandlers.delete(fn);
  };
}

export function triggerQuickExit(): void {
  for (const fn of Array.from(cleanupHandlers)) {
    try {
      fn();
    } catch {
      // Never block navigation if a cleanup handler throws
    }
  }
  if (typeof window !== "undefined") {
    try {
      window.sessionStorage.removeItem("sv_dev_verify_token");
      window.sessionStorage.removeItem("sv_dev_verify_email");
      window.sessionStorage.removeItem("sv_dev_reset_token");
    } catch {
      // Ignore storage errors
    }
    window.location.replace("https://www.google.com");
  }
}

export function QuickExitButton({ floating = false }: { floating?: boolean }) {
  const { t } = useI18n();
  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.shiftKey && e.altKey && e.key.toLowerCase() === "x") {
        e.preventDefault();
        triggerQuickExit();
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  return (
    <button
      type="button"
      onClick={triggerQuickExit}
      aria-label="Quick Exit to a neutral website (Alt+Shift+X)"
      title="Quick Exit (Alt+Shift+X). Stops active capture and leaves SafeVoice; browser history is managed by your browser."
      className={`inline-flex items-center gap-1.5 rounded-lg border border-[#6A93F8]/40 bg-[#15224B] px-2.5 py-1.5 text-xs font-semibold text-[#EEF6FF] hover:border-[#6A93F8] hover:bg-[#2949A6] sv-glow-sm transition whitespace-nowrap shrink-0 ${
        floating ? "fixed top-3 right-4 z-50" : ""
      }`}
    >
      <LogOut className="h-3.5 w-3.5 text-[#B8D4FF] shrink-0" />
      <span>{t.nav.quickExit}</span>
    </button>
  );
}
