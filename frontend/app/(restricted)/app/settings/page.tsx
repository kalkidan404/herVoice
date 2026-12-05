"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, KeyRound, ShieldCheck } from "lucide-react";
import { apiFetch } from "@/lib/api-client";

interface MeResponse {
  id: string;
  email: string;
  display_name: string;
  email_verified: boolean;
  mfa_enabled: boolean;
  roles: string[];
}

export default function AccountSettingsPage() {
  const [me, setMe] = useState<MeResponse | null>(null);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<MeResponse>("/auth/me").then(setMe).catch(() => {});
  }, []);

  async function handleChangePassword(e: React.FormEvent) {
    e.preventDefault();
    setMsg(null);
    setErr(null);
    if (newPassword.length < 12) {
      setErr("New password must be at least 12 characters.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setErr("New passwords do not match.");
      return;
    }
    try {
      await apiFetch("/auth/password/change", {
        method: "POST",
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      });
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setMsg("Password updated successfully.");
    } catch (error) {
      setErr(error instanceof Error ? error.message : "Could not change password");
    }
  }

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#EEF6FF]">Account Settings</h1>
        <p className="text-xs text-[var(--sv-ink-muted)]">
          Manage your profile, security status, and password.
        </p>
      </div>

      {me && (
        <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-3 text-sm">
          <h2 className="text-xs font-bold uppercase text-[var(--sv-primary)]">Profile &amp; Security</h2>
          <div className="grid gap-3 sm:grid-cols-2 text-xs">
            <div>
              <div className="text-[var(--sv-ink-muted)]">Display Name</div>
              <div className="font-bold text-[#EEF6FF]">{me.display_name}</div>
            </div>
            <div>
              <div className="text-[var(--sv-ink-muted)]">Email Address</div>
              <div className="font-mono text-[#EEF6FF]">{me.email}</div>
            </div>
            <div className="flex items-center gap-1.5">
              <CheckCircle2 className={`h-4 w-4 ${me.email_verified ? "text-emerald-400" : "text-amber-400"}`} />
              <span>Email: <strong>{me.email_verified ? "Verified" : "Unverified"}</strong></span>
            </div>
            <div className="flex items-center gap-1.5">
              <ShieldCheck className={`h-4 w-4 ${me.mfa_enabled ? "text-emerald-400" : "text-amber-400"}`} />
              <span>Two-Factor Auth: <strong>{me.mfa_enabled ? "Enabled (TOTP)" : "Pending"}</strong></span>
            </div>
          </div>
        </section>
      )}

      <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-4">
        <div className="flex items-center gap-2">
          <KeyRound className="h-4 w-4 text-[#6A93F8]" />
          <h2 className="text-xs font-bold uppercase text-[var(--sv-primary)]">Change Password</h2>
        </div>
        <form onSubmit={handleChangePassword} className="space-y-3 max-w-md">
          <input
            type="password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            placeholder="Current password"
            className="w-full rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3.5 py-2 text-sm text-[#EEF6FF]"
            required
          />
          <input
            type="password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            placeholder="New password (minimum 12 characters)"
            className="w-full rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3.5 py-2 text-sm text-[#EEF6FF]"
            required
          />
          <input
            type="password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            placeholder="Confirm new password"
            className="w-full rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3.5 py-2 text-sm text-[#EEF6FF]"
            required
          />
          {msg && <p className="text-xs font-semibold text-emerald-300">{msg}</p>}
          {err && <p className="text-xs font-semibold text-rose-300">{err}</p>}
          <button
            type="submit"
            className="rounded-xl bg-[var(--sv-primary)] px-4 py-2 text-xs font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] transition"
          >
            Update Password
          </button>
        </form>
      </section>
    </div>
  );
}
