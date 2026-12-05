"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, CheckCircle2, Lock, ShieldCheck, Sparkles, Video } from "lucide-react";
import { apiFetch } from "@/lib/api-client";

const STEPS = [
  {
    title: "Welcome to SafeVoice",
    icon: Sparkles,
    body: "SafeVoice is designed to help you learn about online gender-based violence, protect your digital safety, and document evidence securely—at your own pace.",
    note: "You never have to share personal experiences of abuse or explain why you are using SafeVoice.",
  },
  {
    title: "Evidence Preservation & the Evidence Vault",
    icon: Video,
    body: "When you capture an instant screenshot or screen recording in Live Capture, SafeVoice preserves the original file with a cryptographic SHA-256 hash and extracts visible account and conversation details for review.",
    note: "Preserving evidence records what was visible; you remain in control of what you save or review.",
  },
  {
    title: "Privacy & Account Security",
    icon: Lock,
    body: "Your account is protected with Argon2id password hashing, two-factor authentication (TOTP), CSRF protection, and encrypted session cookies.",
    note: "If you ever share a device, you can use Quick Exit in the public header or Sign Out from the sidebar at any time.",
  },
];

export default function OnboardingPage() {
  const router = useRouter();
  const [stepIndex, setStepIndex] = useState(0);
  const [submitting, setSubmitting] = useState(false);

  const current = STEPS[stepIndex];
  const Icon = current.icon;
  const isLast = stepIndex === STEPS.length - 1;

  async function finishOnboarding() {
    setSubmitting(true);
    try {
      await apiFetch("/auth/onboarding/complete", { method: "POST" });
    } catch {
      // Allow continuing to dashboard even if already marked complete
    } finally {
      router.push("/app");
    }
  }

  return (
    <div className="mx-auto max-w-2xl py-8 space-y-6">
      <div className="flex items-center justify-between text-xs text-[var(--sv-ink-muted)]">
        <span>Getting Started with SafeVoice</span>
        <span>
          Step {stepIndex + 1} of {STEPS.length}
        </span>
      </div>

      <div className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-7 space-y-5 sv-glow-sm">
        <div className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-[#2949A6]/40 border border-[#6A93F8]/45 text-[#6A93F8]">
          <Icon className="h-5 w-5" />
        </div>

        <h1 className="text-2xl font-bold text-[#EEF6FF]">{current.title}</h1>
        <p className="text-sm leading-relaxed text-[#B8D4FF]">{current.body}</p>

        <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] p-4 text-xs text-[#EEF6FF] flex items-start gap-2.5">
          <ShieldCheck className="h-4 w-4 text-[#6A93F8] shrink-0 mt-0.5" />
          <span>{current.note}</span>
        </div>

        <div className="flex items-center justify-between pt-3 border-t border-[var(--sv-border)]">
          <div className="flex gap-1.5">
            {STEPS.map((s, idx) => (
              <span
                key={s.title}
                className={`h-2 w-6 rounded-full transition ${
                  idx <= stepIndex ? "bg-[#6A93F8]" : "bg-[var(--sv-bg)]"
                }`}
              />
            ))}
          </div>

          <div className="flex gap-2">
            {stepIndex > 0 && (
              <button
                type="button"
                onClick={() => setStepIndex((i) => i - 1)}
                className="rounded-xl border border-[var(--sv-border)] px-4 py-2 text-xs font-semibold text-[#EEF6FF] hover:border-[var(--sv-primary)]"
              >
                Back
              </button>
            )}
            {!isLast ? (
              <button
                type="button"
                onClick={() => setStepIndex((i) => i + 1)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--sv-primary)] px-4 py-2 text-xs font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] transition"
              >
                Next <ArrowRight className="h-3.5 w-3.5" />
              </button>
            ) : (
              <button
                type="button"
                disabled={submitting}
                onClick={finishOnboarding}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--sv-primary)] px-5 py-2 text-xs font-bold text-[var(--sv-on-primary)] sv-glow hover:bg-[var(--sv-primary-hover)] disabled:opacity-50 transition"
              >
                <CheckCircle2 className="h-4 w-4" />
                {submitting ? "Opening Dashboard..." : "Continue to Dashboard"}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
