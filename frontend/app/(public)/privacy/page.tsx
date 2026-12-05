import React from "react";

export default function PrivacyPage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-10 space-y-4">
      <h1 className="text-3xl font-bold">Privacy & Data Retention</h1>
      <p className="text-sm leading-relaxed">
        SafeVoice minimizes personal data collection. Anonymous reports do not require contact details.
        Sensitive fields are encrypted with AES-256-GCM, tracking codes are stored only as Argon2id hashes,
        and public pages never expose restricted incident or evidence records.
      </p>
    </div>
  );
}
