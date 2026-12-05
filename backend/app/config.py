from __future__ import annotations

import base64
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Core
    app_env: Literal["local", "demo", "production"] = "local"
    public_base_url: str = "https://localhost"
    api_internal_url: str = "http://api:8000"
    log_level: str = "INFO"

    # Database
    database_url: str = "sqlite+pysqlite:///./safevoice_local.db"

    # Object storage
    s3_endpoint_url: str = "http://minio:9000"
    s3_region: str = "us-east-1"
    s3_access_key_id: str = "CHANGE_ME"
    s3_secret_access_key: str = "CHANGE_ME"
    s3_bucket_quarantine: str = "quarantine"
    s3_bucket_evidence: str = "evidence"
    s3_bucket_raw: str = "raw"
    s3_bucket_reports: str = "reports"
    s3_bucket_public_media: str = "public-media"
    s3_bucket_recordings: str = "recordings"
    s3_presign_ttl_seconds: int = 60
    local_storage_dir: str = "./local_storage"

    # Crypto / sessions
    field_encryption_key: str = "base64:" + base64.b64encode(b"0" * 32).decode("ascii")
    field_encryption_key_id: int = 1
    session_pepper: str = "local-dev-pepper-change-in-production"
    session_idle_minutes: int = 30
    session_absolute_hours: int = 12
    cookie_secure: bool = False

    # Anti-abuse & Auth
    captcha_provider: Literal["altcha", "turnstile", "none"] = "altcha"
    altcha_hmac_key: str = "local-altcha-key"
    turnstile_secret_key: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_from_email: str = ""
    email_verification_required: bool = True

    # Malware scanning
    clamav_host: str = "clamav"
    clamav_port: int = 3310
    clamav_enabled: bool = False

    # OSINT connectors
    youtube_api_key: str = ""
    youtube_daily_unit_budget: int = 10000
    x_bearer_token: str = ""

    # AI
    llm_provider: Literal["gemini", "none"] = "none"
    gemini_api_key: str = ""
    llm_model: str = "gemini-2.5-flash"
    encoder_model: str = "cardiffnlp/twitter-roberta-base-hate-latest"
    encoder_model_revision: str = ""
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dim: int = 384
    hf_home: str = "/models"

    # Demo / Seed
    seed_admin_email: str = "admin@example.org"
    seed_admin_password: str = "SafeVoiceAdmin!2026"

    def get_encryption_key_bytes(self) -> bytes:
        raw = self.field_encryption_key
        if raw.startswith("base64:"):
            raw = raw[len("base64:") :]
        decoded = base64.b64decode(raw)
        if len(decoded) != 32:
            raise ValueError("FIELD_ENCRYPTION_KEY must decode to 32 bytes for AES-256-GCM")
        return decoded


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
