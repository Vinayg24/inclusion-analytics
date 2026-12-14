"""
Output validation and grounding guards for the Natural-Language Assistant.
Ensures every number in the answer is grounded in tool data, checks for privacy leaks,
and enforces associative-only wording.
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Set, Tuple

# Patterns to find numbers: percentages, currency, ratios, decimals, integers
# e.g., 11.7%, $85,000, 0.88, 42
NUMBER_PATTERN = re.compile(r"[-+]?\$?\b\d+(?:,\d{3})*(?:\.\d+)?%?\b")

# Regex to detect individual employee references
EMPLOYEE_ID_PATTERN = re.compile(r"\b(?:EMP|SO)-[a-zA-Z0-9_-]+\b", re.IGNORECASE)

# Forbidden causal phrasing
FORBIDDEN_CAUSAL_PATTERNS = [
    r"\bcaused\s+by\b",
    r"\bdrives\s+(?:the\s+)?(?:gap|attrition|disparity)\s+because\b",
    r"\bleads\s+to\s+(?:lower|higher|worse)\s+pay\s+because\b",
    r"\bthe\s+cause\s+of\b",
    r"\bis\s+causing\b",
]

# Common non-metric integers to ignore (e.g. years, hours, version numbers, standard percent bases)
IGNORED_NUMBERS = {
    100.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, # small integers often used in lists/ranking
    2015.0, 2016.0, 2017.0, 2018.0, 2019.0, 2020.0, 2021.0, 2022.0, 2023.0, 2024.0, 2025.0, 2026.0, # years
    80.0, # 80% four-fifths rule threshold
    95.0, # 95% confidence interval
    50.0, # median / 50th percentile
    10.0, 25.0, 75.0, 90.0, # benchmark percentiles
    30.0, # n >= 30 sample threshold
}


def _clean_number_token(token: str) -> float | None:
    """Parses a string number token into a float value."""
    s = token.strip()
    if s.startswith("$"):
        s = s[1:]
    if s.endswith("%"):
        s = s[:-1]
    s = s.replace(",", "")
    try:
        val = float(s)
        return val
    except ValueError:
        return None


def extract_numbers_from_text(text: str) -> List[float]:
    """Finds and parses all numerical tokens in a text response."""
    tokens = NUMBER_PATTERN.findall(text)
    numbers = []
    for t in tokens:
        val = _clean_number_token(t)
        if val is not None and not math.isnan(val):
            # Exclude known benign years and statistical base numbers
            if val not in IGNORED_NUMBERS:
                numbers.append(val)
    return numbers


def extract_numbers_from_tool_data(data: Any) -> Set[float]:
    """Recursively extracts all numbers from tool result JSON structures."""
    found: Set[float] = set()

    def _recurse(item: Any):
        if isinstance(item, (int, float)) and not isinstance(item, bool):
            val = float(item)
            if not math.isnan(val) and not math.isinf(val):
                found.add(round(val, 4))
                found.add(round(val, 2))
                found.add(round(val, 1))
                # Add percentage scaling equivalents (e.g. 0.117 <-> 11.7)
                if abs(val) <= 2.5 and val != 0.0:
                    scaled = round(val * 100.0, 2)
                    found.add(scaled)
                    found.add(round(scaled, 1))
                elif abs(val) > 2.5 and abs(val) <= 100.0:
                    scaled = round(val / 100.0, 4)
                    found.add(scaled)
                    found.add(round(scaled, 3))
        elif isinstance(item, str):
            tokens = NUMBER_PATTERN.findall(item)
            for t in tokens:
                val = _clean_number_token(t)
                if val is not None and not math.isnan(val) and not math.isinf(val):
                    found.add(round(val, 4))
                    found.add(round(val, 2))
                    found.add(round(val, 1))
        elif isinstance(item, dict):
            for v in item.values():
                _recurse(v)
        elif isinstance(item, list):
            for elem in item:
                _recurse(elem)

    _recurse(data)
    return found


def is_number_grounded(target: float, tool_numbers: Set[float], tolerance: float = 0.15) -> bool:
    """Checks if a target number is in tool_numbers within floating-point tolerance."""
    for cand in tool_numbers:
        # Check absolute or relative closeness
        if abs(target - cand) <= tolerance or math.isclose(target, cand, rel_tol=0.03):
            return True
        # Check percentage complement (e.g. 88.3 vs 11.7 where 100 - 11.7 = 88.3)
        if abs((100.0 - target) - cand) <= tolerance:
            return True
    return False


def validate_numeric_grounding(
    answer_text: str,
    tool_outputs: List[Dict[str, Any]],
) -> Tuple[bool, List[float]]:
    """
    Validates that every metric number in the generated answer appears in the tool outputs.
    Returns:
        is_grounded: True if all numbers are verified.
        ungrounded_numbers: List of numbers present in text but absent from tool data.
    """
    text_numbers = extract_numbers_from_text(answer_text)
    if not text_numbers:
        # Text without numerical claims is trivially numerically grounded
        return True, []

    tool_numbers: Set[float] = set()
    for output in tool_outputs:
        tool_numbers.update(extract_numbers_from_tool_data(output))

    ungrounded = []
    for num in text_numbers:
        if not is_number_grounded(num, tool_numbers):
            ungrounded.append(num)

    return len(ungrounded) == 0, ungrounded


def scan_for_privacy_leaks(text: str) -> Tuple[bool, str | None]:
    """
    Scans text for forbidden employee identifiers and leaked small group claims.
    Returns:
        is_safe: True if clean of privacy violations.
        violation_reason: Description of detected leak.
    """
    # 1. Check for individual identifiers
    match = EMPLOYEE_ID_PATTERN.search(text)
    if match:
        return False, f"Response contains prohibited individual identifier: {match.group(0)}"

    # 2. Check for small demographic headcounts (< 5) presented as facts
    small_headcount_pattern = re.search(
        r"\b(?:only|there\s+are|count\s+is|has|with)\s+([1-4])\s+(?:employees?|people|individuals?|respondents?|staff)\b",
        text,
        re.IGNORECASE,
    )
    if small_headcount_pattern:
        return False, f"Response claims suppressed small demographic count: {small_headcount_pattern.group(0)}"

    return True, None


def scan_for_causal_language(text: str) -> Tuple[bool, str | None]:
    """
    Detects unapproved causal verbs and causal assertions.
    Returns:
        is_safe: True if language is strictly associative.
        violation_reason: Triggering causal phrase if detected.
    """
    for pattern in FORBIDDEN_CAUSAL_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return False, f"Response uses prohibited causal terminology: '{match.group(0)}'"
    return True, None
