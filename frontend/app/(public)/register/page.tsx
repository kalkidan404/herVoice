"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { CheckCircle2, Eye, EyeOff, ShieldCheck, UserPlus } from "lucide-react";
import { apiFetch } from "@/lib/api-client";
import { useI18n } from "@/lib/i18n/I18nProvider";

interface RegisterResponse {
  user_id: string;
  email: string;
  display_name: string;
  email_verified: boolean;
  email_verification_required: boolean;
  email_sent: boolean;
  dev_mode: boolean;
  dev_verification_token?: string;
}

export default function RegisterPage() {
  const { t } = useI18n();
  const router = useRouter();
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [acceptTerms, setAcceptTerms] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const checks = useMemo(
    () => ({
      length: password.length >= 12,
      upper: /[A-Z]/.test(password),
      lower: /[a-z]/.test(password),
      digit: /\d/.test(password),
      special: /[^A-Za-z0-9]/.test(password),
    }),
    [password],
  );
  const score = Object.values(checks).filter(Boolean).length;
  const strengthLabel =
    score <= 2 ? "Weak" : score <= 4 ? "Moderate" : "Strong";

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setError("Please enter a valid email address.");
      return;
    }
    if (score < 5) {
      setError("Please meet all password requirements before creating your account.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    if (!acceptTerms) {
      setError("Please agree to the Terms of Service and Privacy Policy.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await apiFetch<RegisterResponse>("/auth/register", {
        method: "POST",
        body: JSON.stringify({
          display_name: displayName.trim(),
          email: email.trim(),
          password,
          accept_terms: acceptTerms,
        }),
      });
      if (typeof window !== "undefined" && res.dev_verification_token) {
        sessionStorage.setItem("sv_dev_verify_token", res.dev_verification_token);
        sessionStorage.setItem("sv_dev_verify_email", res.email);
      }
      router.push(`/verify-email?email=${encodeURIComponent(res.email)}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create account");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-lg px-4 py-12">
      <div className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-7 space-y-6 sv-glow-sm">
        <div className="space-y-2 text-center">
          <div className="inline-flex items-center gap-1.5 rounded-full bg-[#2949A6]/40 border border-[#6A93F8]/40 px-3 py-1 text-xs font-semibold text-[#B8D4FF]">
            <ShieldCheck className="h-3.5 w-3.5 text-[#6A93F8]" />
            <span>Private & Encrypted Account</span>
          </div>
          <h1 className="text-2xl font-bold text-[#EEF6FF]">{t.auth.registerTitle}</h1>
          <p className="text-xs text-[var(--sv-ink-muted)] leading-relaxed">
            {t.auth.registerSubtitle}
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <label htmlFor="reg-name" className="block text-xs font-semibold text-[#B8D4FF]">
              {t.auth.fullNameLabel}
            </label>
            <input
              id="reg-name"
              type="text"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              minLength={2}
              maxLength={120}
              placeholder="e.g., Selam Tesfaye"
              className="w-full rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3.5 py-2.5 text-sm text-[#EEF6FF]"
              required
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor="reg-email" className="block text-xs font-semibold text-[#B8D4FF]">
              {t.auth.emailLabel}
            </label>
            <input
              id="reg-email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.org"
              className="w-full rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3.5 py-2.5 text-sm text-[#EEF6FF]"
              required
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor="reg-password" className="block text-xs font-semibold text-[#B8D4FF]">
              Password
            </label>
            <div className="relative">
              <input
                id="reg-password"
                type={showPassword ? "text" : "password"}
                autoComplete="new-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Minimum 12 characters"
                className="w-full rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] pl-3.5 pr-10 py-2.5 text-sm text-[#EEF6FF]"
                required
              />
              <button
                type="button"
                onClick={() => setShowPassword((s) => !s)}
                aria-label={showPassword ? "Hide password" : "Show password"}
                className="absolute right-3 top-2.5 text-[var(--sv-ink-muted)] hover:text-[#EEF6FF]"
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>

            {/* Password strength indicator */}
            <div className="space-y-1.5 pt-1">
              <div className="flex items-center justify-between text-[11px]">
                <span className="text-[var(--sv-ink-muted)]">Password strength</span>
                <span className="font-bold text-[#EEF6FF]">{strengthLabel}</span>
              </div>
              <div className="h-1.5 w-full rounded-full bg-[var(--sv-bg)] overflow-hidden">
                <div
                  className={`h-full transition-all ${
                    score <= 2 ? "bg-rose-400" : score <= 4 ? "bg-amber-400" : "bg-emerald-400"
                  }`}
                  style={{ width: `${(score / 5) * 100}%` }}
                />
              </div>
              <ul className="grid grid-cols-2 gap-1 text-[11px] text-[var(--sv-ink-muted)] pt-1">
                {[
                  { ok: checks.length, label: "12+ characters" },
                  { ok: checks.upper, label: "Uppercase letter" },
                  { ok: checks.lower, label: "Lowercase letter" },
                  { ok: checks.digit, label: "Number (0–9)" },
                  { ok: checks.special, label: "Special character" },
                ].map((req) => (
                  <li key={req.label} className="flex items-center gap-1">
                    <CheckCircle2
                      className={`h-3 w-3 ${req.ok ? "text-emerald-400" : "text-slate-500"}`}
                    />
                    <span className={req.ok ? "text-[#EEF6FF]" : ""}>{req.label}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="reg-confirm" className="block text-xs font-semibold text-[#B8D4FF]">
              Confirm password
            </label>
            <input
              id="reg-confirm"
              type={showPassword ? "text" : "password"}
              autoComplete="new-password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Re-enter your password"
              className="w-full rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3.5 py-2.5 text-sm text-[#EEF6FF]"
              required
            />
          </div>

          <label className="flex items-start gap-2 text-xs text-[var(--sv-ink-muted)]">
            <input
              type="checkbox"
              checked={acceptTerms}
              onChange={(e) => setAcceptTerms(e.target.checked)}
              className="mt-0.5"
              required
            />
            <span>
              I agree to SafeVoice&apos;s{" "}
              <Link href="/privacy" className="text-[var(--sv-primary)] underline">
                Privacy Policy &amp; Terms of Service
              </Link>
              .
            </span>
          </label>

          {error && (
            <div className="rounded-xl border border-rose-400/40 bg-rose-500/10 p-3 text-xs font-semibold text-rose-200">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-[var(--sv-primary)] py-2.5 text-sm font-bold text-[var(--sv-on-primary)] sv-glow hover:bg-[var(--sv-primary-hover)] disabled:opacity-50 transition"
          >
            <UserPlus className="h-4 w-4" />
            {submitting ? t.auth.creatingAccount : t.auth.createAccountButton}
          </button>

          <div className="pt-2 border-t border-[var(--sv-border)] text-center text-xs text-[var(--sv-ink-muted)]">
            {t.auth.haveAccount}{" "}
            <Link href="/login" className="font-bold text-[var(--sv-primary)] hover:underline">
              {t.auth.signInLink}
            </Link>
          </div>
        </form>
      </div>
    </div>
  );
}
