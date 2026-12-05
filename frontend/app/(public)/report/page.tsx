"use client";

import React, { useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api-client";
import { EmergencyCard } from "@/components/ui/EmergencyCard";

export default function ReportPage() {
  const [incidentType, setIncidentType] = useState("cyberstalking");
  const [description, setDescription] = useState("");
  const [linkUrl, setLinkUrl] = useState("");
  const [consentReview, setConsentReview] = useState(true);
  const [consentContact, setConsentContact] = useState(false);
  const [contactValue, setContactValue] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<{ public_ref: string; tracking_code: string; message: string } | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiFetch<{ public_ref: string; tracking_code: string; message: string }>("/reports", {
        method: "POST",
        body: JSON.stringify({
          incident_type: incidentType,
          description: description || null,
          consent_evidence_review: consentReview,
          consent_contact: consentContact,
          consent_disclosure: false,
          contact_value: consentContact ? contactValue : null,
          links: linkUrl.trim() ? [{ url: linkUrl.trim(), link_role: "content" }] : [],
        }),
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Submission failed");
    } finally {
      setSubmitting(false);
    }
  }

  if (result) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-12 space-y-6">
        <title>Form — SafeVoice</title>
        <div className="rounded-2xl border-2 border-[var(--sv-primary)] bg-[var(--sv-surface)] p-6 space-y-4">
          <h1 className="text-2xl font-bold">Report Submitted</h1>
          <p className="text-sm text-[var(--sv-ink-muted)]">{result.message}</p>
          <div className="rounded-xl bg-[var(--sv-surface-alt)] p-4 space-y-2 font-mono text-sm">
            <div>Reference: <strong>{result.public_ref}</strong></div>
            <div>One-time Tracking Code: <strong>{result.tracking_code}</strong></div>
          </div>
          <Link href="/track" className="inline-block rounded-lg bg-[var(--sv-primary)] px-4 py-2 text-sm font-semibold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] transition">
            Go to Track Report
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-10 space-y-6">
      <title>Form — SafeVoice</title>
      <EmergencyCard compact />
      <div>
        <h1 className="text-3xl font-bold">Report an Incident Anonymously</h1>
        <p className="mt-1 text-sm text-[var(--sv-ink-muted)]">
          You control what you share. Contact details are optional and encrypted.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-5 rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6">
        <div>
          <label className="block text-sm font-semibold mb-1">Type of incident</label>
          <select
            value={incidentType}
            onChange={(e) => setIncidentType(e.target.value)}
            className="w-full rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3 py-2 text-sm"
          >
            <option value="cyberstalking">Cyberstalking / Location Tracking</option>
            <option value="sextortion">Sextortion / Blackmail</option>
            <option value="targeted_harassment">Targeted Harassment / Pile-on</option>
            <option value="threats">Threats & Intimidation</option>
            <option value="other">Other / Not Sure</option>
          </select>
        </div>

        <div>
          <label className="block text-sm font-semibold mb-1">Public content URL (optional)</label>
          <input
            type="url"
            value={linkUrl}
            onChange={(e) => setLinkUrl(e.target.value)}
            placeholder="https://www.youtube.com/watch?v=..."
            className="w-full rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3 py-2 text-sm"
          />
        </div>

        <div>
          <label className="block text-sm font-semibold mb-1">What happened (optional)</label>
          <textarea
            rows={4}
            maxLength={5000}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describe what occurred. Avoid sharing passwords or ID numbers."
            className="w-full rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3 py-2 text-sm"
          />
        </div>

        <label className="flex items-start gap-2 text-sm">
          <input type="checkbox" checked={consentContact} onChange={(e) => setConsentContact(e.target.checked)} className="mt-1" />
          <span>Optional: You may contact me about this report</span>
        </label>

        {consentContact && (
          <input
            type="text"
            value={contactValue}
            onChange={(e) => setContactValue(e.target.value)}
            placeholder="Phone, email, or preferred contact handle"
            className="w-full rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3 py-2 text-sm"
          />
        )}

        <label className="flex items-start gap-2 text-sm font-medium">
          <input type="checkbox" checked={consentReview} onChange={(e) => setConsentReview(e.target.checked)} className="mt-1" required />
          <span>I consent to authorized SafeVoice reviewers examining this report and preserving submitted evidence.</span>
        </label>

        {error && <p className="text-sm font-semibold text-[#B3261E]">{error}</p>}

        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded-xl bg-[var(--sv-primary)] py-3 text-sm font-bold text-[var(--sv-on-primary)] sv-glow hover:bg-[var(--sv-primary-hover)] transition"
        >
          {submitting ? "Submitting..." : "Submit Anonymous Report"}
        </button>
      </form>
    </div>
  );
}
