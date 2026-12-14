"""
Password policy enforcement module.

Implements NIST SP 800-63B guidelines:
- Prioritizes length over arbitrary complexity rules (minimum 12 characters).
- Checks against an offline database of common/breached passwords.
- Rejects easily guessable repetitive or sequential patterns.
"""
from __future__ import annotations

import re

# Offline catalog of widely breached / common passwords
COMMON_PASSWORDS = frozenset([
    "password1234",
    "password12345",
    "password123456",
    "123456789012",
    "1234567890123",
    "qwertyuiop12",
    "admin12345678",
    "administrator1",
    "welcome123456",
    "inclusion1234",
    "analytics1234",
    "iloveyou12345",
    "changeme12345",
    "letmein123456",
    "trustno112345",
    "dragon1234567",
    "master1234567",
    "monkey1234567",
    "sunshine12345",
    "princess12345",
    "football12345",
    "superman12345",
    "batman1234567",
    "starwars12345",
    "defaultpassword",
])


def validate_password_policy(password: str, min_length: int = 12) -> None:
    """Validate that *password* complies with the institutional password policy.

    Args:
        password: Raw candidate password string.
        min_length: Minimum allowed character length (default 12).

    Raises:
        ValueError: If the password violates length, breach, or repetition rules.
    """
    if not password:
        raise ValueError("Password cannot be empty.")

    if len(password) < min_length:
        raise ValueError(
            f"Password must be at least {min_length} characters in length."
        )

    # Check against offline common/breached passwords
    cleaned = password.strip().lower()
    if cleaned in COMMON_PASSWORDS:
        raise ValueError(
            "Password is too common or appears in known breached password lists. "
            "Please select a more unique passphrase."
        )

    # Check for excessive repetition (e.g., 'aaaaaaaaaaaa')
    if len(set(password)) < 4:
        raise ValueError(
            "Password lacks character diversity. Avoid using repeating characters."
        )

    # Check for simple sequential runs (e.g. '123456789012' or 'abcdefghijkl')
    seq_digits = "01234567890123456789"
    seq_letters = "abcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyz"
    if cleaned in seq_digits or cleaned in seq_letters:
        raise ValueError(
            "Password cannot be a simple sequential sequence of numbers or letters."
        )

