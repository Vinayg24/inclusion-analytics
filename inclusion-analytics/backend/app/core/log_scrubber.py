"""
PII, Protected Attribute, and Credential Log Scrubber.

Intercepts log records before emission and redacts sensitive data:
- Passwords, secret keys, recovery codes, and hashes
- Bearer and JWT authentication tokens, session cookies
- Email addresses and personal identifiers
- Social Security Numbers (SSN) and credit card numbers
- Exact employee compensation / salary figures
- Protected attributes (gender, ethnicity, race, disability) when logged in sensitive contexts
- Small-cell headcount values (< 5) that risk individual re-identification
"""
from __future__ import annotations

import logging
import re
from typing import Any

# Regular expression patterns for sensitive data
EMAIL_REGEX = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)
JWT_REGEX = re.compile(
    r"\beyJ[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+\b"
)
BEARER_REGEX = re.compile(
    r"\bBearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE
)
PASSWORD_PARAM_REGEX = re.compile(
    r'(?i)(password|secret|token|api_key|access_token|refresh_token|totp_secret|recovery_hash)\s*[:=]\s*["\']?([^"\'\s,;]+)["\']?'
)
SSN_REGEX = re.compile(
    r"\b\d{3}-\d{2}-\d{4}\b"
)
CREDIT_CARD_REGEX = re.compile(
    r"\b(?:\d{4}[ -]?){3}\d{4}\b"
)
SALARY_REGEX = re.compile(
    r'(?i)(salary|compensation|annual_pay|base_pay|wage)\s*[:=]\s*["\']?(\$?\d[\d,.]*)["\']?'
)
# Redact protected individual demographic attributes if logged
PROTECTED_ATTR_REGEX = re.compile(
    r'(?i)(ethnicity|race|gender|disability_status|sexual_orientation)\s*[:=]\s*["\']?([^"\'\s,;]+)["\']?'
)
# Redact small-cell individual counts (< 5) when logged in demographic contexts
SMALL_CELL_REGEX = re.compile(
    r'(?i)(headcount|cell_size|group_count|subgroup_n)\s*[:=]\s*["\']?([0-4])\b'
)


def scrub_sensitive_data(text: str) -> str:
    """Sanitize *text* by replacing PII, credentials, compensation, and protected data with markers."""
    if not isinstance(text, str):
        text = str(text)

    # 1. Redact Bearer tokens first, then standalone JWTs
    text = BEARER_REGEX.sub("Bearer [REDACTED_TOKEN]", text)
    text = JWT_REGEX.sub("[REDACTED_JWT]", text)

    # 2. Redact password/token parameters
    text = PASSWORD_PARAM_REGEX.sub(r'\1="[REDACTED]"', text)

    # 3. Redact Email addresses
    text = EMAIL_REGEX.sub("[REDACTED_EMAIL]", text)

    # 4. Redact SSNs and Credit Cards
    text = SSN_REGEX.sub("[REDACTED_SSN]", text)
    text = CREDIT_CARD_REGEX.sub("[REDACTED_CARD]", text)

    # 5. Redact Compensation / Salary figures
    text = SALARY_REGEX.sub(r'\1="[REDACTED_COMPENSATION]"', text)

    # 6. Redact Protected Demographic Attributes
    text = PROTECTED_ATTR_REGEX.sub(r'\1="[REDACTED_PROTECTED_ATTRIBUTE]"', text)

    # 7. Redact Small-Cell Individual Counts (< 5)
    text = SMALL_CELL_REGEX.sub(r'\1="[REDACTED_SMALL_CELL]"', text)

    return text


class SensitiveDataScrubberFilter(logging.Filter):
    """Logging filter that redacts PII and secrets from all log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = scrub_sensitive_data(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    k: scrub_sensitive_data(v) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    scrub_sensitive_data(arg) if isinstance(arg, str) else arg
                    for arg in record.args
                )
        return True
