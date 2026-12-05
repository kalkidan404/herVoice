"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { CheckCircle2, Clock, Download, Edit3, RefreshCw, Share2, ShieldCheck } from "lucide-react";
import { apiFetch } from "@/lib/api-client";
import { AiDisclaimerLabel } from "@/components/ui/AiDisclaimerLabel";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { registerQuickExitCleanup } from "@/components/ui/QuickExitButton";
import { StatusBadge } from "@/components/ui/StatusBadge";

interface ExtractedAccountItem {
  id: string;
  evidence_file_id: string | null;
  frame_id: string | null;
  possible_duplicate_of_id: string | null;
  display_name: string | null;
  username_or_handle: string | null;
  profile_name: string | null;
  visible_account_id: string | null;
  profile_url: string | null;
  bio_or_description: string | null;
  participant_role: string;
  exact_visible_text: string | null;
  extraction_method: string;
  confidence: number | null;
  verification_status: string;
  corrected_display_name: string | null;
  corrected_username_or_handle: string | null;
  corrected_participant_role: string | null;
  corrected_notes: string | null;
  corrected_at: string | null;
  verified_at: string | null;
  extracted_at: string;
}

interface ExtractedParticipantItem {
  id: string;
  account_id: string | null;
  participant_label: string | null;
  role: string;
  confidence: number | null;
  verification_status: string;
  corrected_role: string | null;
  corrected_label: string | null;
}

interface ExtractedMessageItem {
  id: string;
  sender_label: string | null;
  recipient_label: string | null;
  sequence_no: number;
  message_content: string | null;
  visible_timestamp: string | null;
  platform_indicator: string | null;
  confidence: number | null;
  verification_status: string;
  corrected_sender_label: string | null;
  corrected_recipient_label: string | null;
  corrected_message_content: string | null;
  corrected_visible_timestamp: string | null;
  corrected_at: string | null;
  verified_at: string | null;
}

interface ExtractedSourceItem {
  id: string;
  platform_name: string | null;
  visible_url: string | null;
  conversation_or_post_ref: string | null;
  capture_timestamp_raw: string | null;
  confidence: number | null;
  verification_status: string;
  corrected_platform_name: string | null;
  corrected_visible_url: string | null;
  corrected_at: string | null;
  verified_at: string | null;
}

interface ExtractionSummary {
  status: string;
  latest_job: {
    id: string;
    source_kind: string;
    status: string;
    ocr_engine: string | null;
    extraction_method: string;
    overall_confidence: number | null;
    error_message: string | null;
    attempt_count: number;
    raw_ocr_text: string | null;
    evidence_file_id: string | null;
    frame_id: string | null;
    completed_at: string | null;
  } | null;
  source_metadata: ExtractedSourceItem[];
  accounts: ExtractedAccountItem[];
  participants: ExtractedParticipantItem[];
  messages: ExtractedMessageItem[];
}

interface EvidenceDetail {
  evidence_ref: string;
  incident_id: string | null;
  status: string;
  mode: string;
  manifest_sha256: string | null;
  created_at?: string;
  files?: {
    id: string;
    file_role: string;
    media_type: string;
    size_bytes: number;
    sha256: string;
  }[];
  content_item: { canonical_url: string | null; text_content: string | null; source_mode: string; platform: string } | null;
  snapshot: { canonical_sha256: string; snapshot_chain_hash: string } | null;
  classification: { category: string; model_score: number; explanation: string; limitations: string[] } | null;
  recording_session: {
    id: string;
    session_ref: string;
    status: string;
    processing_status: string;
    original_sha256: string | null;
    duration_ms: number;
    ocr_status: string;
  } | null;
  extracted_frames: {
    id: string;
    frame_seq: number;
    timestamp_ms: number;
    sha256: string;
    extraction_reason: string;
    extracted_at: string;
  }[];
  extraction?: ExtractionSummary;
}

function VerificationOriginBadge({ status }: { status: string }) {
  if (status === "VERIFIED") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-bold text-emerald-700 dark:text-emerald-300">
        <CheckCircle2 className="h-3 w-3" /> Human-verified
      </span>
    );
  }
  if (status === "CORRECTED") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 px-2 py-0.5 text-[10px] font-bold text-amber-800 dark:text-amber-300">
        <Edit3 className="h-3 w-3" /> Human-corrected
      </span>
    );
  }
  if (status === "DISPUTED") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-rose-500/15 px-2 py-0.5 text-[10px] font-bold text-rose-700 dark:text-rose-300">
        Disputed
      </span>
    );
  }
  return (
    <span className="inline-flex items-center rounded-full bg-[var(--sv-surface-alt)] border border-[var(--sv-border)] px-2 py-0.5 text-[10px] font-semibold text-[var(--sv-ink-muted)]">
      Automatically extracted
    </span>
  );
}

export default function EvidenceDetailPage() {
  const params = useParams<{ ref: string }>();
  const [ev, setEv] = useState<EvidenceDetail | null>(null);
  const [decision, setDecision] = useState("RELEVANT_EVIDENCE");
  const [rationale, setRationale] = useState("");
  const [attestation, setAttestation] = useState(false);
  const [integrityRes, setIntegrityRes] = useState<string | null>(null);
  const [retrying, setRetrying] = useState(false);
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  // Inline correction states
  const [editingAccountId, setEditingAccountId] = useState<string | null>(null);
  const [accDisplay, setAccDisplay] = useState("");
  const [accHandle, setAccHandle] = useState("");
  const [accRole, setAccRole] = useState("PARTICIPANT");

  const [editingMessageId, setEditingMessageId] = useState<string | null>(null);
  const [msgSender, setMsgSender] = useState("");
  const [msgRecipient, setMsgRecipient] = useState("");
  const [msgContent, setMsgContent] = useState("");
  const [msgTs, setMsgTs] = useState("");

  // Timeline & Sharing states
  const [timelineEvents, setTimelineEvents] = useState<
    {
      id: string;
      sequence_no: number;
      event_date_or_time: string | null;
      is_time_uncertain: boolean;
      origin: string;
      ai_original_summary: string | null;
      ai_pattern_flags: string[];
      ai_confidence: number | null;
      ai_uncertainty_note: string | null;
      human_approved_summary: string | null;
      human_approved_time: string | null;
      review_status: string;
    }[]
  >([]);
  const [aiLimitations, setAiLimitations] = useState<string>(
    "AI can help identify patterns and organize information, but it may misunderstand context, coded language, sarcasm, cultural expressions, or incomplete conversations. Its suggestions are not proof or legal conclusions. You remain in control of reviewing, editing, and approving the information.",
  );
  const [editingTimelineId, setEditingTimelineId] = useState<string | null>(null);
  const [tlEditText, setTlEditText] = useState("");
  const [tlEditTime, setTlEditTime] = useState("");

  const [shareLinks, setShareLinks] = useState<
    { id: string; scope: string; expires_at: string; is_active: boolean; access_count: number }[]
  >([]);
  const [shareScope, setShareScope] = useState<"READ_METADATA" | "READ_WITH_FILES">("READ_METADATA");
  const [shareMinutes, setShareMinutes] = useState(60);
  const [newShareToken, setNewShareToken] = useState<string | null>(null);

  const refParam = params?.ref;

  const load = React.useCallback(async () => {
    if (!refParam) return;
    const [d, tl, sh] = await Promise.all([
      apiFetch<EvidenceDetail>(`/evidence/${refParam}`),
      apiFetch<{ ai_limitations: string; events: typeof timelineEvents }>(`/evidence/${refParam}/timeline`).catch(() => null),
      apiFetch<{ items: typeof shareLinks }>(`/evidence/${refParam}/shares`).catch(() => null),
    ]);
    setEv(d);
    if (tl) {
      setTimelineEvents(tl.events);
      if (tl.ai_limitations) setAiLimitations(tl.ai_limitations);
    }
    if (sh) setShareLinks(sh.items);
  }, [refParam]);

  useEffect(() => {
    load().catch(() => {});
  }, [load]);

  useEffect(() => {
    return registerQuickExitCleanup(() => {
      setEv(null);
      setTimelineEvents([]);
      setShareLinks([]);
      setNewShareToken(null);
    });
  }, []);

  async function handleGenerateTimeline() {
    if (!ev) return;
    const tl = await apiFetch<{ ai_limitations: string; events: typeof timelineEvents }>(
      `/evidence/${ev.evidence_ref}/timeline/generate`,
      { method: "POST" },
    );
    setTimelineEvents(tl.events);
    if (tl.ai_limitations) setAiLimitations(tl.ai_limitations);
  }

  async function handleReviewTimeline(eventId: string, action: "APPROVE" | "EDIT" | "REJECT") {
    if (!ev) return;
    await apiFetch(`/evidence/${ev.evidence_ref}/timeline/${eventId}`, {
      method: "PATCH",
      body: JSON.stringify({
        action,
        human_approved_summary: action === "EDIT" ? tlEditText : undefined,
        human_approved_time: action === "EDIT" && tlEditTime ? tlEditTime : undefined,
      }),
    });
    setEditingTimelineId(null);
    await load();
  }

  async function handleCreateShare(e: React.FormEvent) {
    e.preventDefault();
    if (!ev) return;
    const res = await apiFetch<{ share_token: string }>(`/evidence/${ev.evidence_ref}/shares`, {
      method: "POST",
      body: JSON.stringify({ scope: shareScope, expires_in_minutes: shareMinutes }),
    });
    setNewShareToken(res.share_token);
    await load();
  }

  async function handleRevokeShare(shareId: string) {
    if (!ev) return;
    await apiFetch(`/evidence/${ev.evidence_ref}/shares/${shareId}/revoke`, { method: "POST" });
    await load();
  }

  async function handleClaim() {
    if (!ev) return;
    await apiFetch(`/review/${ev.evidence_ref}/claim`, { method: "POST" });
    await load();
  }

  async function handleDecision(e: React.FormEvent) {
    e.preventDefault();
    if (!ev) return;
    await apiFetch(`/review/${ev.evidence_ref}/decision`, {
      method: "POST",
      body: JSON.stringify({ decision, rationale, attestation }),
    });
    await load();
  }

  async function handleVerify() {
    if (!ev) return;
    const r = await apiFetch<{ status: string }>(`/evidence/${ev.evidence_ref}/integrity/verify`, { method: "POST" });
    setIntegrityRes(r.status);
  }

  async function handleRetryExtraction() {
    if (!ev) return;
    setRetrying(true);
    setActionMsg(null);
    try {
      await apiFetch(`/evidence/${ev.evidence_ref}/extraction/retry`, { method: "POST" });
      await load();
      setActionMsg("Extraction retried without duplicating existing records.");
    } catch (err) {
      setActionMsg(err instanceof Error ? err.message : "Retry failed");
    } finally {
      setRetrying(false);
    }
  }

  async function verifyAccount(accId: string) {
    if (!ev) return;
    await apiFetch(`/evidence/${ev.evidence_ref}/extraction/accounts/${accId}`, {
      method: "PATCH",
      body: JSON.stringify({ verification_status: "VERIFIED" }),
    });
    await load();
  }

  async function saveAccountCorrection(e: React.FormEvent, accId: string) {
    e.preventDefault();
    if (!ev) return;
    await apiFetch(`/evidence/${ev.evidence_ref}/extraction/accounts/${accId}`, {
      method: "PATCH",
      body: JSON.stringify({
        verification_status: "CORRECTED",
        corrected_display_name: accDisplay || null,
        corrected_username_or_handle: accHandle || null,
        corrected_participant_role: accRole,
      }),
    });
    setEditingAccountId(null);
    await load();
  }

  async function verifyMessage(msgId: string) {
    if (!ev) return;
    await apiFetch(`/evidence/${ev.evidence_ref}/extraction/messages/${msgId}`, {
      method: "PATCH",
      body: JSON.stringify({ verification_status: "VERIFIED" }),
    });
    await load();
  }

  async function saveMessageCorrection(e: React.FormEvent, msgId: string) {
    e.preventDefault();
    if (!ev) return;
    await apiFetch(`/evidence/${ev.evidence_ref}/extraction/messages/${msgId}`, {
      method: "PATCH",
      body: JSON.stringify({
        verification_status: "CORRECTED",
        corrected_sender_label: msgSender || null,
        corrected_recipient_label: msgRecipient || null,
        corrected_message_content: msgContent || null,
        corrected_visible_timestamp: msgTs || null,
      }),
    });
    setEditingMessageId(null);
    await load();
  }

  if (!ev) return <div className="p-6 text-sm">Loading evidence...</div>;

  const originalImageFile = ev.files?.find((f) => f.media_type.startsWith("image/"));
  const extraction = ev.extraction;

  return (
    <div className="space-y-6">
      {ev.mode === "DEMO" && <DemoBanner />}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold font-mono">{ev.evidence_ref}</h1>
          <StatusBadge status={ev.status} />
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={handleClaim} className="rounded-lg border border-[var(--sv-border)] px-3 py-1.5 text-xs font-semibold">
            Claim for Review
          </button>
          <button type="button" onClick={handleVerify} className="inline-flex items-center gap-1 rounded-lg bg-[var(--sv-primary)] px-3 py-1.5 text-xs font-semibold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)]">
            <ShieldCheck className="h-3.5 w-3.5" />
            Verify Integrity {integrityRes ? `(${integrityRes})` : ""}
          </button>
        </div>
      </div>

      {actionMsg && (
        <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface-alt)] px-4 py-2 text-xs">
          {actionMsg}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        {/* 1. Original Evidence */}
        <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-bold uppercase text-[var(--sv-primary)]">1. Original Evidence</h2>
            {originalImageFile && (
              <a
                href={`/api/v1/evidence/${ev.evidence_ref}/files/${originalImageFile.id}`}
                download={`${ev.evidence_ref}.png`}
                className="inline-flex items-center gap-1 rounded-lg border border-[var(--sv-border)] px-2.5 py-1 text-xs font-semibold"
              >
                <Download className="h-3.5 w-3.5" /> Download Original
              </a>
            )}
          </div>

          {originalImageFile && (
            <img
              src={`/api/v1/evidence/${ev.evidence_ref}/files/${originalImageFile.id}`}
              alt={`Original screenshot ${ev.evidence_ref}`}
              className="w-full max-h-80 object-contain rounded-lg border border-[var(--sv-border)] bg-black/5"
            />
          )}

          {ev.content_item?.text_content && <p className="text-sm">{ev.content_item.text_content}</p>}

          <div className="space-y-1 text-[11px] font-mono text-[var(--sv-ink-muted)] break-all">
            {ev.created_at && <div>Captured: {new Date(ev.created_at).toLocaleString()}</div>}
            {originalImageFile && <div>File SHA-256: {originalImageFile.sha256}</div>}
            {ev.manifest_sha256 && <div>Manifest SHA-256: {ev.manifest_sha256}</div>}
            {ev.snapshot && <div>Snapshot SHA-256: {ev.snapshot.canonical_sha256}</div>}
          </div>

          {ev.recording_session && (
            <div className="space-y-3 pt-2 border-t border-[var(--sv-border)]">
              <div className="text-xs font-mono">
                Recording: <strong>{ev.recording_session.session_ref}</strong> • OCR: {ev.recording_session.ocr_status}
              </div>
              {ev.recording_session.original_sha256 && (
                <div className="text-[11px] font-mono text-[var(--sv-ink-muted)] break-all">
                  Recording SHA-256: {ev.recording_session.original_sha256}
                </div>
              )}
              <video
                controls
                src={`/api/v1/recordings/sessions/${ev.recording_session.id}/media`}
                className="w-full max-h-64 rounded-lg bg-black"
              />
              {ev.extracted_frames.length > 0 && (
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 pt-2">
                  {ev.extracted_frames.map((fr) => (
                    <a
                      key={fr.id}
                      href={`/api/v1/recordings/sessions/${ev.recording_session!.id}/frames/${fr.id}/image`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="rounded-lg border border-[var(--sv-border)] p-1.5 text-[10px] font-mono hover:border-[var(--sv-primary)]"
                    >
                      <img
                        src={`/api/v1/recordings/sessions/${ev.recording_session!.id}/frames/${fr.id}/image`}
                        alt={`Frame ${fr.frame_seq}`}
                        className="w-full h-20 object-cover rounded mb-1"
                      />
                      <div>#{fr.frame_seq} ({fr.extraction_reason})</div>
                      <div className="truncate text-[var(--sv-ink-muted)]">{fr.sha256.slice(0, 12)}...</div>
                    </a>
                  ))}
                </div>
              )}
            </div>
          )}

          <div className="rounded-lg bg-[var(--sv-surface-alt)] p-3 text-xs">
            <strong>Account Attribution Notice:</strong> Extraction identifies visible platform accounts and labels, not real-world identities.
          </div>
        </section>

        {/* 2. Extraction Details & AI Interpretation */}
        <div className="space-y-6">
          <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-bold uppercase text-[var(--sv-primary)]">2. Extraction Details</h2>
              <button
                type="button"
                disabled={retrying}
                onClick={handleRetryExtraction}
                className="inline-flex items-center gap-1 rounded-lg border border-[var(--sv-primary)] px-2.5 py-1 text-xs font-semibold text-[var(--sv-primary)] disabled:opacity-50"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${retrying ? "animate-spin" : ""}`} />
                Retry Extraction
              </button>
            </div>

            {extraction?.latest_job ? (
              <div className="space-y-2 text-xs">
                <div className="grid grid-cols-2 gap-2">
                  <div>Status: <strong>{extraction.latest_job.status}</strong></div>
                  <div>
                    Confidence:{" "}
                    <strong>
                      {extraction.latest_job.overall_confidence !== null
                        ? `${Math.round(extraction.latest_job.overall_confidence * 100)}%`
                        : "N/A"}
                    </strong>
                  </div>
                  <div>Method: <span className="font-mono">{extraction.latest_job.extraction_method}</span></div>
                  <div>OCR Engine: <span className="font-mono">{extraction.latest_job.ocr_engine || "N/A"}</span></div>
                  <div>Source Ref: <span className="font-mono">{ev.evidence_ref}</span></div>
                  <div>Attempts: {extraction.latest_job.attempt_count}</div>
                </div>
                {extraction.latest_job.error_message && (
                  <div className="rounded-lg bg-rose-500/10 border border-rose-500/30 p-2 text-rose-700 dark:text-rose-300">
                    {extraction.latest_job.error_message}
                  </div>
                )}
                {extraction.latest_job.raw_ocr_text && (
                  <details className="pt-1">
                    <summary className="cursor-pointer font-semibold text-[var(--sv-ink-muted)]">
                      Inspect Raw OCR Text (Optional)
                    </summary>
                    <pre className="mt-2 max-h-40 overflow-auto rounded-lg bg-[var(--sv-bg)] border border-[var(--sv-border)] p-2.5 text-[11px] whitespace-pre-wrap">
                      {extraction.latest_job.raw_ocr_text}
                    </pre>
                  </details>
                )}
              </div>
            ) : (
              <p className="text-xs text-[var(--sv-ink-muted)]">Extraction has not run for this record yet.</p>
            )}
          </section>

          <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-3">
            <h2 className="text-sm font-bold uppercase text-[var(--sv-primary)]">AI Classification</h2>
            <AiDisclaimerLabel />
            {ev.classification ? (
              <div className="space-y-2 text-sm">
                <div>Category: <strong>{ev.classification.category}</strong> (score: {ev.classification.model_score})</div>
                <p className="text-xs text-[var(--sv-ink-muted)]">{ev.classification.explanation}</p>
              </div>
            ) : (
              <p className="text-xs text-[var(--sv-ink-muted)]">No AI classification recorded.</p>
            )}
          </section>
        </div>
      </div>

      {/* 3. Extracted Information (Structured People, Participants, Messages, Source) */}
      <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-bold uppercase text-[var(--sv-primary)]">3. Extracted Information</h2>
            <p className="text-xs text-[var(--sv-ink-muted)]">
              Automatically extracted observations are preserved separately from human verifications and corrections.
            </p>
          </div>
          {extraction && <StatusBadge status={extraction.status} />}
        </div>

        {/* Source / Platform Metadata */}
        {extraction && extraction.source_metadata.length > 0 && (
          <div className="space-y-2">
            <h3 className="text-xs font-bold uppercase text-[var(--sv-ink-muted)]">Source & Platform</h3>
            <div className="grid gap-3 md:grid-cols-2">
              {extraction.source_metadata.map((src) => (
                <div key={src.id} className="rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <strong>{src.corrected_platform_name || src.platform_name || "Unknown Platform"}</strong>
                    <VerificationOriginBadge status={src.verification_status} />
                  </div>
                  {(src.corrected_visible_url || src.visible_url) && (
                    <div className="font-mono text-[11px] break-all">
                      URL: {src.corrected_visible_url || src.visible_url}
                    </div>
                  )}
                  {src.conversation_or_post_ref && <div>Conversation/Post: {src.conversation_or_post_ref}</div>}
                  {src.capture_timestamp_raw && <div>Visible Timestamp: {src.capture_timestamp_raw}</div>}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Identified People & Accounts */}
        <div className="space-y-2">
          <h3 className="text-xs font-bold uppercase text-[var(--sv-ink-muted)]">
            Identified People & Accounts ({extraction?.accounts.length || 0})
          </h3>
          {!extraction || extraction.accounts.length === 0 ? (
            <p className="text-xs text-[var(--sv-ink-muted)]">No people or accounts extracted.</p>
          ) : (
            <div className="grid gap-3 md:grid-cols-2">
              {extraction.accounts.map((acc) => {
                const effName = acc.corrected_display_name ?? acc.display_name;
                const effHandle = acc.corrected_username_or_handle ?? acc.username_or_handle;
                const effRole = acc.corrected_participant_role ?? acc.participant_role;
                return (
                  <div key={acc.id} className="rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] p-3.5 text-xs space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <span className="font-bold text-sm">{effName || effHandle || "Unnamed account"}</span>
                        {effHandle && effName && (
                          <span className="ml-2 font-mono text-[var(--sv-primary)]">{effHandle}</span>
                        )}
                      </div>
                      <VerificationOriginBadge status={acc.verification_status} />
                    </div>

                    <div className="flex flex-wrap gap-2 text-[11px] text-[var(--sv-ink-muted)]">
                      <span>Role: <strong>{effRole}</strong></span>
                      {acc.confidence !== null && <span>• Confidence: {Math.round(acc.confidence * 100)}%</span>}
                      {acc.possible_duplicate_of_id && (
                        <span className="text-amber-700 dark:text-amber-300 font-semibold">• Possible duplicate name</span>
                      )}
                    </div>

                    {acc.visible_account_id && <div>Account ID: <span className="font-mono">{acc.visible_account_id}</span></div>}
                    {acc.profile_url && <div className="break-all">Profile URL: <span className="font-mono">{acc.profile_url}</span></div>}
                    {acc.bio_or_description && <div>Bio: {acc.bio_or_description}</div>}

                    {acc.verification_status === "CORRECTED" && (
                      <div className="rounded bg-[var(--sv-surface-alt)] p-2 text-[11px] text-[var(--sv-ink-muted)]">
                        Original extracted: {acc.display_name || "—"} {acc.username_or_handle ? `(${acc.username_or_handle})` : ""} [{acc.participant_role}]
                      </div>
                    )}

                    <div className="flex flex-wrap gap-2 pt-1">
                      <button
                        type="button"
                        onClick={() => verifyAccount(acc.id)}
                        className="rounded border border-emerald-600/40 px-2 py-0.5 text-[11px] font-semibold text-emerald-700 dark:text-emerald-300"
                      >
                        Mark Verified
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setEditingAccountId(editingAccountId === acc.id ? null : acc.id);
                          setAccDisplay(effName || "");
                          setAccHandle(effHandle || "");
                          setAccRole(effRole);
                        }}
                        className="rounded border border-[var(--sv-border)] px-2 py-0.5 text-[11px] font-semibold"
                      >
                        Correct
                      </button>
                    </div>

                    {editingAccountId === acc.id && (
                      <form onSubmit={(e) => saveAccountCorrection(e, acc.id)} className="space-y-2 pt-2 border-t border-[var(--sv-border)]">
                        <input
                          type="text"
                          value={accDisplay}
                          onChange={(e) => setAccDisplay(e.target.value)}
                          placeholder="Corrected display name"
                          className="w-full rounded border border-[var(--sv-border)] bg-[var(--sv-surface)] px-2 py-1 text-xs"
                        />
                        <input
                          type="text"
                          value={accHandle}
                          onChange={(e) => setAccHandle(e.target.value)}
                          placeholder="Corrected @handle"
                          className="w-full rounded border border-[var(--sv-border)] bg-[var(--sv-surface)] px-2 py-1 text-xs"
                        />
                        <select
                          value={accRole}
                          onChange={(e) => setAccRole(e.target.value)}
                          className="w-full rounded border border-[var(--sv-border)] bg-[var(--sv-surface)] px-2 py-1 text-xs"
                        >
                          <option value="SENDER">SENDER</option>
                          <option value="RECIPIENT">RECIPIENT</option>
                          <option value="PARTICIPANT">PARTICIPANT</option>
                          <option value="MENTIONED">MENTIONED</option>
                          <option value="UNKNOWN">UNKNOWN</option>
                        </select>
                        <button type="submit" className="rounded bg-[var(--sv-primary)] px-3 py-1 text-xs font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)]">
                          Save Correction
                        </button>
                      </form>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Extracted Messages */}
        <div className="space-y-2">
          <h3 className="text-xs font-bold uppercase text-[var(--sv-ink-muted)]">
            Extracted Messages & Conversation Sequence ({extraction?.messages.length || 0})
          </h3>
          {!extraction || extraction.messages.length === 0 ? (
            <p className="text-xs text-[var(--sv-ink-muted)]">No structured messages extracted.</p>
          ) : (
            <div className="space-y-2">
              {extraction.messages.map((msg) => {
                const effSender = msg.corrected_sender_label ?? msg.sender_label;
                const effRecipient = msg.corrected_recipient_label ?? msg.recipient_label;
                const effBody = msg.corrected_message_content ?? msg.message_content;
                const effTs = msg.corrected_visible_timestamp ?? msg.visible_timestamp;
                return (
                  <div key={msg.id} className="rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] p-3 text-xs space-y-1.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="font-semibold">
                        #{msg.sequence_no} • {effSender || "Unknown sender"}
                        {effRecipient ? ` → ${effRecipient}` : ""}
                        {effTs && <span className="ml-2 font-mono text-[11px] text-[var(--sv-ink-muted)]">[{effTs}]</span>}
                      </div>
                      <VerificationOriginBadge status={msg.verification_status} />
                    </div>
                    <p className="text-sm">{effBody}</p>
                    {msg.verification_status === "CORRECTED" && (
                      <div className="rounded bg-[var(--sv-surface-alt)] p-2 text-[11px] text-[var(--sv-ink-muted)]">
                        Original extracted: {msg.sender_label || "—"}: {msg.message_content}
                      </div>
                    )}
                    <div className="flex flex-wrap gap-2 pt-1">
                      <button
                        type="button"
                        onClick={() => verifyMessage(msg.id)}
                        className="rounded border border-emerald-600/40 px-2 py-0.5 text-[11px] font-semibold text-emerald-700 dark:text-emerald-300"
                      >
                        Mark Verified
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setEditingMessageId(editingMessageId === msg.id ? null : msg.id);
                          setMsgSender(effSender || "");
                          setMsgRecipient(effRecipient || "");
                          setMsgContent(effBody || "");
                          setMsgTs(effTs || "");
                        }}
                        className="rounded border border-[var(--sv-border)] px-2 py-0.5 text-[11px] font-semibold"
                      >
                        Correct
                      </button>
                    </div>
                    {editingMessageId === msg.id && (
                      <form onSubmit={(e) => saveMessageCorrection(e, msg.id)} className="space-y-2 pt-2 border-t border-[var(--sv-border)]">
                        <div className="grid sm:grid-cols-3 gap-2">
                          <input
                            type="text"
                            value={msgSender}
                            onChange={(e) => setMsgSender(e.target.value)}
                            placeholder="Corrected sender"
                            className="rounded border border-[var(--sv-border)] bg-[var(--sv-surface)] px-2 py-1 text-xs"
                          />
                          <input
                            type="text"
                            value={msgRecipient}
                            onChange={(e) => setMsgRecipient(e.target.value)}
                            placeholder="Corrected recipient"
                            className="rounded border border-[var(--sv-border)] bg-[var(--sv-surface)] px-2 py-1 text-xs"
                          />
                          <input
                            type="text"
                            value={msgTs}
                            onChange={(e) => setMsgTs(e.target.value)}
                            placeholder="Corrected timestamp"
                            className="rounded border border-[var(--sv-border)] bg-[var(--sv-surface)] px-2 py-1 text-xs"
                          />
                        </div>
                        <textarea
                          rows={2}
                          value={msgContent}
                          onChange={(e) => setMsgContent(e.target.value)}
                          placeholder="Corrected message text"
                          className="w-full rounded border border-[var(--sv-border)] bg-[var(--sv-surface)] px-2 py-1 text-xs"
                        />
                        <button type="submit" className="rounded bg-[var(--sv-primary)] px-3 py-1 text-xs font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)]">
                          Save Correction
                        </button>
                      </form>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </section>

      {/* 4. Human-Reviewed AI Timeline */}
      <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Clock className="h-4 w-4 text-[var(--sv-primary)]" />
            <h2 className="text-sm font-bold uppercase text-[var(--sv-primary)]">4. Human-Reviewed Incident Timeline</h2>
          </div>
          <button
            type="button"
            onClick={handleGenerateTimeline}
            className="rounded-lg border border-[var(--sv-primary)] px-3 py-1.5 text-xs font-semibold text-[var(--sv-primary)] hover:bg-[var(--sv-surface-alt)]"
          >
            Generate AI Timeline Suggestions
          </button>
        </div>

        <div className="rounded-lg border border-[var(--sv-border)] bg-[var(--sv-surface-alt)] p-3 text-xs leading-relaxed text-[var(--sv-ink-muted)]">
          <strong className="text-[#EEF6FF]">AI Limitations:</strong> {aiLimitations}
        </div>

        {timelineEvents.length === 0 ? (
          <p className="text-xs text-[var(--sv-ink-muted)]">No timeline events generated yet.</p>
        ) : (
          <div className="space-y-3">
            {timelineEvents.map((evItem) => (
              <div key={evItem.id} className="rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] p-3.5 text-xs space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="font-semibold">
                    #{evItem.sequence_no} •{" "}
                    {evItem.human_approved_time || evItem.event_date_or_time || "Timestamp unknown / uncertain"}{" "}
                    <span className="ml-1 text-[10px] text-[var(--sv-ink-muted)]">
                      ({evItem.origin} • Source: {ev.evidence_ref})
                    </span>
                  </div>
                  <StatusBadge status={evItem.review_status} />
                </div>

                {evItem.ai_original_summary && (
                  <div className="text-[var(--sv-ink-muted)]">
                    <strong>AI Suggestion:</strong> {evItem.ai_original_summary}
                  </div>
                )}
                {evItem.human_approved_summary && (
                  <div className="text-[#EEF6FF]">
                    <strong>Human-Reviewed Summary:</strong> {evItem.human_approved_summary}
                  </div>
                )}
                {evItem.ai_uncertainty_note && (
                  <div className="text-[11px] text-amber-200">{evItem.ai_uncertainty_note}</div>
                )}

                <div className="flex flex-wrap gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => handleReviewTimeline(evItem.id, "APPROVE")}
                    className="rounded border border-emerald-500/40 px-2.5 py-0.5 font-semibold text-emerald-300"
                  >
                    Approve
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setEditingTimelineId(editingTimelineId === evItem.id ? null : evItem.id);
                      setTlEditText(evItem.human_approved_summary || evItem.ai_original_summary || "");
                      setTlEditTime(evItem.human_approved_time || evItem.event_date_or_time || "");
                    }}
                    className="rounded border border-[var(--sv-border)] px-2.5 py-0.5 font-semibold"
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    onClick={() => handleReviewTimeline(evItem.id, "REJECT")}
                    className="rounded border border-rose-500/40 px-2.5 py-0.5 font-semibold text-rose-300"
                  >
                    Reject
                  </button>
                </div>

                {editingTimelineId === evItem.id && (
                  <div className="space-y-2 pt-2 border-t border-[var(--sv-border)]">
                    <input
                      type="text"
                      value={tlEditTime}
                      onChange={(e) => setTlEditTime(e.target.value)}
                      placeholder="Verified timestamp (leave blank if unknown)"
                      className="w-full rounded border border-[var(--sv-border)] bg-[var(--sv-surface)] px-2.5 py-1 text-xs"
                    />
                    <textarea
                      rows={2}
                      value={tlEditText}
                      onChange={(e) => setTlEditText(e.target.value)}
                      className="w-full rounded border border-[var(--sv-border)] bg-[var(--sv-surface)] px-2.5 py-1 text-xs"
                    />
                    <button
                      type="button"
                      onClick={() => handleReviewTimeline(evItem.id, "EDIT")}
                      className="rounded bg-[var(--sv-primary)] px-3 py-1 text-xs font-bold text-[var(--sv-on-primary)]"
                    >
                      Save Human Edit
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      {/* 5. Scoped, Expiring Evidence Sharing */}
      <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-4">
        <div className="flex items-center gap-2">
          <Share2 className="h-4 w-4 text-[var(--sv-primary)]" />
          <h2 className="text-sm font-bold uppercase text-[var(--sv-primary)]">5. Controlled, Expiring Evidence Sharing</h2>
        </div>
        <p className="text-xs text-[var(--sv-ink-muted)]">
          Evidence is private by default. Create a scoped, expiring share token (transmitted via header, never query URLs) and revoke access at any time.
        </p>

        <form onSubmit={handleCreateShare} className="flex flex-wrap items-center gap-3 text-xs">
          <select
            value={shareScope}
            onChange={(e) => setShareScope(e.target.value as "READ_METADATA" | "READ_WITH_FILES")}
            className="rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3 py-1.5"
          >
            <option value="READ_METADATA">Metadata Only</option>
            <option value="READ_WITH_FILES">Metadata + File Hashes</option>
          </select>
          <select
            value={shareMinutes}
            onChange={(e) => setShareMinutes(Number(e.target.value))}
            className="rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3 py-1.5"
          >
            <option value={30}>Expires in 30 minutes</option>
            <option value={60}>Expires in 1 hour</option>
            <option value={1440}>Expires in 24 hours</option>
          </select>
          <button
            type="submit"
            className="rounded-lg bg-[var(--sv-primary)] px-3.5 py-1.5 font-bold text-[var(--sv-on-primary)] sv-glow-sm"
          >
            Create Expiring Share Token
          </button>
        </form>

        {newShareToken && (
          <div className="rounded-lg border border-[#6A93F8]/45 bg-[var(--sv-bg)] p-3 text-xs space-y-1">
            <div className="font-bold text-[#B8D4FF]">One-Time Share Token (copy now; stored hashed):</div>
            <div className="font-mono break-all text-[#EEF6FF]">{newShareToken}</div>
          </div>
        )}

        {shareLinks.length > 0 && (
          <div className="space-y-2 text-xs">
            {shareLinks.map((sl) => (
              <div key={sl.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3 py-2">
                <div>
                  <span className="font-semibold">{sl.scope}</span> • Expires {new Date(sl.expires_at).toLocaleString()} • Views: {sl.access_count}
                </div>
                {sl.is_active ? (
                  <button
                    type="button"
                    onClick={() => handleRevokeShare(sl.id)}
                    className="rounded border border-rose-500/40 px-2.5 py-0.5 font-semibold text-rose-300"
                  >
                    Revoke
                  </button>
                ) : (
                  <span className="text-[var(--sv-ink-muted)]">Inactive / Revoked</span>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      {/* 6. Human Review */}
      <section className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-4">
        <h2 className="text-sm font-bold uppercase text-[var(--sv-primary)]">6. Human Review Decision</h2>
        <form onSubmit={handleDecision} className="space-y-3 max-w-xl">
          <select
            value={decision}
            onChange={(e) => setDecision(e.target.value)}
            className="w-full rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3 py-2 text-sm"
          >
            <option value="RELEVANT_EVIDENCE">RELEVANT_EVIDENCE</option>
            <option value="REJECTED">REJECTED</option>
            <option value="INCOMPLETE">INCOMPLETE</option>
            <option value="SOURCE_UNAVAILABLE">SOURCE_UNAVAILABLE</option>
          </select>
          <textarea
            rows={3}
            minLength={20}
            required
            value={rationale}
            onChange={(e) => setRationale(e.target.value)}
            placeholder="Reviewer rationale (minimum 20 characters)..."
            className="w-full rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3 py-2 text-sm"
          />
          <label className="flex items-center gap-2 text-xs">
            <input type="checkbox" checked={attestation} onChange={(e) => setAttestation(e.target.checked)} required />
            <span>I attest that I independently reviewed the source material.</span>
          </label>
          <button type="submit" className="rounded-xl bg-[var(--sv-primary)] px-4 py-2 text-sm font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)]">
            Record Human Decision
          </button>
        </form>
      </section>
    </div>
  );
}
