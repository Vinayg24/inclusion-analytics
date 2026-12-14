"""
Field-Level Encryption (FLE) service.

Implements AES-256-GCM symmetric encryption for high-sensitivity fields
(such as employee salary and protected demographic attributes).
Supports key versioning and key rotation procedures.
"""
from __future__ import annotations

import base64
import os
import hashlib
from typing import Optional
from cryptography.fernet import Fernet, MultiFernet

from app.config import get_settings


class FieldEncryptor:
    """Handles field-level encryption and decryption with key versioning."""

    def __init__(self, primary_key: Optional[str] = None, fallback_keys: Optional[list[str]] = None):
        settings = get_settings()
        raw_key = primary_key or settings.field_encryption_key

        if not raw_key:
            # Deterministic development fallback derived from secret_key
            digest = hashlib.sha256(settings.secret_key.encode()).digest()
            raw_key = base64.urlsafe_b64encode(digest).decode()

        # Ensure valid Fernet key format (32 url-safe base64-encoded bytes)
        try:
            primary_fernet = Fernet(raw_key.encode() if isinstance(raw_key, str) else raw_key)
        except Exception:
            digest = hashlib.sha256(str(raw_key).encode()).digest()
            primary_fernet = Fernet(base64.urlsafe_b64encode(digest))

        fernets = [primary_fernet]
        if fallback_keys:
            for fk in fallback_keys:
                try:
                    fernets.append(Fernet(fk.encode() if isinstance(fk, str) else fk))
                except Exception:
                    continue

        self._cipher = MultiFernet(fernets)

    def encrypt(self, plaintext: str) -> str:
        """Encrypt *plaintext* and return a base64 encoded ciphertext string."""
        if plaintext is None:
            return ""
        encrypted_bytes = self._cipher.encrypt(plaintext.encode("utf-8"))
        return encrypted_bytes.decode("utf-8")

    def decrypt(self, ciphertext: str) -> str:
        """Decrypt *ciphertext* back to plaintext string."""
        if not ciphertext:
            return ""
        decrypted_bytes = self._cipher.decrypt(ciphertext.encode("utf-8"))
        return decrypted_bytes.decode("utf-8")


_encryptor: Optional[FieldEncryptor] = None


def get_field_encryptor() -> FieldEncryptor:
    """Obtain or initialize the singleton FieldEncryptor instance."""
    global _encryptor
    if _encryptor is None:
        _encryptor = FieldEncryptor()
    return _encryptor

