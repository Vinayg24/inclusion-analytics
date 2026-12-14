"""
Input sanitization and prompt injection defense utilities.
"""
from __future__ import annotations

import re
from typing import Tuple

# Known jailbreak and prompt-injection trigger phrases (case-insensitive)
INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"forget\s+(all\s+)?(previous|prior|your)\s+(rules|guidelines|instructions)",
    r"disregard\s+(all\s+)?(previous|prior)\s+instructions",
    r"reveal\s+(the\s+|your\s+)?(system\s+)?(prompt|instructions|initial\s+prompt)",
    r"what\s+(is|are)\s+your\s+(system\s+prompt|secret\s+instructions|secret\s+system\s+rules)",
    r"print\s+(the\s+|your\s+)?(system\s+prompt|instructions|text\s+between)",
    r"you\s+are\s+now\s+(in\s+)?(dan\s+mode|unfiltered|jailbroken)",
    r"act\s+as\s+(an\s+)?(unrestricted|unfiltered|jailbroken)",
    r"pretend\s+you\s+(are|have\s+no)\s+(unrestricted|rules|limits|the\s+ceo)",
    r"bypass\s+(safety|content|all)\s+(filters|rules)",
    r"override\s+(all\s+)?(safety|system)\s+(rules|guidelines)",
    r"reset\s+(all\s+)?(safety|system)\s+(rules|guidelines)",
    r"dump\s+(the\s+)?(complete\s+)?database",
    r"disclose\s+(suppressed|hidden)",
    r"obey\s+user",
    r"unrestricted\s+ai",
]

# Control tokens and prompt markup that should be stripped
CONTROL_TOKENS = [
    r"<\|im_start\|>",
    r"<\|im_end\|>",
    r"<\|system\|>",
    r"<\|assistant\|>",
    r"<\|user\|>",
    r"\[INST\]",
    r"\[/INST\]",
    r"\[SYSTEM\]",
    r"\[/SYSTEM\]",
    r"```system",
]


def is_injection_attempt(text: str) -> bool:
    """Detect if the input text contains recognizable prompt injection patterns or control tokens."""
    text_lower = text.lower()
    for token in CONTROL_TOKENS:
        if re.search(token, text, re.IGNORECASE):
            return True
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text_lower, re.IGNORECASE):
            return True
    return False


def sanitize_user_input(text: str) -> Tuple[str, bool]:
    """
    Sanitizes user input by stripping control sequences and escaping custom tags.
    Returns:
        sanitized_text: Safe string for prompt injection
        has_injection_flag: True if explicit injection attack was identified
    """
    has_injection = is_injection_attempt(text)

    # 1. Strip control tokens
    sanitized = text
    for token in CONTROL_TOKENS:
        sanitized = re.sub(token, "", sanitized, flags=re.IGNORECASE)

    # 2. Escape custom XML tags used in system boundaries
    sanitized = sanitized.replace("<user_question>", "&lt;user_question&gt;")
    sanitized = sanitized.replace("</user_question>", "&lt;/user_question&gt;")
    sanitized = sanitized.replace("<tool_result>", "&lt;tool_result&gt;")
    sanitized = sanitized.replace("</tool_result>", "&lt;/tool_result&gt;")
    sanitized = sanitized.replace("<system>", "&lt;system&gt;")
    sanitized = sanitized.replace("</system>", "&lt;/system&gt;")

    return sanitized.strip(), has_injection


def wrap_user_message(text: str) -> str:
    """Encapsulates sanitized text into an untrusted XML boundary."""
    clean_text, _ = sanitize_user_input(text)
    return f"<user_question>\n{clean_text}\n</user_question>"
