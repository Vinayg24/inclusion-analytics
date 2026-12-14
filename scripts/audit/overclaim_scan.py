#!/usr/bin/env python3
"""
Overclaim & Honesty Scanner for Inclusion Analytics Platform.

Scans documentation, landing pages, UI copy, and code comments for high-risk
overclaims (legal compliance claims, certification claims, absolute security/fairness
claims, and unverified statistics).

Exits non-zero if any unreviewed or unjustified hits are found.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ALLOWLIST_PATH = REPO_ROOT / "scripts" / "audit" / "overclaim_allowlist.json"

# File patterns to scan
SCAN_INCLUDE_EXTENSIONS = {".md", ".tsx", ".ts", ".py", ".html"}

# Directories to scan
SCAN_DIRS = [
    REPO_ROOT / "docs",
    REPO_ROOT / "README.md",
    REPO_ROOT / "inclusion-analytics" / "frontend" / "src",
    REPO_ROOT / "inclusion-analytics" / "backend" / "app",
    REPO_ROOT / "ml" / "src",
]

# Patterns or paths to skip
SKIP_PATHS = [
    "node_modules",
    ".venv",
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".next",
    "dist",
    "build",
    "overclaim_scan.py",
    "overclaim_allowlist.json",
    # Skip compliance folder itself because it documents and audits these terms
    os.path.join("docs", "compliance"),
    "test_privacy_safety_suite.py",  # Contains negative-test regexes for banned words
]

# Targeted regex rules for risky terms
OVERCLAIM_RULES = [
    (r"\bGDPR\b", "GDPR (Unqualified legal compliance claim)"),
    (r"\bDPDP\b", "DPDP (Unqualified legal compliance claim)"),
    (r"\bHIPAA\b", "HIPAA (Unqualified legal compliance claim)"),
    (r"\bISO[-\s]?\d+\b", "ISO Certification (Unverified standard claim)"),
    (r"\bSOC[-\s]?2\b", "SOC-2 (Unverified certification claim)"),
    (r"\bcompliant\b", "compliant (Unqualified compliance assertion)"),
    (r"\bcertified\b", "certified (Unverified certification assertion)"),
    (r"\bbias[-\s]?free\b", "bias-free (Impossible statistical fairness claim)"),
    (r"\bunbiased\b", "unbiased (Impossible statistical fairness claim)"),
    (r"\bguaranteed\b", "guaranteed (Unqualified guarantee)"),
    (r"\b100%\b", "100% (Absolute percentage claim)"),
    (r"\banonymous\b", "anonymous (Misleading claim; data is pseudonymised)"),
    (r"\banonymised\b", "anonymised (Misleading claim; data is pseudonymised)"),
    (r"\banonymized\b", "anonymized (Misleading claim; data is pseudonymised)"),
    (r"\btrusted by\b", "trusted by (Unverified testimonial / customer claim)"),
]


def load_allowlist() -> Dict[str, List[Dict[str, str]]]:
    """Load approved exceptions and qualifications from JSON allowlist."""
    if not ALLOWLIST_PATH.exists():
        return {}
    try:
        with open(ALLOWLIST_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[WARN] Error reading allowlist: {e}")
        return {}


def is_allowed(file_rel: str, line_no: int, rule_name: str, allowlist: Dict[str, Any]) -> Tuple[bool, str]:
    """Check if a specific file, line, and rule violation is approved in the allowlist."""
    entries = allowlist.get(file_rel, [])
    for entry in entries:
        if entry.get("rule") == rule_name:
            # Check line match if specified, or whole-file match if line is 0 or wildcard
            entry_line = entry.get("line")
            if entry_line is None or entry_line == 0 or entry_line == line_no or abs(entry_line - line_no) <= 2:
                return True, entry.get("reason", "Approved exception")
    return False, ""


def scan_file(file_path: Path, allowlist: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Scan a single file against all overclaim rules."""
    hits = []
    file_rel = str(file_path.relative_to(REPO_ROOT)).replace("\\", "/")

    # Check if path should be skipped
    for skip in SKIP_PATHS:
        if skip.replace("\\", "/") in file_rel:
            return []

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
    except Exception as e:
        print(f"[WARN] Failed to read {file_rel}: {e}")
        return []

    for line_idx, line in enumerate(lines, start=1):
        line_clean = line.strip()
        if not line_clean:
            continue

        for pattern, rule_name in OVERCLAIM_RULES:
            match = re.search(pattern, line_clean, re.IGNORECASE)
            if match:
                allowed, reason = is_allowed(file_rel, line_idx, rule_name, allowlist)
                verdict = "OK" if allowed else "UNREVIEWED"
                hits.append({
                    "file": file_rel,
                    "line": line_idx,
                    "term": match.group(0),
                    "rule": rule_name,
                    "sentence": line_clean,
                    "verdict": verdict,
                    "reason": reason if allowed else "Needs qualification or removal",
                })
    return hits


def main() -> int:
    print("=" * 80)
    print("HONESTY & OVERCLAIM AUDIT SCAN")
    print(f"Repository Root: {REPO_ROOT}")
    print(f"Allowlist File : {ALLOWLIST_PATH}")
    print("=" * 80)

    allowlist = load_allowlist()
    all_hits: List[Dict[str, Any]] = []

    files_scanned = 0
    for target in SCAN_DIRS:
        if target.is_file():
            files_scanned += 1
            all_hits.extend(scan_file(target, allowlist))
        elif target.is_dir():
            for root, _, files in os.walk(target):
                for f in files:
                    ext = Path(f).suffix.lower()
                    if ext in SCAN_INCLUDE_EXTENSIONS:
                        p = Path(root) / f
                        files_scanned += 1
                        all_hits.extend(scan_file(p, allowlist))

    unreviewed = [h for h in all_hits if h["verdict"] != "OK"]

    print(f"Scanned {files_scanned} files across repository.")
    print(f"Total potential trigger hits : {len(all_hits)}")
    print(f"Approved / Qualified hits    : {len(all_hits) - len(unreviewed)}")
    print(f"Unreviewed / Actionable hits : {len(unreviewed)}")
    print("-" * 80)

    if unreviewed:
        print("ACTIONABLE HITS FOUND (Must be qualified, removed, or added to allowlist with justification):\n")
        for h in unreviewed:
            print(f"  [{h['rule']}]")
            print(f"  File: {h['file']}:{h['line']}")
            print(f"  Snippet: {h['sentence']}")
            print(f"  Verdict: {h['verdict']} - {h['reason']}")
            print()
        print("=" * 80)
        print("RESULT: FAILED (Unreviewed overclaims detected)")
        return 1

    print("RESULT: PASSED (All hits are documented, qualified, and approved)")
    print("=" * 80)
    return 0


if __name__ == "__main__":
    sys.exit(main())

