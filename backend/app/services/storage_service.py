from __future__ import annotations

import hashlib
import os
import secrets
from pathlib import Path
from typing import Optional

from app.config import get_settings
from app.security.crypto import decrypt_bytes, encrypt_bytes


class StorageService:
    """Private object storage abstraction supporting S3/MinIO or local private filesystem with AES-256-GCM at rest."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_dir = Path(self.settings.local_storage_dir).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self._s3_client = None

    def _use_local(self) -> bool:
        return self.settings.app_env == "local" or self.settings.s3_access_key_id == "CHANGE_ME"

    def _local_path(self, bucket: str, key: str) -> Path:
        safe_bucket = bucket.replace("/", "_").replace("..", "_")
        safe_key = key.lstrip("/").replace("..", "_")
        p = (self.base_dir / safe_bucket / safe_key).resolve()
        if not str(p).startswith(str(self.base_dir)):
            raise ValueError("Invalid storage key")
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def generate_random_key(self, prefix: str = "", ext: str = "") -> str:
        token = secrets.token_hex(16)
        clean_prefix = prefix.strip("/")
        suffix = f".{ext.lstrip('.')}" if ext else ""
        return f"{clean_prefix}/{token}{suffix}" if clean_prefix else f"{token}{suffix}"

    def _should_encrypt_bucket(self, bucket: str) -> bool:
        return bucket != self.settings.s3_bucket_public_media

    def put_bytes(self, bucket: str, key: str, data: bytes) -> str:
        sha256 = hashlib.sha256(data).hexdigest()
        payload = encrypt_bytes(data) if self._should_encrypt_bucket(bucket) else data
        if self._use_local():
            path = self._local_path(bucket, key)
            path.write_bytes(payload)
            return sha256
        import boto3

        if self._s3_client is None:
            self._s3_client = boto3.client(
                "s3",
                endpoint_url=self.settings.s3_endpoint_url,
                region_name=self.settings.s3_region,
                aws_access_key_id=self.settings.s3_access_key_id,
                aws_secret_access_key=self.settings.s3_secret_access_key,
            )
        self._s3_client.put_object(Bucket=bucket, Key=key, Body=payload)
        return sha256

    def get_bytes(self, bucket: str, key: str) -> Optional[bytes]:
        raw: Optional[bytes] = None
        if self._use_local():
            path = self._local_path(bucket, key)
            if not path.exists():
                return None
            raw = path.read_bytes()
        else:
            import boto3

            if self._s3_client is None:
                self._s3_client = boto3.client(
                    "s3",
                    endpoint_url=self.settings.s3_endpoint_url,
                    region_name=self.settings.s3_region,
                    aws_access_key_id=self.settings.s3_access_key_id,
                    aws_secret_access_key=self.settings.s3_secret_access_key,
                )
            try:
                resp = self._s3_client.get_object(Bucket=bucket, Key=key)
                raw = resp["Body"].read()
            except Exception:
                return None
        if raw is None:
            return None
        return decrypt_bytes(raw) if self._should_encrypt_bucket(bucket) else raw

    def delete_object(self, bucket: str, key: str) -> None:
        if self._use_local():
            path = self._local_path(bucket, key)
            if path.exists():
                os.remove(path)
            return
        import boto3

        if self._s3_client is None:
            self._s3_client = boto3.client(
                "s3",
                endpoint_url=self.settings.s3_endpoint_url,
                region_name=self.settings.s3_region,
                aws_access_key_id=self.settings.s3_access_key_id,
                aws_secret_access_key=self.settings.s3_secret_access_key,
            )
        self._s3_client.delete_object(Bucket=bucket, Key=key)


storage_service = StorageService()
