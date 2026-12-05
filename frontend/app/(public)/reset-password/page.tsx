"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { CheckCircle2, Eye, EyeOff, Lock } from "lucide-react";
import { apiFetch } from "@/lib/api-client";

function ResetPasswordContent() {
  const searchParams = useSearchParams();
  const [token, setToken] = useState(searchParams.get("token") || "");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (typeof window !== "undefined" && !token) {
      const stored = sessionStorage.getItem("sv_dev_reset_token");
      if (stored) setToken(stored);
    }
  }, [token]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (newPassword.length < 12) {
      setError("Password must be at least 12 characters long.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setSubmitting(true);
    try {
      await apiFetch("/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({ token: token.trim(), new_password: newPassword }),
      });
      if (typeof window !== "undefined") {
        sessionStorage.removeItem("sv_dev_reset_token");
      }
      setDone(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Password reset failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-md px-4 py-12">
      <div className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-7 space-y-5 sv-glow-sm">
        <div className="flex flex-col items-center gap-2 text-center">
          <Lock className="h-8 w-8 text-[#6A93F8]" />
          <h1 className="text-2xl font-bold text-[#EEF6FF]">Reset Password</h1>
          <p className="text-xs text-[var(--sv-ink-muted)]">
            Set a new strong password using your single-use reset token.
          </p>
        </div>

        {done ? (
          <div className="rounded-xl border border-emerald-400/40 bg-emerald-500/10 p-4 space-y-3 text-center">
            <CheckCircle2 className="h-7 w-7 text-emerald-400 mx-auto" />
            <h2 className="text-base font-bold text-emerald-200">Password Updated</h2>
            <p className="text-xs text-[#B8D4FF]">
              Your password has been reset and previous sessions have been signed out.
            </p>
            <Link
              href="/login"
              className="inline-block rounded-xl bg-[var(--sv-primary)] px-5 py-2.5 text-sm font-bold text-[var(--sv-on-primary)] sv-glow hover:bg-[var(--sv-primary-hover)] transition"
            >
              Sign In with New Password →
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-1.5">
              <label htmlFor="reset-token" className="block text-xs font-semibold text-[#B8D4FF]">
                Reset Token
              </label>
              <input
                id="reset-token"
                type="text"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                placeholder="Paste single-use reset token"
                className="w-full rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3.5 py-2.5 text-sm font-mono text-[#EEF6FF]"
                required
              />
            </div>

            <div className="space-y-1.5">
              <label htmlFor="reset-pw" className="block text-xs font-semibold text-[#B8D4FF]">
                New Password
              </label>
              <div className="relative">
                <input
                  id="reset-pw"
                  type={showPassword ? "text" : "password"}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="12+ chars, upper, lower, number, symbol"
                  className="w-full rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] pl-3.5 pr-10 py-2.5 text-sm text-[#EEF6FF]"
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((s) => !s)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  className="absolute right-3 top-2.5 text-[var(--sv-ink-muted)]"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="reset-confirm" className="block text-xs font-semibold text-[#B8D4FF]">
                Confirm New Password
              </label>
              <input
                id="reset-confirm"
                type={showPassword ? "text" : "password"}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Re-enter new password"
                className="w-full rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3.5 py-2.5 text-sm text-[#EEF6FF]"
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
              className="w-full rounded-xl bg-[var(--sv-primary)] py-2.5 text-sm font-bold text-[var(--sv-on-primary)] sv-glow hover:bg-[var(--sv-primary-hover)] disabled:opacity-50 transition"
            >
              {submitting ? "Updating password..." : "Reset Password"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}

export default function ResetPasswordPage() {
  return (
    <Suspense fallback={<div className="p-10 text-center text-sm text-[var(--sv-ink-muted)]">Loading...</div>}>
      <ResetPasswordContent />
    </Suspense>
  );
}
