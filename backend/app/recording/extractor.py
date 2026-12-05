from __future__ import annotations

import hashlib
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ExtractedFrameData:
    frame_seq: int
    timestamp_ms: int
    image_bytes: bytes
    sha256: str
    extraction_reason: str  # INTERVAL | SCENE_CHANGE | BOOKMARK


def extract_frames_from_video(
    video_bytes: bytes,
    *,
    interval_seconds: int = 3,
    bookmark_timestamps_ms: list[int] | None = None,
) -> tuple[list[ExtractedFrameData], list[str]]:
    """
    Extract representative frames from recorded video bytes using ffmpeg.
    Deduplicates identical frames by SHA-256 while preserving timestamps.
    """
    notes: list[str] = []
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        notes.append("FFMPEG_UNAVAILABLE: ffmpeg binary not found on PATH; no video frames extracted.")
        return [], notes

    frames: list[ExtractedFrameData] = []
    seen_hashes: set[str] = set()
    seq = 1

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        in_path = tmp / "recording.webm"
        in_path.write_bytes(video_bytes)
        out_pattern = str(tmp / "frame_%05d.png")

        cmd = [
            ffmpeg_bin,
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(in_path),
            "-vf",
            f"fps=1/{max(1, interval_seconds)}",
            out_pattern,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if proc.returncode != 0:
            notes.append(f"FFMPEG_ERROR: {proc.stderr.strip()[:200]}")
            return [], notes

        for idx, img_file in enumerate(sorted(tmp.glob("frame_*.png"))):
            data = img_file.read_bytes()
            h = hashlib.sha256(data).hexdigest()
            if h in seen_hashes:
                continue
            seen_hashes.add(h)
            frames.append(
                ExtractedFrameData(
                    frame_seq=seq,
                    timestamp_ms=idx * interval_seconds * 1000,
                    image_bytes=data,
                    sha256=h,
                    extraction_reason="INTERVAL",
                )
            )
            seq += 1

        for bm_ms in bookmark_timestamps_ms or []:
            bm_sec = bm_ms / 1000.0
            bm_out = tmp / f"bm_{bm_ms}.png"
            bm_cmd = [
                ffmpeg_bin,
                "-hide_banner",
                "-loglevel",
                "error",
                "-ss",
                f"{bm_sec:.3f}",
                "-i",
                str(in_path),
                "-frames:v",
                "1",
                str(bm_out),
            ]
            bm_proc = subprocess.run(bm_cmd, capture_output=True, text=True, timeout=30)
            if bm_proc.returncode == 0 and bm_out.exists():
                data = bm_out.read_bytes()
                h = hashlib.sha256(data).hexdigest()
                if h not in seen_hashes:
                    seen_hashes.add(h)
                    frames.append(
                        ExtractedFrameData(
                            frame_seq=seq,
                            timestamp_ms=bm_ms,
                            image_bytes=data,
                            sha256=h,
                            extraction_reason="BOOKMARK",
                        )
                    )
                    seq += 1

    frames.sort(key=lambda f: f.timestamp_ms)
    for i, f in enumerate(frames, start=1):
        f.frame_seq = i
    return frames, notes
