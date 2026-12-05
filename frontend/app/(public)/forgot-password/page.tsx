"use client";

import React, { useState } from "react";
import Link from "next/link";
import { KeyRound } from "lucide-react";
import { apiFetch } from "@/lib/api-client";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submittedMsg, setSubmittedMsg] = useState<string | null>(null);
  const [devToken, setDevToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmittedMsg(null);
    setDevToken(null);
    setSubmitting(true);
    try {
      const res = await apiFetch<{
        status: string;
        email_sent: boolean;
        dev_mode: boolean;
        dev_reset_token?: string;
      }>("/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email: email.trim() }),
      });
      setSubmittedMsg(res.status);
      if (res.dev_mode && res.dev_reset_token) {
        setDevToken(res.dev_reset_token);
        if (typeof window !== "undefined") {
          sessionStorage.setItem("sv_dev_reset_token", res.dev_reset_token);
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not process request");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-md px-4 py-12">
      <div className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-7 space-y-5 sv-glow-sm">
        <div className="flex flex-col items-center gap-2 text-center">
          <KeyRound className="h-8 w-8 text-[#6A93F8]" />
          <h1 className="text-2xl font-bold text-[#EEF6FF]">Forgot Password</h1>
          <p className="text-xs text-[var(--sv-ink-muted)] leading-relaxed">
            Enter your registered email address. For your privacy, we do not disclose whether an account exists for that email.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <label htmlFor="forgot-email" className="block text-xs font-semibold text-[#B8D4FF]">
              Email address
            </label>
            <input
              id="forgot-email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.org"
              className="w-full rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3.5 py-2.5 text-sm text-[#EEF6FF]"
              required
            />
          </div>

          {submittedMsg && (
            <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface-alt)] p-3.5 text-xs space-y-2 text-[#EEF6FF]">
              <p>{submittedMsg}</p>
              {devToken && (
                <div className="rounded-lg bg-[var(--sv-bg)] border border-[#6A93F8]/40 p-2.5 space-y-1">
                  <div className="font-bold text-[#B8D4FF]">
                    Development-Mode Reset Token (SMTP not configured):
                  </div>
                  <div className="font-mono break-all text-[11px]">{devToken}</div>
                </div>
              )}
              <Link href="/reset-password" className="inline-block font-bold text-[#6A93F8] underline">
                Go to Reset Password →
              </Link>
            </div>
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
            {submitting ? "Submitting..." : "Request Password Reset"}
          </button>

          <div className="text-center text-xs text-[var(--sv-ink-muted)]">
            <Link href="/login" className="text-[var(--sv-primary)] hover:underline">
              ← Back to Login
            </Link>
          </div>
        </form>
      </div>
    </div>
  );
}
