"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { Globe } from "lucide-react";
import { Locale, SUPPORTED_LOCALES, TranslationDict } from "./types";
import { en } from "./locales/en";
import { am } from "./locales/am";
import { om } from "./locales/om";
import { ti } from "./locales/ti";
import { so } from "./locales/so";
import { aa } from "./locales/aa";

const DICTIONARIES: Record<Locale, TranslationDict> = { en, am, om, ti, so, aa };

interface I18nContextValue {
  locale: Locale;
  setLocale: (loc: Locale) => void;
  t: TranslationDict;
}

const I18nContext = createContext<I18nContextValue>({
  locale: "en",
  setLocale: () => {},
  t: en,
});

function readLocaleCookie(): Locale {
  if (typeof document === "undefined") return "en";
  const match = document.cookie.match(/(?:^|;\s*)sv_lang=([a-z]{2})/);
  const code = match?.[1] as Locale | undefined;
  return code && code in DICTIONARIES ? code : "en";
}

export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [locale, setLocaleState] = useState<Locale>("en");

  useEffect(() => {
    const saved = readLocaleCookie();
    setLocaleState(saved);
    if (typeof document !== "undefined") {
      document.documentElement.lang = saved;
    }
  }, []);

  function setLocale(next: Locale) {
    setLocaleState(next);
    if (typeof document !== "undefined") {
      document.cookie = `sv_lang=${next}; path=/; SameSite=Lax; max-age=31536000`;
      document.documentElement.lang = next;
    }
  }

  return (
    <I18nContext.Provider value={{ locale, setLocale, t: DICTIONARIES[locale] ?? en }}>
      {children}
    </I18nContext.Provider>
  );
}

export function useI18n() {
  return useContext(I18nContext);
}

export function LanguageSwitcher() {
  const { locale, setLocale, t } = useI18n();
  return (
    <label className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--sv-border)] bg-[var(--sv-surface-alt)] px-2 py-1 text-xs text-[#EEF6FF]">
      <Globe className="h-3.5 w-3.5 text-[#6A93F8] shrink-0" aria-hidden="true" />
      <span className="sr-only">{t.nav.languageLabel}</span>
      <select
        aria-label={t.nav.languageLabel}
        value={locale}
        onChange={(e) => setLocale(e.target.value as Locale)}
        className="bg-transparent text-xs font-medium text-[#EEF6FF] focus:outline-none cursor-pointer"
      >
        {SUPPORTED_LOCALES.map((loc) => (
          <option key={loc.code} value={loc.code} className="bg-[#15224B] text-[#EEF6FF]">
            {loc.nativeName}
          </option>
        ))}
      </select>
    </label>
  );
}
