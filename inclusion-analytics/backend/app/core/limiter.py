"""
Rate limiting configuration using slowapi.
"""
from __future__ import annotations

from slowapi import Limiter
from slowapi.util import get_remote_address

# Default rate limiter keyed by client remote address
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["120/minute"],
    storage_uri="memory://",
)

