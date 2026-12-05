"use client";

import React, { useEffect, useState } from "react";
import { Moon, Sun } from "lucide-react";

export function ThemeToggle() {
  const [dark, setDark] = useState(false);

  useEffect(() => {
    const saved = typeof window !== "undefined" ? localStorage.getItem("sv-theme") : null;
    if (saved === "dark") {
      document.documentElement.setAttribute("data-theme", "dark");
      setDark(true);
    }
  }, []);

  function toggle() {
    const next = !dark;
    setDark(next);
    if (next) {
      document.documentElement.setAttribute("data-theme", "dark");
      localStorage.setItem("sv-theme", "dark");
    } else {
      document.documentElement.removeAttribute("data-theme");
      localStorage.setItem("sv-theme", "light");
    }
  }

  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={dark ? "Switch to midnight indigo theme" : "Switch to deep abyss theme"}
      className="inline-flex items-center gap-1.5 rounded-full border border-[var(--sv-border)] bg-[var(--sv-surface)] px-3 py-1.5 text-xs font-medium text-[var(--sv-ink)] hover:border-[var(--sv-primary)] sv-glow-sm transition"
    >
      {dark ? <Sun className="h-3.5 w-3.5 text-[#6A93F8]" /> : <Moon className="h-3.5 w-3.5 text-[#B8D4FF]" />}
      <span>{dark ? "Midnight" : "Abyss"}</span>
    </button>
  );
}
