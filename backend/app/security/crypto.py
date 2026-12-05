from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from typing import Optional

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.config import get_settings

_ph = PasswordHasher()


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _ph.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def dummy_verify() -> None:
    """Constant-time dummy verification for unknown references/users."""
    try:
        _ph.verify(_ph.hash("dummy-constant-time-value"), "wrong-value")
    except VerifyMismatchError:
        pass


def hmac_digest(value: str) -> str:
    settings = get_settings()
    return hmac.new(
        settings.session_pepper.encode("utf-8"),
        value.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def generate_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def encrypt_field(plaintext: Optional[str]) -> Optional[bytes]:
    """Encrypt a sensitive string using AES-256-GCM with 1-byte key_id + 12-byte nonce."""
    if plaintext is None:
        return None
    settings = get_settings()
    key = settings.get_encryption_key_bytes()
    key_id = settings.field_encryption_key_id & 0xFF
    nonce = os.urandom(12)
    aesgcm = AESGCM(key)
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), bytes([key_id]))
    return bytes([key_id]) + nonce + ciphertext


def decrypt_field(blob: Optional[bytes]) -> Optional[str]:
    """Decrypt a sensitive field encrypted by encrypt_field."""
    if blob is None:
        return None
    if len(blob) < 1 + 12 + 16:
        raise ValueError("Invalid encrypted field payload")
    settings = get_settings()
    key_id = blob[0]
    if key_id != (settings.field_encryption_key_id & 0xFF):
        raise ValueError(f"Unsupported encryption key_id: {key_id}")
    nonce = blob[1:13]
    ciphertext = blob[13:]
    aesgcm = AESGCM(settings.get_encryption_key_bytes())
    plaintext = aesgcm.decrypt(nonce, ciphertext, bytes([key_id]))
    return plaintext.decode("utf-8")


_BYTES_MAGIC = b"SVE1"


def encrypt_bytes(plaintext: bytes) -> bytes:
    """Encrypt raw binary evidence bytes using AES-256-GCM with magic header + key_id + 12-byte nonce."""
    settings = get_settings()
    key = settings.get_encryption_key_bytes()
    key_id = settings.field_encryption_key_id & 0xFF
    nonce = os.urandom(12)
    aesgcm = AESGCM(key)
    aad = _BYTES_MAGIC + bytes([key_id])
    ciphertext = aesgcm.encrypt(nonce, plaintext, aad)
    return aad + nonce + ciphertext


def decrypt_bytes(blob: bytes) -> bytes:
    """Decrypt binary evidence bytes encrypted by encrypt_bytes."""
    if not blob.startswith(_BYTES_MAGIC):
        return blob
    if len(blob) < 4 + 1 + 12 + 16:
        raise ValueError("Invalid encrypted evidence payload")
    settings = get_settings()
    key_id = blob[4]
    if key_id != (settings.field_encryption_key_id & 0xFF):
        raise ValueError(f"Unsupported encryption key_id: {key_id}")
    nonce = blob[5:17]
    ciphertext = blob[17:]
    aesgcm = AESGCM(settings.get_encryption_key_bytes())
    return aesgcm.decrypt(nonce, ciphertext, _BYTES_MAGIC + bytes([key_id]))
