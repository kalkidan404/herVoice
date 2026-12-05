"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  Archive,
  Bookmark,
  Camera,
  CheckCircle2,
  Download,
  Film,
  Pause,
  Play,
  Radio,
  Search,
  ShieldCheck,
  Sparkles,
  Square,
  UploadCloud,
  X,
} from "lucide-react";
import {
  apiFetch,
  ExtractedFrame,
  RecordingSession,
  RecordingState,
  TranscriptEntry,
} from "@/lib/api-client";
import { AiDisclaimerLabel } from "@/components/ui/AiDisclaimerLabel";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { registerQuickExitCleanup } from "@/components/ui/QuickExitButton";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { useI18n } from "@/lib/i18n/I18nProvider";

interface IncidentOption {
  id: string;
  public_ref: string;
  incident_type: string;
  status: string;
}

interface VaultFile {
  id: string;
  file_role: string;
  media_type: string;
  size_bytes: number;
  sha256: string;
  created_at: string;
}

interface VaultItem {
  id: string;
  evidence_ref: string;
  kind: "SCREENSHOT" | "RECORDING";
  status: string;
  mode: string;
  incident_id: string | null;
  incident_public_ref: string | null;
  manifest_sha256: string | null;
  created_at: string;
  files: VaultFile[];
  extraction_summary?: {
    status: string;
    account_count: number;
    message_count: number;
    platform_name: string | null;
    accounts_preview: {
      display_name: string | null;
      username_or_handle: string | null;
      participant_role: string;
      verification_status: string;
    }[];
  };
  recording_session: {
    id: string;
    session_ref: string;
    original_sha256: string | null;
    duration_ms: number;
    processing_status: string;
  } | null;
}

interface PendingScreenshot {
  blob: Blob;
  previewUrl: string;
  capturedAt: string;
  sourceType: string;
  idempotencyKey: string;
}

interface AiAnalysisResult {
  entry_id: string;
  frame_id: string | null;
  timestamp_ms: number;
  predicted_category: string;
  confidence: number;
  context_flags: string[];
  explanation: string;
  limitations: string[];
}

export function LiveCaptureStudio({ incidentId: initialIncidentId }: { incidentId?: string }) {
  const { locale, t } = useI18n();
  const [supported, setSupported] = useState(true);
  const [authorized, setAuthorized] = useState(false);
  const [incidents, setIncidents] = useState<IncidentOption[]>([]);
  const [selectedIncidentId, setSelectedIncidentId] = useState<string>(initialIncidentId || "");

  // Instant Screenshot state
  const [pendingShot, setPendingShot] = useState<PendingScreenshot | null>(null);
  const [savingShot, setSavingShot] = useState(false);
  const [shotConfirmation, setShotConfirmation] = useState<{
    evidence_ref: string;
    sha256: string;
    duplicate?: boolean;
  } | null>(null);

  // Evidence Vault state
  const [vaultItems, setVaultItems] = useState<VaultItem[]>([]);
  const [vaultQuery, setVaultQuery] = useState("");
  const [vaultKind, setVaultKind] = useState<"ALL" | "SCREENSHOT" | "RECORDING">("ALL");
  const [verifyResults, setVerifyResults] = useState<Record<string, string>>({});
  const [vaultLightbox, setVaultLightbox] = useState<{
    evidence_ref: string;
    file: VaultFile;
    created_at: string;
    incident_public_ref: string | null;
  } | null>(null);

  // Continuous Recording state
  const [state, setState] = useState<RecordingState>("READY");
  const [activeSession, setActiveSession] = useState<RecordingSession | null>(null);
  const [savedSessions, setSavedSessions] = useState<RecordingSession[]>([]);
  const [viewingSession, setViewingSession] = useState<RecordingSession | null>(null);

  const [sourceType, setSourceType] = useState<string>("unknown");
  const [durationMs, setDurationMs] = useState(0);
  const [uploadedChunks, setUploadedChunks] = useState(0);
  const [totalChunks, setTotalChunks] = useState(0);
  const [capturedScreenshots, setCapturedScreenshots] = useState(0);
  const [uploadedScreenshots, setUploadedScreenshots] = useState(0);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [bookmarkLabel, setBookmarkLabel] = useState("");
  const [bookmarks, setBookmarks] = useState<{ timestamp_ms: number; label: string }[]>([]);

  const [frames, setFrames] = useState<ExtractedFrame[]>([]);
  const [lightboxFrame, setLightboxFrame] = useState<ExtractedFrame | null>(null);
  const [transcript, setTranscript] = useState<TranscriptEntry[]>([]);
  const [transcriptStatus, setTranscriptStatus] = useState<string>("PENDING");
  const [selectedEntryIds, setSelectedEntryIds] = useState<string[]>([]);
  const [aiResults, setAiResults] = useState<AiAnalysisResult[]>([]);
  const [editedTexts, setEditedTexts] = useState<Record<string, string>>({});

  const streamRef = useRef<MediaStream | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const hiddenVideoRef = useRef<HTMLVideoElement | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const frameSamplerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const seqRef = useRef(0);
  const frameSeqRef = useRef(0);
  const lastFrameTimeRef = useRef(0);
  const prevLumaRef = useRef<Uint8Array | null>(null);
  const startTimeRef = useRef<number>(0);
  const pausedAccRef = useRef<number>(0);
  const pauseStartRef = useRef<number>(0);
  const pendingUploadsRef = useRef<Promise<void>[]>([]);
  const playbackVideoRef = useRef<HTMLVideoElement | null>(null);

  useEffect(() => {
    return registerQuickExitCleanup(() => {
      try {
        if (recorderRef.current && recorderRef.current.state !== "inactive") {
          recorderRef.current.stop();
        }
      } catch {
        // Ignore recorder stop errors during emergency exit
      }
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
        streamRef.current = null;
      }
      if (timerRef.current) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }
      if (frameSamplerRef.current) {
        clearInterval(frameSamplerRef.current);
        frameSamplerRef.current = null;
      }
      setPendingShot((prev) => {
        if (prev?.previewUrl) URL.revokeObjectURL(prev.previewUrl);
        return null;
      });
      setVaultLightbox(null);
      setLightboxFrame(null);
      setVaultItems([]);
      setFrames([]);
      setTranscript([]);
      setAiResults([]);
    });
  }, []);

  const refreshVault = useCallback(async (q = vaultQuery, kind = vaultKind) => {
    try {
      const params = new URLSearchParams();
      if (q.trim()) params.set("q", q.trim());
      if (kind !== "ALL") params.set("kind", kind);
      const res = await apiFetch<{ items: VaultItem[] }>(`/evidence/vault?${params.toString()}`);
      setVaultItems(res.items);
    } catch {
      // Ignore if unauthenticated
    }
  }, [vaultQuery, vaultKind]);

  const loadArtifacts = useCallback(async (sessionId: string) => {
    const [sessDet, fr, tr] = await Promise.all([
      apiFetch<RecordingSession>(`/recordings/sessions/${sessionId}`),
      apiFetch<{ items: ExtractedFrame[] }>(`/recordings/sessions/${sessionId}/frames`),
      apiFetch<{ status: string; entries: TranscriptEntry[] }>(`/recordings/sessions/${sessionId}/transcript`),
    ]);
    setViewingSession(sessDet);
    setFrames(fr.items);
    setTranscriptStatus(tr.status || sessDet.processing_status);
    setTranscript(tr.entries);
    if (sessDet.bookmarks) {
      setBookmarks(sessDet.bookmarks.map((b) => ({ timestamp_ms: b.timestamp_ms, label: b.label })));
    }
  }, []);

  const refreshGallery = useCallback(async () => {
    try {
      const res = await apiFetch<{ items: RecordingSession[] }>("/recordings/sessions");
      setSavedSessions(res.items);
      if (!viewingSession && res.items.length > 0) {
        await loadArtifacts(res.items[0].id);
      }
    } catch {
      // Ignore
    }
  }, [loadArtifacts, viewingSession]);

  useEffect(() => {
    const ok =
      typeof navigator !== "undefined" &&
      Boolean(navigator.mediaDevices?.getDisplayMedia) &&
      typeof MediaRecorder !== "undefined";
    setSupported(ok);

    apiFetch<{ items: IncidentOption[] }>("/incidents")
      .then((d) => setIncidents(d.items))
      .catch(() => {});

    refreshVault().catch(() => {});
    refreshGallery().catch(() => {});

    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      if (frameSamplerRef.current) clearInterval(frameSamplerRef.current);
      streamRef.current?.getTracks().forEach((t) => t.stop());
    };
  }, [refreshGallery, refreshVault]);

  // Instant Screenshot Workflow (works without starting continuous recording)
  async function handleTakeScreenshot() {
    setErrorMsg(null);
    setShotConfirmation(null);
    if (!supported) {
      setErrorMsg("Screen capture is not supported in this browser. Use Manual Upload fallback.");
      return;
    }

    let stream = streamRef.current;
    const hasLiveTrack = stream && stream.getVideoTracks().some((t) => t.readyState === "live");

    if (!hasLiveTrack) {
      try {
        stream = await navigator.mediaDevices.getDisplayMedia({
          video: { frameRate: { ideal: 15, max: 30 } },
          audio: false,
        });
        streamRef.current = stream;
        const track = stream.getVideoTracks()[0];
        if (track) {
          track.onended = () => {
            if (recorderRef.current && (recorderRef.current.state === "recording" || recorderRef.current.state === "paused")) {
              recorderRef.current.stop();
            }
            streamRef.current = null;
          };
        }
      } catch {
        setErrorMsg("Screen sharing permission was denied or cancelled.");
        return;
      }
    }

    const activeStream = stream!;
    const track = activeStream.getVideoTracks()[0];
    const settings = track?.getSettings?.() as MediaTrackSettings & { displaySurface?: string };
    const surface = settings?.displaySurface || "screen_capture";
    setSourceType(surface);

    const video = hiddenVideoRef.current;
    if (!video) return;
    if (video.srcObject !== activeStream) {
      video.srcObject = activeStream;
      await new Promise<void>((resolve) => {
        video.onloadedmetadata = () => {
          video.play().then(resolve).catch(resolve);
        };
      });
      await new Promise((r) => setTimeout(r, 150));
    }

    if (video.videoWidth === 0 || video.videoHeight === 0) {
      setErrorMsg("Could not read frame dimensions from the selected screen.");
      return;
    }

    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    canvas.toBlob((blob) => {
      if (!blob) {
        setErrorMsg("Failed to encode PNG screenshot.");
        return;
      }
      if (pendingShot?.previewUrl) {
        URL.revokeObjectURL(pendingShot.previewUrl);
      }
      const previewUrl = URL.createObjectURL(blob);
      setPendingShot({
        blob,
        previewUrl,
        capturedAt: new Date().toISOString(),
        sourceType: surface,
        idempotencyKey: `shot-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      });
    }, "image/png");
  }

  async function saveScreenshotToVault() {
    if (!pendingShot) return;
    setSavingShot(true);
    setErrorMsg(null);
    try {
      const params = new URLSearchParams({
        captured_at: pendingShot.capturedAt,
        source_type: pendingShot.sourceType,
        language_hint: locale,
      });
      if (selectedIncidentId) params.set("incident_id", selectedIncidentId);

      const res = await apiFetch<{
        evidence_ref: string;
        sha256: string;
        duplicate: boolean;
      }>(`/evidence/screenshots?${params.toString()}`, {
        method: "POST",
        rawBody: pendingShot.blob,
        body: pendingShot.blob,
        headers: {
          "Content-Type": "image/png",
          "Idempotency-Key": pendingShot.idempotencyKey,
        },
      });
      setShotConfirmation(res);
      URL.revokeObjectURL(pendingShot.previewUrl);
      setPendingShot(null);
      await refreshVault();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to save screenshot to Evidence Vault.");
    } finally {
      setSavingShot(false);
    }
  }

  async function verifyVaultIntegrity(evidenceRef: string) {
    try {
      const res = await apiFetch<{ status: string }>(`/evidence/${evidenceRef}/integrity/verify`, {
        method: "POST",
      });
      setVerifyResults((prev) => ({ ...prev, [evidenceRef]: res.status }));
    } catch {
      setVerifyResults((prev) => ({ ...prev, [evidenceRef]: "ERROR" }));
    }
  }

  async function uploadChunkWithRetry(sessionId: string, seq: number, blob: Blob) {
    const maxRetries = 3;
    for (let attempt = 1; attempt <= maxRetries; attempt++) {
      try {
        await apiFetch(`/recordings/sessions/${sessionId}/chunks?sequence_no=${seq}`, {
          method: "POST",
          rawBody: blob,
          body: blob,
          headers: {
            "Content-Type": "application/octet-stream",
            "Idempotency-Key": `${sessionId}-chunk-${seq}`,
          },
        });
        setUploadedChunks((c) => c + 1);
        return;
      } catch (err) {
        if (attempt === maxRetries) {
          setErrorMsg(`Chunk ${seq} upload failed after ${maxRetries} attempts.`);
          throw err;
        }
        await new Promise((r) => setTimeout(r, attempt * 600));
      }
    }
  }

  async function uploadFrameWithRetry(
    sessionId: string,
    frameSeq: number,
    timestampMs: number,
    reason: "INTERVAL" | "SCENE_CHANGE" | "BOOKMARK",
    blob: Blob,
  ) {
    const maxRetries = 3;
    for (let attempt = 1; attempt <= maxRetries; attempt++) {
      try {
        await apiFetch(
          `/recordings/sessions/${sessionId}/frames?frame_seq=${frameSeq}&timestamp_ms=${timestampMs}&extraction_reason=${reason}`,
          {
            method: "POST",
            rawBody: blob,
            body: blob,
            headers: {
              "Content-Type": "image/png",
              "Idempotency-Key": `${sessionId}-frame-${frameSeq}`,
            },
          },
        );
        setUploadedScreenshots((c) => c + 1);
        return;
      } catch (err) {
        if (attempt === maxRetries) {
          setErrorMsg(`Screenshot #${frameSeq} upload failed after ${maxRetries} attempts.`);
          throw err;
        }
        await new Promise((r) => setTimeout(r, attempt * 600));
      }
    }
  }

  function computeLumaDiff(ctx: CanvasRenderingContext2D, width: number, height: number): number {
    const sw = 32;
    const sh = 18;
    const smallCanvas = document.createElement("canvas");
    smallCanvas.width = sw;
    smallCanvas.height = sh;
    const sctx = smallCanvas.getContext("2d");
    if (!sctx) return 1.0;
    sctx.drawImage(ctx.canvas, 0, 0, width, height, 0, 0, sw, sh);
    const imgData = sctx.getImageData(0, 0, sw, sh).data;
    const cur = new Uint8Array(sw * sh);
    for (let i = 0; i < sw * sh; i++) {
      const idx = i * 4;
      cur[i] = Math.round(0.299 * imgData[idx] + 0.587 * imgData[idx + 1] + 0.114 * imgData[idx + 2]);
    }
    const prev = prevLumaRef.current;
    prevLumaRef.current = cur;
    if (!prev) return 1.0;
    let totalDiff = 0;
    for (let i = 0; i < cur.length; i++) {
      totalDiff += Math.abs(cur[i] - prev[i]);
    }
    return totalDiff / (cur.length * 255);
  }

  function captureFrameFromVideo(
    sessionId: string,
    forceReason?: "INTERVAL" | "SCENE_CHANGE" | "BOOKMARK",
  ) {
    const video = hiddenVideoRef.current;
    if (!video || video.readyState < 2 || video.videoWidth === 0 || video.videoHeight === 0) return;

    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    const now = Date.now();
    const elapsedSinceLast = now - lastFrameTimeRef.current;
    const diff = computeLumaDiff(ctx, canvas.width, canvas.height);

    let reason: "INTERVAL" | "SCENE_CHANGE" | "BOOKMARK" | null = forceReason || null;
    if (!reason) {
      if (frameSeqRef.current === 0 || elapsedSinceLast >= 4500) {
        reason = "INTERVAL";
      } else if (diff >= 0.025) {
        reason = "SCENE_CHANGE";
      }
    }
    if (!reason) return;

    lastFrameTimeRef.current = now;
    const fSeq = ++frameSeqRef.current;
    const tsMs = Math.max(0, now - startTimeRef.current - pausedAccRef.current);

    const p = new Promise<void>((resolve, reject) => {
      canvas.toBlob(
        (blob) => {
          if (!blob) {
            resolve();
            return;
          }
          setCapturedScreenshots((c) => c + 1);
          uploadFrameWithRetry(sessionId, fSeq, tsMs, reason!, blob).then(resolve).catch(reject);
        },
        "image/png",
      );
    });
    pendingUploadsRef.current.push(p);
  }

  async function startCapture() {
    setErrorMsg(null);
    if (!authorized) {
      setErrorMsg("Please confirm you are authorized to record and submit this content.");
      return;
    }
    if (!supported) {
      setErrorMsg("Screen recording is not supported in this browser. Use Manual Upload fallback.");
      return;
    }

    setState("REQUESTING_PERMISSION");
    let createdSess: RecordingSession;
    try {
      createdSess = await apiFetch<RecordingSession>("/recordings/sessions", {
        method: "POST",
        body: JSON.stringify({
          incident_id: selectedIncidentId || null,
          authorization_confirmed: true,
          capture_source_type: "unknown",
          mime_type: "video/webm",
          mode: "REAL",
        }),
      });
      setActiveSession(createdSess);
    } catch (err) {
      setState("FAILED");
      setErrorMsg(err instanceof Error ? err.message : "Failed to initialize recording session.");
      return;
    }

    let stream = streamRef.current;
    const hasLiveTrack = stream && stream.getVideoTracks().some((t) => t.readyState === "live");
    if (!hasLiveTrack) {
      try {
        stream = await navigator.mediaDevices.getDisplayMedia({
          video: { frameRate: { ideal: 15, max: 30 } },
          audio: false,
        });
      } catch {
        setState("CANCELLED");
        setErrorMsg("Screen sharing permission was denied or cancelled.");
        await apiFetch(`/recordings/sessions/${createdSess.id}/state`, {
          method: "PATCH",
          body: JSON.stringify({ status: "CANCELLED" }),
        }).catch(() => {});
        return;
      }
    }

    streamRef.current = stream!;
    const track = stream!.getVideoTracks()[0];
    const settings = track?.getSettings?.() as MediaTrackSettings & { displaySurface?: string };
    const surface = settings?.displaySurface || "unknown";
    setSourceType(surface);

    if (hiddenVideoRef.current) {
      hiddenVideoRef.current.srcObject = stream!;
      hiddenVideoRef.current.play().catch(() => {});
    }

    const mimeType = MediaRecorder.isTypeSupported("video/webm;codecs=vp9")
      ? "video/webm;codecs=vp9"
      : "video/webm";

    const recorder = new MediaRecorder(stream!, { mimeType });
    recorderRef.current = recorder;
    seqRef.current = 0;
    frameSeqRef.current = 0;
    lastFrameTimeRef.current = 0;
    prevLumaRef.current = null;
    pendingUploadsRef.current = [];
    setUploadedChunks(0);
    setTotalChunks(0);
    setCapturedScreenshots(0);
    setUploadedScreenshots(0);
    setDurationMs(0);
    setBookmarks([]);
    pausedAccRef.current = 0;
    startTimeRef.current = Date.now();

    recorder.ondataavailable = (ev) => {
      if (ev.data && ev.data.size > 0) {
        const seq = seqRef.current++;
        setTotalChunks((c) => c + 1);
        const p = uploadChunkWithRetry(createdSess.id, seq, ev.data);
        pendingUploadsRef.current.push(p);
      }
    };

    recorder.onstop = async () => {
      if (timerRef.current) clearInterval(timerRef.current);
      if (frameSamplerRef.current) clearInterval(frameSamplerRef.current);
      stream!.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
      await finalizeCapture(createdSess.id);
    };

    if (track) {
      track.onended = () => {
        if (recorder.state === "recording" || recorder.state === "paused") {
          recorder.stop();
        }
      };
    }

    recorder.start(3000);
    setState("RECORDING");

    await apiFetch(`/recordings/sessions/${createdSess.id}/state`, {
      method: "PATCH",
      body: JSON.stringify({ status: "RECORDING", capture_source_type: surface }),
    }).catch(() => {});

    timerRef.current = setInterval(() => {
      if (recorderRef.current?.state === "recording") {
        setDurationMs(Date.now() - startTimeRef.current - pausedAccRef.current);
      }
    }, 500);

    frameSamplerRef.current = setInterval(() => {
      if (recorderRef.current?.state === "recording") {
        captureFrameFromVideo(createdSess.id);
      }
    }, 1500);
  }

  async function pauseCapture() {
    if (!recorderRef.current || !activeSession || recorderRef.current.state !== "recording") return;
    recorderRef.current.pause();
    pauseStartRef.current = Date.now();
    setState("PAUSED");
    await apiFetch(`/recordings/sessions/${activeSession.id}/state`, {
      method: "PATCH",
      body: JSON.stringify({ status: "PAUSED", duration_ms: durationMs }),
    }).catch(() => {});
  }

  async function resumeCapture() {
    if (!recorderRef.current || !activeSession || recorderRef.current.state !== "paused") return;
    pausedAccRef.current += Date.now() - pauseStartRef.current;
    recorderRef.current.resume();
    setState("RECORDING");
    await apiFetch(`/recordings/sessions/${activeSession.id}/state`, {
      method: "PATCH",
      body: JSON.stringify({ status: "RECORDING", duration_ms: durationMs }),
    }).catch(() => {});
  }

  function stopCapture() {
    if (recorderRef.current && recorderRef.current.state !== "inactive") {
      if (activeSession) {
        captureFrameFromVideo(activeSession.id, "INTERVAL");
      }
      setState("UPLOADING");
      recorderRef.current.stop();
    }
  }

  async function finalizeCapture(sessionId: string) {
    setState("UPLOADING");
    try {
      await Promise.all(pendingUploadsRef.current);
      setState("PROCESSING");
      const finalized = await apiFetch<RecordingSession>(`/recordings/sessions/${sessionId}/finalize`, {
        method: "POST",
      });
      setActiveSession(finalized);
      setState(finalized.status);
      await loadArtifacts(sessionId);
      await refreshGallery();
      await refreshVault();
    } catch (err) {
      setState("FAILED");
      setErrorMsg(err instanceof Error ? err.message : "Finalization failed.");
    }
  }

  async function addBookmark() {
    if (!activeSession) return;
    const label = bookmarkLabel.trim() || `Moment at ${(durationMs / 1000).toFixed(1)}s`;
    captureFrameFromVideo(activeSession.id, "BOOKMARK");
    await apiFetch(`/recordings/sessions/${activeSession.id}/bookmarks`, {
      method: "POST",
      body: JSON.stringify({ timestamp_ms: durationMs, label }),
    });
    setBookmarks((prev) => [...prev, { timestamp_ms: durationMs, label }]);
    setBookmarkLabel("");
  }

  async function saveCorrection(entryId: string) {
    if (!viewingSession) return;
    const text = editedTexts[entryId];
    if (text === undefined) return;
    await apiFetch(`/recordings/sessions/${viewingSession.id}/transcript/entries/${entryId}`, {
      method: "PATCH",
      body: JSON.stringify({ reviewed_text: text }),
    });
    await loadArtifacts(viewingSession.id);
  }

  async function runAiAnalysis() {
    if (!viewingSession || selectedEntryIds.length === 0) return;
    const res = await apiFetch<{ results: AiAnalysisResult[] }>(`/recordings/sessions/${viewingSession.id}/analyze`, {
      method: "POST",
      body: JSON.stringify({ entry_ids: selectedEntryIds }),
    });
    setAiResults(res.results);
  }

  function jumpToTimestamp(ms: number) {
    if (playbackVideoRef.current) {
      playbackVideoRef.current.currentTime = ms / 1000;
      playbackVideoRef.current.play().catch(() => {});
    }
  }

  const fmtDuration = (ms: number) => {
    const sec = Math.floor(ms / 1000);
    const m = Math.floor(sec / 60).toString().padStart(2, "0");
    const s = (sec % 60).toString().padStart(2, "0");
    return `${m}:${s}`;
  };

  return (
    <div className="space-y-8">
      <video ref={hiddenVideoRef} muted playsInline className="hidden" aria-hidden="true" />

      {viewingSession?.mode === "DEMO" && <DemoBanner />}

      {/* Persistent Unmistakable Recording Indicator */}
      {(state === "RECORDING" || state === "PAUSED") && (
        <div
          role="status"
          aria-live="assertive"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-[#B3261E] px-5 py-3 text-white shadow-lg"
        >
          <div className="flex items-center gap-3">
            <Radio className="h-5 w-5 animate-pulse" />
            <span className="font-bold tracking-wide">
              {state === "RECORDING" ? "RECORDING ACTIVE" : "RECORDING PAUSED"} — Auto-capturing screenshots & video
            </span>
          </div>
          <div className="font-mono text-sm font-bold">
            {fmtDuration(durationMs)} • Screenshots: {uploadedScreenshots}/{capturedScreenshots} • Source: {sourceType}
          </div>
        </div>
      )}

      {/* Primary Simple Screenshot Capture Card */}
      <div className="rounded-2xl sv-gradient-hero p-6 text-white space-y-4 shadow-md">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1.5 max-w-xl">
            <h2 className="text-2xl font-bold text-[#EEF6FF]">{t.capture.title}</h2>
            <p className="text-sm text-[#B8D4FF] leading-relaxed">
              {t.capture.subtitle}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={handleTakeScreenshot}
              disabled={!supported}
              className="inline-flex items-center gap-2 rounded-xl bg-[#6A93F8] px-6 py-3 text-sm font-bold text-[#090E21] sv-glow hover:bg-[#84A6FF] disabled:opacity-50 transition"
            >
              <Camera className="h-4 w-4" /> {t.capture.takeScreenshot}
            </button>
            <a
              href="#evidence-vault"
              onClick={() => refreshVault()}
              className="inline-flex items-center gap-2 rounded-xl border border-[#6A93F8]/35 bg-[#090E21]/55 px-4 py-2.5 text-sm font-semibold text-[#B8D4FF] hover:border-[#6A93F8] hover:text-[#EEF6FF] transition"
            >
              <Archive className="h-4 w-4" /> {t.capture.vaultTitle} ({vaultItems.length})
            </a>
          </div>
        </div>
        <p className="text-[11px] text-[#B8D4FF]/80">{t.capture.quickExitNote}</p>

        {/* Optional Case Association */}
        {incidents.length > 0 && (
          <div className="pt-2 border-t border-[#6A93F8]/25 flex flex-wrap items-center gap-3">
            <label htmlFor="case-select" className="text-xs font-semibold text-[#B8D4FF]">
              Link to case (optional):
            </label>
            <select
              id="case-select"
              value={selectedIncidentId}
              onChange={(e) => setSelectedIncidentId(e.target.value)}
              disabled={state === "RECORDING" || state === "PAUSED"}
              className="rounded-lg border border-[#6A93F8]/40 bg-[#090E21]/80 px-3 py-1.5 text-xs text-[#EEF6FF]"
            >
              <option value="">Standalone Evidence</option>
              {incidents.map((inc) => (
                <option key={inc.id} value={inc.id}>
                  {inc.public_ref} — {inc.incident_type}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {/* Instant Screenshot Confirmation Preview */}
      {pendingShot && (
        <div className="rounded-2xl border-2 border-[var(--sv-primary)] bg-[var(--sv-surface)] p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-base font-bold">Instant Screenshot Preview (Original PNG)</h3>
              <p className="text-xs text-[var(--sv-ink-muted)]">
                Captured at {new Date(pendingShot.capturedAt).toLocaleString()} • Source: {pendingShot.sourceType}
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={saveScreenshotToVault}
                disabled={savingShot}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--sv-primary)] px-4 py-2 text-xs font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] disabled:opacity-50"
              >
                <ShieldCheck className="h-4 w-4" /> {savingShot ? "Saving..." : "Save to Evidence Vault"}
              </button>
              <button
                type="button"
                onClick={() => {
                  URL.revokeObjectURL(pendingShot.previewUrl);
                  setPendingShot(null);
                }}
                className="rounded-xl border border-[var(--sv-border)] px-3 py-2 text-xs font-semibold"
              >
                Discard
              </button>
            </div>
          </div>
          <img
            src={pendingShot.previewUrl}
            alt="Captured screenshot preview"
            className="max-h-72 rounded-xl border border-[var(--sv-border)] object-contain bg-black"
          />
          <p className="text-[11px] text-[var(--sv-ink-muted)]">
            Original PNGs are preserved immutably with server-computed SHA-256 hashes and cannot be overwritten.
          </p>
        </div>
      )}

      {shotConfirmation && (
        <div className="rounded-xl border border-[#86EFAC] bg-[#E2F3E8] p-4 text-xs text-[#1B6B3A] space-y-1">
          <div className="font-bold flex items-center gap-1.5">
            <CheckCircle2 className="h-4 w-4" />
            <span>
              Screenshot securely preserved in Evidence Vault as{" "}
              <span className="font-mono">{shotConfirmation.evidence_ref}</span>
              {shotConfirmation.duplicate ? " (duplicate prevented)" : ""}
            </span>
          </div>
          <div className="font-mono break-all">SHA-256: {shotConfirmation.sha256}</div>
        </div>
      )}

      {!supported && (
        <div className="rounded-xl border border-[#FDE68A] bg-[#FFF4D6] p-4 text-sm text-[#6B4E00] flex items-start gap-3">
          <AlertTriangle className="h-5 w-5 shrink-0" />
          <div>
            <strong>Screen Capture Unsupported:</strong> Your browser does not support{" "}
            <code>getDisplayMedia()</code> / <code>MediaRecorder</code>. Please use a desktop browser or submit
            screenshots via the Manual Upload fallback.
          </div>
        </div>
      )}

      {/* Continuous Recording Control Panel */}
      <div id="continuous-recording" className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-bold">Continuous Screen Recording</h2>
            <p className="text-xs text-[var(--sv-ink-muted)]">
              Continuously records video and automatically extracts periodic + scene-change PNG screenshots.
            </p>
          </div>
          <StatusBadge status={state} />
        </div>

        <label className="flex items-start gap-2.5 rounded-xl bg-[var(--sv-surface-alt)] p-3.5 text-xs">
          <input
            type="checkbox"
            checked={authorized}
            onChange={(e) => setAuthorized(e.target.checked)}
            disabled={state === "RECORDING" || state === "PAUSED"}
            className="mt-0.5"
          />
          <span>
            I confirm that I am authorized to access, record, and submit the displayed conversation or content, and I
            understand that browser permission alone does not establish legal consent.
          </span>
        </label>

        <div className="flex flex-wrap items-center gap-3">
          {(state === "READY" || state === "COMPLETED" || state === "CANCELLED" || state === "FAILED") && (
            <button
              type="button"
              onClick={startCapture}
              disabled={!supported || !authorized}
              className="inline-flex items-center gap-2 rounded-xl bg-[var(--sv-primary)] px-5 py-2.5 text-sm font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] disabled:opacity-50"
            >
              <Play className="h-4 w-4" /> Start Live Capture
            </button>
          )}
          {state === "RECORDING" && (
            <button
              type="button"
              onClick={pauseCapture}
              className="inline-flex items-center gap-2 rounded-xl border border-[var(--sv-border)] px-4 py-2.5 text-sm font-semibold"
            >
              <Pause className="h-4 w-4" /> Pause
            </button>
          )}
          {state === "PAUSED" && (
            <button
              type="button"
              onClick={resumeCapture}
              className="inline-flex items-center gap-2 rounded-xl bg-[var(--sv-primary)] px-4 py-2.5 text-sm font-semibold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)]"
            >
              <Play className="h-4 w-4" /> Resume
            </button>
          )}
          {(state === "RECORDING" || state === "PAUSED") && (
            <button
              type="button"
              onClick={stopCapture}
              className="inline-flex items-center gap-2 rounded-xl bg-[#B3261E] px-4 py-2.5 text-sm font-bold text-white"
            >
              <Square className="h-4 w-4" /> Stop & Preserve
            </button>
          )}
        </div>

        {(state === "RECORDING" || state === "PAUSED") && (
          <div className="flex flex-wrap gap-2 pt-2 border-t border-[var(--sv-border)]">
            <input
              type="text"
              value={bookmarkLabel}
              onChange={(e) => setBookmarkLabel(e.target.value)}
              placeholder="Bookmark note (e.g. Threat message)"
              className="flex-1 rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] px-3 py-1.5 text-xs"
            />
            <button
              type="button"
              onClick={addBookmark}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--sv-primary)] px-3 py-1.5 text-xs font-semibold text-[var(--sv-primary)]"
            >
              <Bookmark className="h-3.5 w-3.5" /> Bookmark Moment ({fmtDuration(durationMs)})
            </button>
          </div>
        )}

        <div className="grid gap-3 sm:grid-cols-5 text-xs pt-2 border-t border-[var(--sv-border)]">
          <div>
            <span className="text-[var(--sv-ink-muted)]">Duration:</span>{" "}
            <strong className="font-mono">{fmtDuration(durationMs)}</strong>
          </div>
          <div>
            <span className="text-[var(--sv-ink-muted)]">Video Chunks:</span>{" "}
            <strong className="font-mono">{uploadedChunks}/{totalChunks}</strong>
          </div>
          <div>
            <span className="text-[var(--sv-ink-muted)]">Auto Screenshots:</span>{" "}
            <strong className="font-mono">{uploadedScreenshots}/{capturedScreenshots}</strong>
          </div>
          <div>
            <span className="text-[var(--sv-ink-muted)]">Source:</span>{" "}
            <strong>{sourceType}</strong>
          </div>
          <div className="flex items-center gap-1">
            <UploadCloud className="h-3.5 w-3.5 text-[var(--sv-primary)]" />
            <span>{activeSession?.upload_status || "PENDING"}</span>
          </div>
        </div>

        {errorMsg && (
          <div className="rounded-lg bg-[#F8E1E1] px-4 py-2.5 text-xs font-semibold text-[#7A1F1F]">
            {errorMsg}
          </div>
        )}
      </div>

      {/* Evidence Vault */}
      <section id="evidence-vault" className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-bold flex items-center gap-2">
              <Archive className="h-5 w-5 text-[var(--sv-primary)]" /> Evidence Vault ({vaultItems.length})
            </h2>
            <p className="text-xs text-[var(--sv-ink-muted)]">
              Immutable original screenshots and screen recordings. SHA-256 verifies stored file integrity against
              recorded hashes; it does not independently prove source authenticity.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="h-3.5 w-3.5 absolute left-2.5 top-2.5 text-[var(--sv-ink-muted)]" />
              <input
                type="text"
                value={vaultQuery}
                onChange={(e) => {
                  setVaultQuery(e.target.value);
                  refreshVault(e.target.value, vaultKind);
                }}
                placeholder="Search EV-..., TFG-..., REC-..."
                className="rounded-lg border border-[var(--sv-border)] bg-[var(--sv-bg)] pl-8 pr-3 py-1.5 text-xs"
              />
            </div>
            {(["ALL", "SCREENSHOT", "RECORDING"] as const).map((k) => (
              <button
                key={k}
                type="button"
                onClick={() => {
                  setVaultKind(k);
                  refreshVault(vaultQuery, k);
                }}
                className={`rounded-full px-3 py-1 text-xs font-bold border ${
                  vaultKind === k
                    ? "bg-[var(--sv-primary)] text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] border-[var(--sv-primary)]"
                    : "bg-[var(--sv-surface)] border-[var(--sv-border)]"
                }`}
              >
                {k}
              </button>
            ))}
          </div>
        </div>

        {vaultItems.length === 0 ? (
          <p className="text-xs text-[var(--sv-ink-muted)]">
            No preserved evidence items match this filter yet.
          </p>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {vaultItems.map((item) => {
              const primaryImage = item.files.find((f) => f.media_type.startsWith("image/"));
              const verifyStatus = verifyResults[item.evidence_ref];
              return (
                <div
                  key={item.id}
                  className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] p-4 flex flex-col justify-between gap-3"
                >
                  <div className="space-y-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-xs font-bold text-[var(--sv-primary)]">
                        {item.evidence_ref}
                      </span>
                      <StatusBadge status={item.status} />
                    </div>
                    <div className="text-[11px] text-[var(--sv-ink-muted)]">
                      {item.kind} {item.incident_public_ref ? `• Case ${item.incident_public_ref}` : "• Standalone"}
                    </div>
                    {primaryImage && (
                      <button
                        type="button"
                        onClick={() =>
                          setVaultLightbox({
                            evidence_ref: item.evidence_ref,
                            file: primaryImage,
                            created_at: item.created_at,
                            incident_public_ref: item.incident_public_ref,
                          })
                        }
                        className="w-full"
                      >
                        <img
                          src={`/api/v1/evidence/${item.evidence_ref}/files/${primaryImage.id}`}
                          alt={`Preserved screenshot ${item.evidence_ref}`}
                          className="w-full h-36 object-cover rounded-lg border border-[var(--sv-border)]"
                        />
                      </button>
                    )}
                    <div className="text-[11px] text-[var(--sv-ink-muted)]">
                      Captured: {new Date(item.created_at).toLocaleString()}
                    </div>
                    {(primaryImage?.sha256 || item.manifest_sha256) && (
                      <details className="text-[10px] text-[var(--sv-ink-muted)]">
                        <summary className="cursor-pointer font-semibold text-[#B8D4FF]">
                          {t.capture.technicalDetails}
                        </summary>
                        <div className="mt-1 font-mono break-all">
                          SHA-256: {primaryImage?.sha256 || item.manifest_sha256}
                        </div>
                      </details>
                    )}
                    {item.extraction_summary && (
                      <div className="rounded-lg bg-[var(--sv-surface)] border border-[var(--sv-border)] p-2 space-y-1 text-[11px]">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold text-[var(--sv-primary)]">
                            Extraction: {item.extraction_summary.status}
                          </span>
                          {item.extraction_summary.platform_name && (
                            <span className="rounded bg-[var(--sv-surface-alt)] px-1.5 py-0.5 text-[10px] font-medium">
                              {item.extraction_summary.platform_name}
                            </span>
                          )}
                        </div>
                        <div className="text-[var(--sv-ink-muted)]">
                          {item.extraction_summary.account_count} account(s) • {item.extraction_summary.message_count} message(s)
                        </div>
                        {item.extraction_summary.accounts_preview.length > 0 && (
                          <div className="flex flex-wrap gap-1 pt-0.5">
                            {item.extraction_summary.accounts_preview.map((acc, idx) => (
                              <span
                                key={idx}
                                className="rounded bg-[var(--sv-surface-alt)] border border-[var(--sv-border)] px-1.5 py-0.5 text-[10px] font-mono"
                              >
                                {acc.username_or_handle || acc.display_name || "Unknown"}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    )}
                  </div>

                  <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-[var(--sv-border)] text-xs">
                    <button
                      type="button"
                      onClick={() => verifyVaultIntegrity(item.evidence_ref)}
                      className="inline-flex items-center gap-1 rounded-lg border border-[var(--sv-primary)] px-2.5 py-1 font-semibold text-[var(--sv-primary)]"
                    >
                      <ShieldCheck className="h-3.5 w-3.5" />
                      {verifyStatus ? `Integrity: ${verifyStatus}` : "Verify Integrity"}
                    </button>
                    {primaryImage && (
                      <a
                        href={`/api/v1/evidence/${item.evidence_ref}/files/${primaryImage.id}`}
                        download={`${item.evidence_ref}.png`}
                        className="inline-flex items-center gap-1 rounded-lg border border-[var(--sv-border)] px-2.5 py-1 font-semibold"
                      >
                        <Download className="h-3.5 w-3.5" /> Original
                      </a>
                    )}
                    <Link
                      href={`/app/evidence/${item.evidence_ref}`}
                      className="text-xs font-bold text-[var(--sv-primary)] underline ml-auto"
                    >
                      Details →
                    </Link>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* Recording Sessions & Extracted Frames / OCR Transcript */}
      <div className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-bold flex items-center gap-2">
            <Film className="h-5 w-5 text-[var(--sv-primary)]" /> Recording Sessions ({savedSessions.length})
          </h2>
          <button
            type="button"
            onClick={() => refreshGallery()}
            className="rounded-lg border border-[var(--sv-border)] px-3 py-1.5 text-xs font-semibold hover:border-[var(--sv-primary)]"
          >
            Refresh Sessions
          </button>
        </div>

        {savedSessions.length > 0 && (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {savedSessions.map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => loadArtifacts(s.id)}
                className={`rounded-xl border p-3.5 text-left transition space-y-1.5 ${
                  viewingSession?.id === s.id
                    ? "border-[var(--sv-primary)] bg-[var(--sv-surface-alt)]"
                    : "border-[var(--sv-border)] hover:border-[var(--sv-primary)]"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs font-bold">{s.session_ref}</span>
                  <StatusBadge status={s.status} />
                </div>
                <div className="text-[11px] text-[var(--sv-ink-muted)]">
                  Duration: {fmtDuration(s.duration_ms)} • OCR: {s.processing_status}
                </div>
              </button>
            ))}
          </div>
        )}
      </div>

      {viewingSession && (
        <div className="space-y-6">
          <div className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6 space-y-4">
            <h3 className="text-lg font-bold">Preserved Original Recording ({viewingSession.session_ref})</h3>
            {viewingSession.original_sha256 && (
              <>
                <div className="font-mono text-xs text-[var(--sv-ink-muted)] break-all">
                  Original Recording SHA-256: {viewingSession.original_sha256}
                </div>
                <video
                  ref={playbackVideoRef}
                  controls
                  src={`/api/v1/recordings/sessions/${viewingSession.id}/media`}
                  className="w-full max-h-96 rounded-xl bg-black"
                />
              </>
            )}
            {bookmarks.length > 0 && (
              <div className="flex flex-wrap gap-2">
                {bookmarks.map((b, i) => (
                  <button
                    key={i}
                    type="button"
                    onClick={() => jumpToTimestamp(b.timestamp_ms)}
                    className="rounded-full bg-[var(--sv-surface-alt)] border border-[var(--sv-border)] px-3 py-1 text-xs font-medium"
                  >
                    {fmtDuration(b.timestamp_ms)} — {b.label}
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6 space-y-3">
            <h3 className="text-base font-bold">Extracted Recording Frames ({frames.length})</h3>
            <div className="grid gap-3 sm:grid-cols-3 md:grid-cols-4">
              {frames.map((f) => (
                <div key={f.id} className="rounded-xl border border-[var(--sv-border)] p-2 space-y-2">
                  <button type="button" onClick={() => setLightboxFrame(f)} className="w-full text-left">
                    <img
                      src={`/api/v1/recordings/sessions/${viewingSession.id}/frames/${f.id}/image`}
                      alt={`Screenshot ${f.frame_seq}`}
                      className="w-full h-28 object-cover rounded-lg"
                    />
                  </button>
                  <div className="text-[11px] font-mono">
                    #{f.frame_seq} • {fmtDuration(f.timestamp_ms)} ({f.extraction_reason})
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-base font-bold">OCR-Extracted Transcript ({transcriptStatus})</h3>
              <button
                type="button"
                onClick={runAiAnalysis}
                disabled={selectedEntryIds.length === 0}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--sv-primary)] px-4 py-2 text-xs font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] disabled:opacity-50"
              >
                <Sparkles className="h-3.5 w-3.5" /> Analyze Selected ({selectedEntryIds.length})
              </button>
            </div>
            {transcript.map((e) => (
              <div key={e.id} className="rounded-xl border border-[var(--sv-border)] p-3 space-y-2 text-xs">
                <label className="flex items-center gap-2 font-semibold">
                  <input
                    type="checkbox"
                    checked={selectedEntryIds.includes(e.id)}
                    onChange={(ev) =>
                      setSelectedEntryIds((prev) =>
                        ev.target.checked ? [...prev, e.id] : prev.filter((id) => id !== e.id),
                      )
                    }
                  />
                  <span>{e.sender_name || "Unknown sender"}</span>
                </label>
                <p>Raw OCR: {e.raw_ocr_text}</p>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={editedTexts[e.id] ?? e.reviewed_text ?? ""}
                    onChange={(ev) => setEditedTexts((p) => ({ ...p, [e.id]: ev.target.value }))}
                    placeholder="Optional human-reviewed correction..."
                    className="flex-1 rounded border border-[var(--sv-border)] bg-[var(--sv-bg)] px-2.5 py-1"
                  />
                  <button
                    type="button"
                    onClick={() => saveCorrection(e.id)}
                    className="rounded border border-[var(--sv-primary)] px-2.5 py-1 font-semibold text-[var(--sv-primary)]"
                  >
                    Save Review
                  </button>
                </div>
              </div>
            ))}
            {aiResults.length > 0 && (
              <div className="pt-4 border-t border-[var(--sv-border)] space-y-3">
                <AiDisclaimerLabel />
                {aiResults.map((r) => (
                  <div key={r.entry_id} className="rounded-xl bg-[var(--sv-surface-alt)] p-3 text-xs">
                    <strong>{r.predicted_category}</strong> (score: {r.confidence}) — {r.explanation}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Immutable Vault Screenshot Lightbox (no editing controls) */}
      {vaultLightbox && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4">
          <div className="max-w-4xl w-full rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-4">
            <div className="flex items-center justify-between">
              <div className="font-mono text-sm font-bold">
                Original Evidence {vaultLightbox.evidence_ref}{" "}
                {vaultLightbox.incident_public_ref ? `• Case ${vaultLightbox.incident_public_ref}` : ""}
              </div>
              <button
                type="button"
                onClick={() => setVaultLightbox(null)}
                aria-label="Close original screenshot viewer"
                className="rounded-lg border border-[var(--sv-border)] p-1.5"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <img
              src={`/api/v1/evidence/${vaultLightbox.evidence_ref}/files/${vaultLightbox.file.id}`}
              alt={`Original evidence ${vaultLightbox.evidence_ref}`}
              className="max-h-[70vh] w-full object-contain rounded-xl bg-black"
            />
            <div className="text-xs font-mono text-[var(--sv-ink-muted)] break-all space-y-1">
              <div>SHA-256: {vaultLightbox.file.sha256}</div>
              <div>Captured: {vaultLightbox.created_at} • Role: {vaultLightbox.file.file_role} (Immutable)</div>
            </div>
          </div>
        </div>
      )}

      {/* Recording Frame Lightbox */}
      {lightboxFrame && viewingSession && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4">
          <div className="max-w-4xl w-full rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5 space-y-4">
            <div className="flex items-center justify-between">
              <div className="font-mono text-sm font-bold">
                Frame #{lightboxFrame.frame_seq} • {fmtDuration(lightboxFrame.timestamp_ms)} ({lightboxFrame.extraction_reason})
              </div>
              <button
                type="button"
                onClick={() => setLightboxFrame(null)}
                aria-label="Close screenshot viewer"
                className="rounded-lg border border-[var(--sv-border)] p-1.5"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <img
              src={`/api/v1/recordings/sessions/${viewingSession.id}/frames/${lightboxFrame.id}/image`}
              alt={`Screenshot ${lightboxFrame.frame_seq}`}
              className="max-h-[70vh] w-full object-contain rounded-xl bg-black"
            />
            <div className="text-xs font-mono text-[var(--sv-ink-muted)] break-all">
              SHA-256: {lightboxFrame.sha256}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
