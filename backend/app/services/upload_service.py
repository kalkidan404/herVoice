from __future__ import annotations

import hashlib
import io
import socket
import struct
import uuid
from typing import Any

import filetype
from PIL import Image
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.incidents import IncidentFile
from app.services import audit_service
from app.services.storage_service import storage_service

ALLOWED_UPLOAD_MIMES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


def validate_and_quarantine_bytes(data: bytes) -> tuple[str, str]:
    if len(data) == 0:
        raise ValueError("Empty upload")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("File exceeds 10 MB limit")

    kind = filetype.guess(data)
    if kind is None or kind.mime not in ALLOWED_UPLOAD_MIMES:
        raise ValueError("Unsupported or spoofed file type")

    if kind.mime.startswith("image/"):
        try:
            with Image.open(io.BytesIO(data)) as img:
                img.verify()
        except Exception as exc:
            raise ValueError("Malformed or corrupted image") from exc

    sha256 = hashlib.sha256(data).hexdigest()
    return kind.mime, sha256


def strip_exif_derivative(data: bytes, mime: str) -> bytes | None:
    if not mime.startswith("image/"):
        return None
    with Image.open(io.BytesIO(data)) as img:
        clean = Image.new(img.mode, img.size)
        clean.putdata(list(img.getdata()))
        out = io.BytesIO()
        fmt = "PNG" if mime == "image/png" else ("WEBP" if mime == "image/webp" else "JPEG")
        clean.save(out, format=fmt)
        return out.getvalue()


def scan_with_clamav(data: bytes) -> str:
    settings = get_settings()
    if not settings.clamav_enabled:
        # In local/test mode without ClamAV daemon, check EICAR signature safely
        if b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE" in data:
            return "INFECTED"
        return "CLEAN"
    try:
        with socket.create_connection((settings.clamav_host, settings.clamav_port), timeout=5) as sock:
            sock.sendall(b"zINSTREAM\0")
            sock.sendall(struct.pack("!I", len(data)) + data)
            sock.sendall(struct.pack("!I", 0))
            resp = sock.recv(4096).decode("utf-8", errors="ignore")
            if "FOUND" in resp:
                return "INFECTED"
            if "OK" in resp:
                return "CLEAN"
            return "SCAN_ERROR"
    except Exception:
        return "SCAN_ERROR"


def handle_malware_scan(db: Session, payload: dict[str, Any]) -> None:
    file_id = uuid.UUID(str(payload["file_id"]))
    rec = db.get(IncidentFile, file_id)
    if rec is None:
        return
    settings = get_settings()
    raw = storage_service.get_bytes(settings.s3_bucket_quarantine, rec.object_key)
    if raw is None:
        rec.scan_status = "SCAN_ERROR"
        rec.processing_status = "FAILED"
        db.commit()
        return

    scan_result = scan_with_clamav(raw)
    rec.scan_status = scan_result
    if scan_result == "CLEAN":
        deriv = strip_exif_derivative(raw, rec.media_type_detected)
        if deriv is not None:
            dkey = storage_service.generate_random_key(prefix="derivatives", ext="png")
            storage_service.put_bytes(settings.s3_bucket_evidence, dkey, deriv)
            rec.derivative_object_key = dkey
        rec.processing_status = "READY"
    elif scan_result == "INFECTED":
        rec.processing_status = "BLOCKED"
    else:
        rec.processing_status = "QUARANTINED"

    audit_service.record(
        db,
        action=f"upload.scan_{scan_result.lower()}",
        object_type="incident_file",
        object_ref=str(rec.id),
        actor_type="SYSTEM",
        metadata={"scan_status": scan_result},
    )
    db.commit()
