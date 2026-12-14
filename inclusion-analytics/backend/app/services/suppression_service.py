"""
Privacy suppression service.

Implements statistical disclosure control (k-anonymity / cell suppression):
1. Primary suppression: Any group with size < threshold is suppressed (value=None, suppressed=True).
2. Complementary (secondary) suppression: If exactly one group is suppressed in a multi-group
   distribution, suppress the second smallest group as well so the hidden value cannot be
   reverse-calculated by subtracting other groups from the known total.
"""
from __future__ import annotations

import copy
from typing import Any, Sequence, Union

from app.config import get_settings


def apply_suppression_rule(
    groups: Sequence[dict[str, Any]],
    threshold: int | None = None,
    value_key: str = "count",
) -> list[dict[str, Any]]:
    """
    Apply primary and complementary privacy suppression to group metrics.

    Args:
        groups: List of group dictionaries (e.g. [{"group": "HR", "count": 4}, ...]).
        threshold: Minimum allowed group size before suppression.
                   Defaults to Settings.privacy_suppression_threshold (default 5).
        value_key: The dict key representing the numeric count or value to protect.

    Returns:
        New list of dictionaries with `suppressed: bool` and `[value_key]: int | float | None`.
    """
    if threshold is None:
        threshold = get_settings().privacy_suppression_threshold

    # Deep copy so input objects are not mutated
    result: list[dict[str, Any]] = [copy.deepcopy(g) for g in groups]

    if not result:
        return result

    # 1. Primary suppression: identify groups below threshold
    suppressed_indices: set[int] = set()
    for idx, item in enumerate(result):
        raw_val = item.get(value_key)
        # Suppress if missing, None, or strictly less than threshold
        if raw_val is None or raw_val < threshold:
            item[value_key] = None
            item["suppressed"] = True
            suppressed_indices.add(idx)
        else:
            item["suppressed"] = False

    # 2. Complementary (Secondary) suppression
    # If exactly 1 group is suppressed in a set of 2 or more groups,
    # the suppressed value could be derived as (Total - sum(remaining)).
    # We must suppress at least one additional group (the smallest non-suppressed group).
    if len(result) >= 2 and len(suppressed_indices) == 1:
        # Find non-suppressed candidate with the lowest original value
        unsuppressed_candidates = [
            (idx, groups[idx].get(value_key, float("inf")))
            for idx in range(len(result))
            if idx not in suppressed_indices
        ]
        if unsuppressed_candidates:
            # Sort by original value ascending
            unsuppressed_candidates.sort(key=lambda x: x[1])
            secondary_idx = unsuppressed_candidates[0][0]
            result[secondary_idx][value_key] = None
            result[secondary_idx]["suppressed"] = True
            result[secondary_idx]["complementary_suppressed"] = True

    return result

