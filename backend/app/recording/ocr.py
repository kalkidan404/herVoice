from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Protocol


@dataclass
class OcrBlock:
    text: str
    confidence: Optional[float]
    bbox: Optional[dict[str, int]]
    line_index: int


@dataclass
class OcrLineResult:
    raw_text: str
    confidence: Optional[float]
    is_uncertain: bool
    sender_name: Optional[str] = None
    visible_timestamp: Optional[str] = None
    platform_indicator: Optional[str] = None


class OcrEngine(Protocol):
    name: str

    def extract_text(self, image_bytes: bytes, language_hint: Optional[str] = None) -> tuple[str, Optional[float]]: ...


class TesseractOcrEngine:
    name = "tesseract"

    def __init__(self) -> None:
        self.bin = shutil.which("tesseract")

    def is_available(self) -> bool:
        return self.bin is not None

    def extract_text(self, image_bytes: bytes, language_hint: Optional[str] = None) -> tuple[str, Optional[float]]:
        text, _blocks, conf = self.extract_blocks(image_bytes, language_hint=language_hint)
        return text, conf

    def extract_blocks(
        self, image_bytes: bytes, language_hint: Optional[str] = None
    ) -> tuple[str, list[OcrBlock], Optional[float]]:
        if not self.bin:
            raise RuntimeError("Tesseract binary not available")
        lang = "eng+amh" if language_hint == "am" else "eng"
        with tempfile.TemporaryDirectory() as tmpdir:
            img_path = Path(tmpdir) / "frame.png"
            img_path.write_bytes(image_bytes)
            proc = subprocess.run(
                [self.bin, str(img_path), "stdout", "-l", lang, "tsv"],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if proc.returncode != 0 and lang != "eng":
                proc = subprocess.run(
                    [self.bin, str(img_path), "stdout", "-l", "eng", "tsv"],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
            if proc.returncode != 0:
                raise RuntimeError(f"Tesseract failed: {proc.stderr.strip()}")
            return _parse_tesseract_tsv(proc.stdout)


def _parse_tesseract_tsv(tsv_text: str) -> tuple[str, list[OcrBlock], Optional[float]]:
    lines_map: dict[tuple[str, str, str, str], list[dict[str, str]]] = {}
    reader = csv.DictReader(io.StringIO(tsv_text), delimiter="\t")
    for row in reader:
        txt = (row.get("text") or "").strip()
        if not txt:
            continue
        key = (
            row.get("page_num", "1"),
            row.get("block_num", "0"),
            row.get("par_num", "0"),
            row.get("line_num", "0"),
        )
        lines_map.setdefault(key, []).append(row)

    blocks: list[OcrBlock] = []
    raw_lines: list[str] = []
    confs: list[float] = []
    for idx, words in enumerate(lines_map.values()):
        line_text = " ".join((w.get("text") or "").strip() for w in words if (w.get("text") or "").strip())
        if not line_text:
            continue
        raw_lines.append(line_text)
        w_confs: list[float] = []
        xs, ys, x2s, y2s = [], [], [], []
        for w in words:
            try:
                c = float(w.get("conf", "-1"))
                if c >= 0:
                    w_confs.append(c / 100.0)
            except ValueError:
                pass
            try:
                left = int(float(w.get("left", "0")))
                top = int(float(w.get("top", "0")))
                width = int(float(w.get("width", "0")))
                height = int(float(w.get("height", "0")))
                xs.append(left)
                ys.append(top)
                x2s.append(left + width)
                y2s.append(top + height)
            except ValueError:
                pass
        line_conf = round(sum(w_confs) / len(w_confs), 3) if w_confs else 0.75
        confs.append(line_conf)
        bbox = (
            {
                "x": min(xs),
                "y": min(ys),
                "width": max(0, max(x2s) - min(xs)),
                "height": max(0, max(y2s) - min(ys)),
            }
            if xs
            else None
        )
        blocks.append(OcrBlock(text=line_text, confidence=line_conf, bbox=bbox, line_index=idx))

    overall = round(sum(confs) / len(confs), 3) if confs else (0.0 if not raw_lines else 0.75)
    return "\n".join(raw_lines), blocks, overall


class WindowsOcrEngine:
    name = "windows_ocr"

    def is_available(self) -> bool:
        return os.name == "nt" and shutil.which("powershell") is not None

    def extract_text(self, image_bytes: bytes, language_hint: Optional[str] = None) -> tuple[str, Optional[float]]:
        text, _blocks, conf = self.extract_blocks(image_bytes, language_hint=language_hint)
        return text, conf

    def extract_blocks(
        self, image_bytes: bytes, language_hint: Optional[str] = None
    ) -> tuple[str, list[OcrBlock], Optional[float]]:
        if not self.is_available():
            raise RuntimeError("Windows OCR is not available on this host")
        with tempfile.TemporaryDirectory() as tmpdir:
            img_path = Path(tmpdir) / "frame.png"
            img_path.write_bytes(image_bytes)
            ps_script = Path(tmpdir) / "ocr.ps1"
            ps_script.write_text(
                "\n".join(
                    [
                        "$ErrorActionPreference = 'Stop'",
                        "Add-Type -AssemblyName System.Runtime.WindowsRuntime",
                        "[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime] | Out-Null",
                        "[Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType=WindowsRuntime] | Out-Null",
                        "function Await($WinRtTask, $ResultType) {",
                        "  $asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.IsGenericMethod } | Select-Object -First 1).MakeGenericMethod($ResultType)",
                        "  $netTask = $asTask.Invoke($null, @($WinRtTask))",
                        "  return $netTask.GetAwaiter().GetResult()",
                        "}",
                        f"$bytes = [System.IO.File]::ReadAllBytes('{str(img_path)}')",
                        "$mem = New-Object System.IO.MemoryStream(,$bytes)",
                        "$stream = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($mem)",
                        "$decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])",
                        "$bitmap = Await ($decoder.GetSoftwareBitmapAsync([Windows.Graphics.Imaging.BitmapPixelFormat]::Bgra8, [Windows.Graphics.Imaging.BitmapAlphaMode]::Premultiplied)) ([Windows.Graphics.Imaging.SoftwareBitmap])",
                        "$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()",
                        "if ($null -eq $engine) { throw 'Windows OCR engine could not be initialized' }",
                        "$result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])",
                        "$lines = @()",
                        "foreach ($line in $result.Lines) {",
                        "  $xs = @(); $ys = @(); $x2s = @(); $y2s = @()",
                        "  foreach ($w in $line.Words) {",
                        "    $r = $w.BoundingRect",
                        "    $xs += [int]$r.X; $ys += [int]$r.Y",
                        "    $x2s += [int]($r.X + $r.Width); $y2s += [int]($r.Y + $r.Height)",
                        "  }",
                        "  $bbox = $null",
                        "  if ($xs.Count -gt 0) {",
                        "    $minX = ($xs | Measure-Object -Minimum).Minimum",
                        "    $minY = ($ys | Measure-Object -Minimum).Minimum",
                        "    $maxX = ($x2s | Measure-Object -Maximum).Maximum",
                        "    $maxY = ($y2s | Measure-Object -Maximum).Maximum",
                        "    $bbox = @{ x = $minX; y = $minY; width = [Math]::Max(0, $maxX - $minX); height = [Math]::Max(0, $maxY - $minY) }",
                        "  }",
                        "  $lines += @{ text = $line.Text; bbox = $bbox }",
                        "}",
                        "$lines | ConvertTo-Json -Depth 4 -Compress",
                    ]
                ),
                encoding="utf-8",
            )
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps_script)],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if proc.returncode != 0:
                raise RuntimeError(proc.stderr.strip() or "Windows OCR execution failed")
            stdout = proc.stdout.strip()
            if not stdout:
                return "", [], 0.0
            parsed = json.loads(stdout)
            if isinstance(parsed, dict):
                parsed = [parsed]
            blocks: list[OcrBlock] = []
            raw_lines: list[str] = []
            for idx, item in enumerate(parsed):
                txt = (item.get("text") or "").strip()
                if not txt:
                    continue
                raw_lines.append(txt)
                blocks.append(OcrBlock(text=txt, confidence=0.82, bbox=item.get("bbox"), line_index=idx))
            return "\n".join(raw_lines), blocks, (0.82 if raw_lines else 0.0)


def get_default_ocr_engine() -> OcrEngine:
    tess = TesseractOcrEngine()
    if tess.is_available():
        return tess
    win = WindowsOcrEngine()
    if win.is_available():
        return win
    return tess


def extract_ocr_blocks(
    engine: OcrEngine,
    image_bytes: bytes,
    language_hint: Optional[str] = None,
) -> tuple[str, list[OcrBlock], Optional[float]]:
    if hasattr(engine, "extract_blocks"):
        return engine.extract_blocks(image_bytes, language_hint=language_hint)  # type: ignore[attr-defined]
    raw_text, conf = engine.extract_text(image_bytes, language_hint=language_hint)
    blocks = [
        OcrBlock(text=line.strip(), confidence=conf, bbox=None, line_index=idx)
        for idx, line in enumerate((raw_text or "").splitlines())
        if line.strip()
    ]
    return raw_text, blocks, conf


_SENDER_LINE_RE = re.compile(r"^(@?[A-Za-z0-9_.\- ]{2,40}):\s+(.+)$")
_TIME_RE = re.compile(r"\b(\d{1,2}:\d{2}(?:\s?[APap][Mm])?|\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})\b")


def parse_ocr_lines(raw_block: str, confidence: Optional[float]) -> list[OcrLineResult]:
    results: list[OcrLineResult] = []
    if not raw_block or not raw_block.strip():
        return results

    lower_block = raw_block.lower()
    platform_ind: Optional[str] = None
    for p in ("telegram", "whatsapp", "instagram", "facebook", "youtube", "tiktok", "x.com"):
        if p in lower_block:
            platform_ind = p.replace(".com", "")
            break

    for line in raw_block.splitlines():
        cleaned = line.strip()
        if not cleaned:
            continue
        sender: Optional[str] = None
        msg_text = cleaned
        m_sender = _SENDER_LINE_RE.match(cleaned)
        if m_sender:
            sender = m_sender.group(1).strip()
            msg_text = m_sender.group(2).strip()

        m_time = _TIME_RE.search(cleaned)
        vis_ts = m_time.group(1) if m_time else None

        is_uncertain = confidence is None or confidence < 0.70 or len(msg_text) < 3
        results.append(
            OcrLineResult(
                raw_text=msg_text,
                confidence=confidence,
                is_uncertain=is_uncertain,
                sender_name=sender,
                visible_timestamp=vis_ts,
                platform_indicator=platform_ind,
            )
        )
    return results


def deduplicate_transcript_entries(entries: list[tuple[int, Optional[str], OcrLineResult]]) -> list[tuple[int, Optional[str], OcrLineResult]]:
    """
    Deduplicate overlapping consecutive messages across frames without modifying original frames.
    Each item is (timestamp_ms, frame_id_str, OcrLineResult).
    """
    deduped: list[tuple[int, Optional[str], OcrLineResult]] = []
    recent_texts: list[str] = []
    for ts_ms, frame_id, line in entries:
        norm = re.sub(r"\s+", " ", line.raw_text.strip().lower())
        if norm in recent_texts[-8:]:
            continue
        recent_texts.append(norm)
        deduped.append((ts_ms, frame_id, line))
    return deduped
