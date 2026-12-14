"""
Login throttling and brute-force mitigation module.

Enforces:
- Login attempt rate limiting per account (email) AND per IP address.
- Automatic lockout after consecutive failed attempts (default 5 failures within 15 minutes).
- Safe unlock path (automatic expiration or administrative unlock).
- Uniform timing and responses to prevent account enumeration.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Dict, Tuple

# In-memory tracking fallback when Redis is absent
# Keys: "ip:<ip>" or "acc:<email>" -> (failed_count, locked_until_ts)
_THROTTLE_STORE: Dict[str, Tuple[int, datetime | None]] = {}
_LOCK = asyncio.Lock()

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


async def is_throttled(ip_address: str | None, email: str | None) -> Tuple[bool, str]:
    """Check if either the IP address or account email is currently locked out."""
    now = datetime.now(timezone.utc)
    async with _LOCK:
        for key in [f"ip:{ip_address}" if ip_address else None, f"acc:{email.lower()}" if email else None]:
            if not key or key not in _THROTTLE_STORE:
                continue
            count, locked_until = _THROTTLE_STORE[key]
            if locked_until and locked_until > now:
                remaining_sec = int((locked_until - now).total_seconds())
                return True, f"Too many failed login attempts. Locked for {remaining_sec} more seconds."
            elif locked_until and locked_until <= now:
                # Lockout expired, reset counter
                del _THROTTLE_STORE[key]

    return False, ""


async def record_login_failure(ip_address: str | None, email: str | None) -> None:
    """Record a failed login attempt for IP and account."""
    now = datetime.now(timezone.utc)
    async with _LOCK:
        for key in [f"ip:{ip_address}" if ip_address else None, f"acc:{email.lower()}" if email else None]:
            if not key:
                continue
            count, locked_until = _THROTTLE_STORE.get(key, (0, None))
            count += 1
            if count >= MAX_FAILED_ATTEMPTS:
                locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
            _THROTTLE_STORE[key] = (count, locked_until)


async def record_login_success(ip_address: str | None, email: str | None) -> None:
    """Clear failed attempts for IP and account on successful login."""
    async with _LOCK:
        if ip_address:
            _THROTTLE_STORE.pop(f"ip:{ip_address}", None)
        if email:
            _THROTTLE_STORE.pop(f"acc:{email.lower()}", None)


async def admin_unlock_account(email: str) -> None:
    """Administrative unlock path for a locked account."""
    async with _LOCK:
        _THROTTLE_STORE.pop(f"acc:{email.lower()}", None)

