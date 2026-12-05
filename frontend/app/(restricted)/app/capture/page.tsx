"use client";

import React from "react";
import { LiveCaptureStudio } from "@/components/restricted/LiveCaptureStudio";

export default function LiveCapturePage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Live Screen Recording & Evidence Capture</h1>
        <p className="text-xs text-[var(--sv-ink-muted)]">
          Capture authorized conversations continuously, preserve the original recording with SHA-256, and extract
          timestamped frames and OCR transcripts for human review.
        </p>
      </div>
      <LiveCaptureStudio />
    </div>
  );
}
