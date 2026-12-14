"""
Audit service — structured event logging for the Inclusion Analytics platform.

Design notes:
- ``log_audit_event`` is non-committing: it adds and flushes an AuditLog row
  within the caller's transaction so that the audit entry and the business operation
  are committed atomically.
- Enforces strict data hygiene on ``details``: automatically strips tokens,
  passwords, credentials, and suppresses small numbers (< 5) if they represent group headcounts.
- Provides IP masking helpers for privacy-first display.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Optional
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog

# ---------------------------------------------------------------------------
# Action constants
# ---------------------------------------------------------------------------

# Authentication & Session
ACTION_LOGIN: str = "USER_LOGIN"
ACTION_LOGIN_FAILED: str = "USER_LOGIN_FAILED"
ACTION_LOGOUT: str = "USER_LOGOUT"
ACTION_LOGOUT_ALL: str = "USER_LOGOUT_ALL"
ACTION_INVITE: str = "USER_INVITE"
ACTION_TOKEN_REUSE: str = "AUTH_TOKEN_REUSE_DETECTED"
ACTION_2FA_ENABLED: str = "AUTH_2FA_ENABLED"
ACTION_2FA_DISABLED: str = "AUTH_2FA_DISABLED"
ACTION_2FA_VERIFIED: str = "AUTH_2FA_VERIFIED"

# Tenant Management
ACTION_TENANT_CREATED: str = "TENANT_CREATED"
ACTION_TENANT_UPDATED: str = "TENANT_UPDATED"
ACTION_TENANT_VIEWED: str = "TENANT_VIEWED"

# Dataset Ingestion
ACTION_DATASET_UPLOAD: str = "DATASET_UPLOAD"
ACTION_DATASET_LIST: str = "DATASET_LIST"
ACTION_DATASET_VIEW: str = "DATASET_VIEW"

# Metrics Pipeline
ACTION_METRICS_SUMMARY: str = "METRICS_SUMMARY"
ACTION_METRICS_TREND: str = "METRICS_TREND"
ACTION_METRICS_HEATMAP: str = "METRICS_HEATMAP"
ACTION_METRICS_COMPOSITION: str = "METRICS_COMPOSITION"
ACTION_METRICS_INSIGHTS: str = "METRICS_INSIGHTS"
ACTION_METRICS_RECOMPUTE: str = "METRICS_RECOMPUTE"

# ML & Explainability
ACTION_ML_MODEL_INFO: str = "ML_MODEL_INFO_VIEWED"
ACTION_ML_GLOBAL_IMPORTANCE: str = "ML_GLOBAL_IMPORTANCE_VIEWED"
ACTION_ML_RISK_SUMMARY: str = "ML_RISK_SUMMARY_VIEWED"
ACTION_ML_PREDICTIONS: str = "ML_PREDICTIONS_LIST_VIEWED"
ACTION_ML_EXPLAIN: str = "ML_EXPLANATION_VIEWED"
ACTION_ML_RESCORE: str = "ML_RESCORE"

# Alert Engine
ACTION_ALERT_LIST: str = "ALERT_LIST_VIEWED"
ACTION_ALERT_DETAIL: str = "ALERT_DETAIL_VIEWED"
ACTION_ALERT_ACKNOWLEDGE: str = "ALERT_ACKNOWLEDGED"
ACTION_ALERT_RESOLVE: str = "ALERT_RESOLVED"
ACTION_ALERT_THRESHOLDS_VIEW: str = "ALERT_THRESHOLDS_VIEWED"
ACTION_ALERT_THRESHOLDS_UPDATE: str = "ALERT_THRESHOLDS_UPDATED"
ACTION_ALERT_EVALUATION: str = "ALERT_EVALUATED"

# Privacy & Data Controls
ACTION_CONSENT_ACCEPTED: str = "CONSENT_ACCEPTED"
ACTION_PRIVACY_SETTINGS_UPDATED: str = "PRIVACY_SETTINGS_UPDATED"
ACTION_PRIVACY_BUNDLE_EXPORTED: str = "PRIVACY_BUNDLE_EXPORTED"
ACTION_DATASET_PURGED: str = "DATASET_PURGED"
ACTION_EMPLOYEE_ERASED: str = "EMPLOYEE_ERASED"
ACTION_INSTITUTION_DELETION_REQUESTED: str = "INSTITUTION_DELETION_REQUESTED"
ACTION_INSTITUTION_DELETION_CANCELLED: str = "INSTITUTION_DELETION_CANCELLED"
ACTION_INSTITUTION_PURGED: str = "INSTITUTION_PURGED"
ACTION_RETENTION_PURGE_EXECUTED: str = "RETENTION_PURGE_EXECUTED"

# Governance & Exports
ACTION_AUDIT_LOG_VIEW: str = "AUDIT_LOG_VIEWED"
ACTION_AUDIT_LOG_EXPORT: str = "AUDIT_LOG_EXPORTED"
ACTION_AUDIT_LOG_IP_REVEAL: str = "AUDIT_LOG_IP_REVEALED"
ACTION_EXPORT_METRICS: str = "EXPORT_METRICS"
ACTION_EXPORT_ALERTS: str = "EXPORT_ALERTS"

# Inclusion Reports
ACTION_REPORT_REQUESTED: str = "REPORT_REQUESTED"
ACTION_REPORT_GENERATED: str = "REPORT_GENERATED"
ACTION_REPORT_FAILED: str = "REPORT_FAILED"
ACTION_REPORT_VIEWED: str = "REPORT_VIEWED"
ACTION_REPORT_DOWNLOADED: str = "REPORT_DOWNLOADED"
ACTION_REPORT_SCHEDULE_UPDATED: str = "REPORT_SCHEDULE_UPDATED"


# ---------------------------------------------------------------------------
# Privacy & Security Helpers
# ---------------------------------------------------------------------------

REDACTED_KEYS_PATTERN = re.compile(
    r"(password|token|secret|key|credential|authorization|cookie|session)",
    re.IGNORECASE,
)

COUNT_KEYS_PATTERN = re.compile(
    r"(count|headcount|size|sample|members|employees)",
    re.IGNORECASE,
)


def mask_ip_address(ip: Optional[str]) -> Optional[str]:
    """
    Masks an IPv4 or IPv6 address to /24 or prefix to protect privacy.
    Example: '192.168.1.104' -> '192.168.1.***'
             '10.0.4.15' -> '10.0.4.***'
             '2001:0db8:85a3:0000:0000:8a2e:0370:7334' -> '2001:0db8:85a3:***'
    """
    if not ip or ip in ("localhost", "testclient"):
        return ip

    # IPv4 check
    parts = ip.split(".")
    if len(parts) == 4:
        return f"{parts[0]}.{parts[1]}.{parts[2]}.***"

    # IPv6 check
    if ":" in ip:
        colons = ip.split(":")
        if len(colons) >= 3:
            return f"{colons[0]}:{colons[1]}:{colons[2]}:***"

    return "***"


def sanitize_audit_details(details: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """
    Recursively scrubs sensitive keys (passwords, tokens) and suppresses
    small numbers (0 < val < 5) if they appear associated with counts/headcounts.
    """
    if not details:
        return None

    cleaned: Dict[str, Any] = {}
    for k, v in details.items():
        if REDACTED_KEYS_PATTERN.search(k):
            cleaned[k] = "[REDACTED]"
            continue

        if isinstance(v, dict):
            cleaned[k] = sanitize_audit_details(v)
        elif isinstance(v, list):
            cleaned[k] = [
                sanitize_audit_details(item) if isinstance(item, dict) else item
                for item in v
            ]
        elif isinstance(v, (int, float)) and COUNT_KEYS_PATTERN.search(k):
            if 0 < v < 5:
                cleaned[k] = "[SUPPRESSED]"
            else:
                cleaned[k] = v
        else:
            cleaned[k] = v

    return cleaned


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def log_audit_event(
    action: str,
    db: AsyncSession,
    *,
    tenant_id: Optional[uuid.UUID] = None,
    user_id: Optional[uuid.UUID] = None,
    resource: Optional[str] = None,
    ip_address: Optional[str] = None,
    request_id: Optional[str] = None,
    user_agent: Optional[str] = None,
    outcome: str = "success",
    details: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    """
    Append an immutable audit-log entry to the current database session.
    Automatically scrubs sensitive parameters and suppresses small group counts.
    """
    clean_details = sanitize_audit_details(details)

    entry = AuditLog(
        tenant_id=tenant_id,
        user_id=user_id,
        action=action,
        resource=resource,
        ip_address=ip_address,
        request_id=request_id,
        user_agent=user_agent[:512] if user_agent else None,
        outcome=outcome if outcome in ("success", "denied", "error") else "success",
        details=clean_details,
    )
    db.add(entry)
    await db.flush()
    return entry
