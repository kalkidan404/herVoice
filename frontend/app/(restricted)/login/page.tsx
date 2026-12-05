"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Eye, EyeOff, KeyRound, Lock, ShieldCheck } from "lucide-react";
import { SafeVoiceLogo } from "@/components/brand/SafeVoiceLogo";
import { QuickExitButton } from "@/components/ui/QuickExitButton";
import { apiFetch } from "@/lib/api-client";
import { LanguageSwitcher, useI18n } from "@/lib/i18n/I18nProvider";

interface LoginResponse {
  mfa_required: boolean;
  challenge_token?: string;
  mfa_enrolled: boolean;
  remember_me: boolean;
  user?: {
    id: string;
    email: string;
    display_name: string;
    onboarding_completed: boolean;
  };
}

interface MfaEnrolResponse {
  secret: string;
  provisioning_uri: string;
  recovery_codes: string[];
}

interface MfaVerifyResponse {
  user: {
    id: string;
    email: string;
    display_name: string;
    onboarding_completed: boolean;
  };
}

function StaffLoginContent() {
  const { t } = useI18n();
  const router = useRouter();
  const searchParams = useSearchParams();
  const rawNext = searchParams.get("next");
  const nextPath =
    rawNext && rawNext.startsWith("/app") && !rawNext.startsWith("//")
      ? rawNext
      : "/app";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);

  const [challengeToken, setChallengeToken] = useState<string | null>(null);
  const [mfaSetup, setMfaSetup] = useState<MfaEnrolResponse | null>(null);
  const [totpCode, setTotpCode] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [needsVerification, setNeedsVerification] = useState(false);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setNeedsVerification(false);
    setSubmitting(true);
    try {
      const res = await apiFetch<LoginResponse>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password, remember_me: rememberMe }),
      });
      if (!res.mfa_required && res.user) {
        router.push(res.user.onboarding_completed ? nextPath : "/app/onboarding");
        return;
      }
      if (res.challenge_token) {
        setChallengeToken(res.challenge_token);
        if (!res.mfa_enrolled) {
          const enrol = await apiFetch<MfaEnrolResponse>("/auth/mfa/enrol-challenge", {
            method: "POST",
            body: JSON.stringify({ challenge_token: res.challenge_token }),
          });
          setMfaSetup(enrol);
        }
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Login failed";
      if (msg.includes("EMAIL_NOT_VERIFIED")) {
        setNeedsVerification(true);
        setError("Please verify your email address before signing in.");
      } else {
        setError(msg);
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function handleMfa(e: React.FormEvent) {
    e.preventDefault();
    if (!challengeToken) return;
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiFetch<MfaVerifyResponse>("/auth/mfa/verify", {
        method: "POST",
        body: JSON.stringify({
          challenge_token: challengeToken,
          code: totpCode.trim(),
          remember_me: rememberMe,
        }),
      });
      if (!res.user.onboarding_completed) {
        router.push("/app/onboarding");
      } else {
        router.push(nextPath);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "MFA verification failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--sv-bg)] px-4 py-12">
      <div className="fixed top-3 right-4 z-50 flex items-center gap-2">
        <LanguageSwitcher />
        <QuickExitButton />
      </div>
      <div className="w-full max-w-md rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-7 space-y-6 sv-glow-sm">
        <div className="flex flex-col items-center gap-2 text-center">
          <Link href="/">
            <SafeVoiceLogo variant="primary" />
          </Link>
          <h1 className="text-xl font-bold text-[#EEF6FF]">
            {challengeToken ? t.auth.mfaTitle : t.auth.loginTitle}
          </h1>
          <p className="text-xs text-[var(--sv-ink-muted)]">
            {challengeToken ? t.auth.mfaSubtitle : t.auth.loginSubtitle}
          </p>
        </div>

        {!challengeToken ? (
          <form onSubmit={handleLogin} className="space-y-4">
            <div className="space-y-1.5">
              <label htmlFor="login-email" className="block text-xs font-semibold text-[#B8D4FF]">
                Email address
              </label>
              <input
                id="login-email"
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
              <div className="flex items-center justify-between text-xs">
                <label htmlFor="login-password" className="font-semibold text-[#B8D4FF]">
                  Password
                </label>
                <Link href="/forgot-password" className="text-[var(--sv-primary)] hover:underline">
                  Forgot password?
                </Link>
              </div>
              <div className="relative">
                <input
                  id="login-password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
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
            </div>

            <label className="flex items-center gap-2 text-xs text-[var(--sv-ink-muted)]">
              <input
                type="checkbox"
                checked={rememberMe}
                onChange={(e) => setRememberMe(e.target.checked)}
              />
              <span>Keep me signed in on this trusted device (7 days)</span>
            </label>

            {error && (
              <div className="rounded-xl border border-rose-400/40 bg-rose-500/10 p-3 text-xs text-rose-200 space-y-1.5">
                <p className="font-semibold">{error}</p>
                {needsVerification && (
                  <Link
                    href={`/verify-email?email=${encodeURIComponent(email)}`}
                    className="inline-block font-bold text-[#6A93F8] underline"
                  >
                    Go to Email Verification →
                  </Link>
                )}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-[var(--sv-primary)] py-2.5 text-sm font-bold text-[var(--sv-on-primary)] sv-glow hover:bg-[var(--sv-primary-hover)] disabled:opacity-50 transition"
            >
              <Lock className="h-4 w-4" />
              {submitting ? "Signing in..." : "Sign In"}
            </button>

            <div className="pt-2 border-t border-[var(--sv-border)] text-center text-xs text-[var(--sv-ink-muted)]">
              New to SafeVoice?{" "}
              <Link href="/register" className="font-bold text-[var(--sv-primary)] hover:underline">
                Create Account
              </Link>
            </div>
          </form>
        ) : (
          <form onSubmit={handleMfa} className="space-y-4">
            {mfaSetup ? (
              <div className="rounded-xl border border-[#6A93F8]/40 bg-[var(--sv-bg)] p-4 space-y-3 text-xs">
                <div className="flex items-center gap-2 font-bold text-[#EEF6FF]">
                  <ShieldCheck className="h-4 w-4 text-[#6A93F8]" />
                  <span>Set up your authenticator app (First-Time MFA)</span>
                </div>
                <p className="text-[var(--sv-ink-muted)]">
                  Add this secret key to your authenticator app (Google Authenticator, Authy, 1Password, or Bitwarden), then enter the 6-digit code below.
                </p>
                <div className="rounded-lg bg-[var(--sv-surface)] border border-[var(--sv-border)] p-2.5 font-mono text-[11px] break-all text-[#EEF6FF]">
                  Secret: <strong>{mfaSetup.secret}</strong>
                </div>
                <details className="text-[11px] text-[var(--sv-ink-muted)]">
                  <summary className="cursor-pointer font-semibold text-[#B8D4FF]">
                    View recovery codes (save these safely)
                  </summary>
                  <div className="mt-2 grid grid-cols-2 gap-1 font-mono bg-[var(--sv-surface)] p-2 rounded border border-[var(--sv-border)]">
                    {mfaSetup.recovery_codes.map((c) => (
                      <span key={c}>{c}</span>
                    ))}
                  </div>
                </details>
              </div>
            ) : (
              <p className="text-xs text-[var(--sv-ink-muted)]">
                Enter the 6-digit TOTP code from your authenticator app, or one of your saved recovery codes.
              </p>
            )}

            <div className="space-y-1.5">
              <label htmlFor="mfa-code" className="block text-xs font-semibold text-[#B8D4FF]">
                Authenticator or Recovery Code
              </label>
              <input
                id="mfa-code"
                type="text"
                value={totpCode}
                onChange={(e) => setTotpCode(e.target.value)}
                placeholder="6-digit TOTP or recovery code"
                className="w-full rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3.5 py-2.5 text-sm font-mono text-[#EEF6FF]"
                required
              />
            </div>

            {error && (
              <p className="rounded-xl border border-rose-400/40 bg-rose-500/10 p-3 text-xs font-semibold text-rose-200">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-[var(--sv-primary)] py-2.5 text-sm font-bold text-[var(--sv-on-primary)] sv-glow hover:bg-[var(--sv-primary-hover)] disabled:opacity-50 transition"
            >
              <KeyRound className="h-4 w-4" />
              {submitting ? "Verifying..." : "Verify & Sign In"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}

export default function StaffLoginPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen flex items-center justify-center bg-[var(--sv-bg)] px-4 text-sm text-[var(--sv-ink-muted)]">
          Loading sign-in…
        </div>
      }
    >
      <StaffLoginContent />
    </Suspense>
  );
}
