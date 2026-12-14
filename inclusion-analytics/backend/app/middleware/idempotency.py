"""
Idempotency Key Middleware and Cache Manager.

Guarantees exactly-once execution for state-mutating requests (file uploads,
recomputation triggers).
Reads standard 'Idempotency-Key' HTTP header.
- If request is currently processing: rejects duplicate with 409 Conflict.
- If request completed previously: returns cached HTTP response payload.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import hashlib
import json
import logging
import time
from typing import Any, Dict, Optional, Tuple

from fastapi import HTTPException, Request, Response, status

logger = logging.getLogger(__name__)

# In-memory storage for idempotency records with lock
_idempotency_store: Dict[str, Dict[str, Any]] = {}
_store_lock = asyncio.Lock()
IDEMPOTENCY_TTL_SECONDS = 86400  # 24 hours


class IdempotencyRecord:
    def __init__(self, key: str, tenant_id: str):
        self.key = key
        self.tenant_id = tenant_id
        self.status = "processing"
        self.response_status: Optional[int] = None
        self.response_body: Optional[str] = None
        self.response_headers: Dict[str, str] = {}
        self.created_at = time.time()


async def check_or_set_idempotency(
    key: str, tenant_id: str
) -> Tuple[bool, Optional[Dict[str, Any]]]:
    """
    Checks whether an idempotency key exists.
    Returns:
      (is_new, existing_record)
      - If is_new == True: marks key as 'processing' and caller proceeds.
      - If is_new == False: returns existing record (either 'processing' or 'completed').
    """
    composite_key = f"{tenant_id}:{key}"
    now = time.time()

    async with _store_lock:
        # Periodic cleanup of expired entries
        for k in list(_idempotency_store.keys()):
            if (now - _idempotency_store[k]["created_at"]) > IDEMPOTENCY_TTL_SECONDS:
                _idempotency_store.pop(k, None)

        if composite_key in _idempotency_store:
            record = _idempotency_store[composite_key]
            return False, record

        _idempotency_store[composite_key] = {
            "status": "processing",
            "created_at": now,
            "response_status": None,
            "response_body": None,
            "response_headers": {},
        }
        return True, None


async def save_idempotency_response(
    key: str, tenant_id: str, status_code: int, body_str: str, headers: Dict[str, str]
) -> None:
    """Save the final HTTP response for a completed idempotent operation."""
    composite_key = f"{tenant_id}:{key}"
    async with _store_lock:
        if composite_key in _idempotency_store:
            _idempotency_store[composite_key]["status"] = "completed"
            _idempotency_store[composite_key]["response_status"] = status_code
            _idempotency_store[composite_key]["response_body"] = body_str
            _idempotency_store[composite_key]["response_headers"] = {
                k: v for k, v in headers.items() if k.lower() in ("content-type", "x-request-id")
            }
            logger.debug("Idempotency response saved for [%s].", composite_key)

