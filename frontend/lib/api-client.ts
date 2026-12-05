export const AI_DISCLAIMER = "AI detection — requires human review. Not a finding of wrongdoing.";

function getCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(new RegExp(`(^| )${name}=([^;]+)`));
  return match ? decodeURIComponent(match[2]) : null;
}

export async function apiFetch<T = unknown>(
  path: string,
  options: RequestInit & { rawBody?: BodyInit } = {},
): Promise<T> {
  const headers = new Headers(options.headers);
  const method = (options.method || "GET").toUpperCase();
  if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
    const csrf = getCookie("sv_csrf");
    if (csrf && !headers.has("X-CSRF-Token")) {
      headers.set("X-CSRF-Token", csrf);
    }
  }
  if (!options.rawBody && options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`/api/v1${path}`, {
    ...options,
    headers,
    credentials: "include",
  });

  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      msg = err?.error?.message || err?.detail || msg;
    } catch {
      // ignore non-json
    }
    throw new Error(msg);
  }
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) {
    return (await res.json()) as T;
  }
  return (await res.blob()) as unknown as T;
}

export type RecordingState =
  | "READY"
  | "REQUESTING_PERMISSION"
  | "RECORDING"
  | "PAUSED"
  | "UPLOADING"
  | "PROCESSING"
  | "COMPLETED"
  | "FAILED"
  | "CANCELLED";

export interface RecordingSession {
  id: string;
  session_ref: string;
  incident_id: string | null;
  evidence_record_id: string | null;
  mode: "DEMO" | "REAL";
  capture_source_type: string | null;
  status: RecordingState;
  upload_status: string;
  processing_status: string;
  authorization_confirmed: boolean;
  duration_ms: number;
  mime_type: string | null;
  original_sha256: string | null;
  total_bytes: number;
  started_at: string | null;
  ended_at: string | null;
  created_at: string;
  bookmarks?: { id: string; timestamp_ms: number; label: string; created_at: string }[];
}

export interface ExtractedFrame {
  id: string;
  frame_seq: number;
  timestamp_ms: number;
  sha256: string;
  extraction_reason: string;
  processing_status: string;
  extracted_at: string;
}

export interface TranscriptEntry {
  id: string;
  frame_id: string | null;
  sequence_no: number;
  timestamp_ms: number;
  sender_name: string | null;
  visible_timestamp: string | null;
  platform_indicator: string | null;
  raw_ocr_text: string;
  reviewed_text: string | null;
  confidence: number | null;
  is_uncertain: boolean;
}
