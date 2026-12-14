"""
RFC 6238 Time-Based One-Time Password (TOTP) module.

Pure-Python standard-library implementation compatible with Google Authenticator,
Authy, 1Password, and other RFC 6238 compliant authenticators.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import struct
import time
from typing import Tuple


def generate_totp_secret() -> str:
    """Generate a 160-bit cryptographically random base32 TOTP secret."""
    random_bytes = os.urandom(20)
    return base64.b32encode(random_bytes).decode("ascii").replace("=", "")


def get_totp_code(secret: str, for_time: float | None = None, interval: int = 30) -> str:
    """Compute the 6-digit TOTP code for *secret* at *for_time* (default now)."""
    current_time = time.time() if for_time is None else for_time
    counter = int(current_time) // interval

    # Pad secret to valid base32 length
    padded_secret = secret.upper() + "=" * (-len(secret) % 8)
    key = base64.b32decode(padded_secret, casefold=True)

    msg = struct.pack(">Q", counter)
    h = hmac.new(key, msg, hashlib.sha1).digest()
    offset = h[19] & 0x0F
    code = (struct.unpack(">I", h[offset : offset + 4])[0] & 0x7FFFFFFF) % 1_000_000
    return f"{code:06d}"


def verify_totp_code(secret: str, code: str, window: int = 1, interval: int = 30) -> bool:
    """Verify that *code* matches *secret* within the time tolerance window.

    Args:
        secret: Base32-encoded TOTP shared secret.
        code: 6-digit candidate string.
        window: Drift tolerance in number of intervals (default 1 -> ±30 seconds).
        interval: Time-step size in seconds (default 30).

    Returns:
        True if the code is valid for any interval in the window; False otherwise.
    """
    if not code or len(code) != 6 or not code.isdigit():
        return False

    current_time = time.time()
    for drift in range(-window, window + 1):
        test_time = current_time + (drift * interval)
        if hmac.compare_digest(get_totp_code(secret, for_time=test_time, interval=interval), code):
            return True
    return False


def generate_recovery_codes(count: int = 8) -> Tuple[list[str], list[str]]:
    """Generate *count* random recovery codes and their SHA-256 hashes for storage.

    Returns:
        (plain_codes, hashed_codes)
    """
    plain_codes: list[str] = []
    hashed_codes: list[str] = []

    for _ in range(count):
        code = secrets.token_hex(4).upper()  # 8-char hex code e.g. 'A1B2C3D4'
        plain_codes.append(code)
        hashed_codes.append(hashlib.sha256(code.encode("utf-8")).hexdigest())

    return plain_codes, hashed_codes


def verify_recovery_code(plain_code: str, hashed_codes: list[str]) -> Tuple[bool, list[str]]:
    """Verify *plain_code* against *hashed_codes*. If matched, remove and return remaining."""
    if not plain_code or not hashed_codes:
        return False, hashed_codes

    code_hash = hashlib.sha256(plain_code.strip().upper().encode("utf-8")).hexdigest()
    if code_hash in hashed_codes:
        remaining = [h for h in hashed_codes if h != code_hash]
        return True, remaining
    return False, hashed_codes


def get_provisioning_uri(secret: str, email: str, issuer: str = "Inclusion Analytics") -> str:
    """Generate otpauth:// URI suitable for QR codes."""
    return f"otpauth://totp/{issuer}:{email}?secret={secret}&issuer={issuer}&algorithm=SHA1&digits=6&period=30"

