"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { CheckCircle2, MailCheck, RefreshCw } from "lucide-react";
import { apiFetch } from "@/lib/api-client";

function VerifyEmailContent() {
  const searchParams = useSearchParams();
  const initialEmail = searchParams.get("email") || "";
  const urlToken = searchParams.get("token") || "";

  const [email, setEmail] = useState(initialEmail);
  const [token, setToken] = useState(urlToken);
  const [devTokenHint, setDevTokenHint] = useState<string | null>(null);
  const [verified, setVerified] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const storedTok = sessionStorage.getItem("sv_dev_verify_token");
      const storedEmail = sessionStorage.getItem("sv_dev_verify_email");
      if (storedTok) {
        setDevTokenHint(storedTok);
        if (!token) setToken(storedTok);
      }
      if (storedEmail && !email) {
        setEmail(storedEmail);
      }
    }
  }, [email, token]);

  async function handleVerify(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setStatusMsg(null);
    setSubmitting(true);
    try {
      await apiFetch("/auth/verify-email", {
        method: "POST",
        body: JSON.stringify({ token: token.trim() }),
      });
      setVerified(true);
      if (typeof window !== "undefined") {
        sessionStorage.removeItem("sv_dev_verify_token");
        sessionStorage.removeItem("sv_dev_verify_email");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleResend() {
    if (!email.trim()) {
      setError("Please enter your registered email address to resend verification.");
      return;
    }
    setError(null);
    setStatusMsg(null);
    setSubmitting(true);
    try {
      const res = await apiFetch<{
        status: string;
        email_sent: boolean;
        dev_mode: boolean;
        dev_verification_token?: string;
      }>("/auth/verify-email/resend", {
        method: "POST",
        body: JSON.stringify({ email: email.trim() }),
      });
      if (res.email_sent) {
        setStatusMsg("A verification email has been sent to your address.");
      } else if (res.dev_mode && res.dev_verification_token) {
        setDevTokenHint(res.dev_verification_token);
        setToken(res.dev_verification_token);
        setStatusMsg(
          "Email delivery (SMTP) is not configured in this local environment. Use the development verification token below.",
        );
      } else {
        setStatusMsg(res.status);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not resend verification");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-md px-4 py-12">
      <div className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-7 space-y-5 sv-glow-sm">
        <div className="flex flex-col items-center gap-2 text-center">
          <MailCheck className="h-8 w-8 text-[#6A93F8]" />
          <h1 className="text-2xl font-bold text-[#EEF6FF]">Verify Your Email</h1>
          <p className="text-xs text-[var(--sv-ink-muted)] leading-relaxed">
            {devTokenHint
              ? "SMTP email delivery is not configured in this local environment, so no external email was sent. Use the development-mode verification token below."
              : "Enter the verification token sent to your email address to activate your account."}
          </p>
        </div>

        {verified ? (
          <div className="rounded-xl border border-emerald-400/40 bg-emerald-500/10 p-4 space-y-3 text-center">
            <CheckCircle2 className="h-7 w-7 text-emerald-400 mx-auto" />
            <h2 className="text-base font-bold text-emerald-200">Email Verified</h2>
            <p className="text-xs text-[#B8D4FF]">
              Your account is now verified. Sign in to complete two-factor authentication setup and onboarding.
            </p>
            <Link
              href="/login"
              className="inline-block rounded-xl bg-[var(--sv-primary)] px-5 py-2.5 text-sm font-bold text-[var(--sv-on-primary)] sv-glow hover:bg-[var(--sv-primary-hover)] transition"
            >
              Continue to Login →
            </Link>
          </div>
        ) : (
          <form onSubmit={handleVerify} className="space-y-4">
            {devTokenHint && (
              <div className="rounded-xl border border-[#6A93F8]/40 bg-[var(--sv-bg)] p-3 text-[11px] space-y-1">
                <div className="font-bold text-[#B8D4FF]">Development-Mode Verification Token</div>
                <div className="font-mono break-all text-[#EEF6FF]">{devTokenHint}</div>
              </div>
            )}

            <div className="space-y-1.5">
              <label htmlFor="verify-token" className="block text-xs font-semibold text-[#B8D4FF]">
                Verification Token
              </label>
              <input
                id="verify-token"
                type="text"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                placeholder="Paste verification token"
                className="w-full rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3.5 py-2.5 text-sm font-mono text-[#EEF6FF]"
                required
              />
            </div>

            {statusMsg && (
              <p className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface-alt)] p-3 text-xs text-[#B8D4FF]">
                {statusMsg}
              </p>
            )}
            {error && (
              <p className="rounded-xl border border-rose-400/40 bg-rose-500/10 p-3 text-xs font-semibold text-rose-200">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-xl bg-[var(--sv-primary)] py-2.5 text-sm font-bold text-[var(--sv-on-primary)] sv-glow hover:bg-[var(--sv-primary-hover)] disabled:opacity-50 transition"
            >
              {submitting ? "Verifying..." : "Verify Email"}
            </button>

            <div className="pt-3 border-t border-[var(--sv-border)] space-y-2">
              <label htmlFor="resend-email" className="block text-xs font-semibold text-[#B8D4FF]">
                Need a new verification token?
              </label>
              <div className="flex gap-2">
                <input
                  id="resend-email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.org"
                  className="flex-1 rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3 py-2 text-xs text-[#EEF6FF]"
                />
                <button
                  type="button"
                  onClick={handleResend}
                  disabled={submitting}
                  className="inline-flex items-center gap-1 rounded-xl border border-[var(--sv-border)] px-3 py-2 text-xs font-semibold text-[#EEF6FF] hover:border-[var(--sv-primary)]"
                >
                  <RefreshCw className="h-3.5 w-3.5" /> Resend
                </button>
              </div>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}

export default function VerifyEmailPage() {
  return (
    <Suspense fallback={<div className="p-10 text-center text-sm text-[var(--sv-ink-muted)]">Loading...</div>}>
      <VerifyEmailContent />
    </Suspense>
  );
}
