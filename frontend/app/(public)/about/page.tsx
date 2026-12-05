import React from "react";
import { AiDisclaimerLabel } from "@/components/ui/AiDisclaimerLabel";

export default function AboutPage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-10 space-y-5">
      <h1 className="text-3xl font-bold">About SafeVoice & AI Transparency</h1>
      <p className="text-sm leading-relaxed">
        SafeVoice combines trauma-informed public education with a restricted, human-reviewed evidence preservation workspace.
        AI models only assist authorized reviewers with triage and never make determinations of wrongdoing.
      </p>
      <AiDisclaimerLabel />
      <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 text-sm space-y-2">
        <h2 className="font-bold">Measured Evaluation & Honest Limits</h2>
        <p className="text-xs text-[var(--sv-ink-muted)]">
          Amharic automated classification and OCR remain experimental (`AMHARIC_PERFORMANCE_LIMITED`) until evaluated
          on native-speaker-reviewed datasets.
        </p>
      </div>
    </div>
  );
}
