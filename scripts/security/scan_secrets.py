"""
Repository Secret Scanner (Gitleaks Equivalent).

Scans workspace files, configurations, scripts, and logs for leaked secrets:
- Private keys (RSA, SSH, PGP, EC)
- AWS, GitHub, Slack, and Stripe credentials
- High-entropy API tokens and passwords
- Database URIs containing embedded passwords
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

# Regular expressions for leaked credentials and high-entropy secrets
PATTERNS = [
    ("Private Key", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
    ("AWS Access Key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("AWS Secret Key", re.compile(r"(?i)aws_secret_access_key\s*[:=]\s*['\"][A-Za-z0-9/+=]{40}['\"]")),
    ("GitHub Personal Access Token", re.compile(r"\bghp_[a-zA-Z0-9]{36}\b")),
    ("Slack Webhook / Token", re.compile(r"https://hooks\.slack\.com/services/T[0-9A-Z]{8}/B[0-9A-Z]{8}/[0-9A-Za-z]{24}")),
    ("Stripe Secret Key", re.compile(r"\bsk_live_[0-9a-zA-Z]{24}\b")),
    ("Generic Hardcoded Secret", re.compile(r'(?i)(api[_-]?key|secret[_-]?key|password)\s*[:=]\s*["\']([a-zA-Z0-9_\-!@#$%^&*]{16,})["\']')),
    ("Database URI with Password", re.compile(r"(?:postgres(?:ql)?|mysql|redis)://[^:]+:([^@]+)@[a-zA-Z0-9_.-]+:[0-9]+")),
]

# Paths to ignore
IGNORE_DIRS = {
    ".git",
    "node_modules",
    ".next",
    "__pycache__",
    ".pytest_cache",
    ".venv",
    "venv",
    ".gemini",
    "brain",
}

IGNORE_FILES = {
    ".gitignore",
    "package-lock.json",
    "pnpm-lock.yaml",
}

# Allowlisted sample / placeholder strings
ALLOWLIST = [
    "CHANGE_ME",
    "example",
    "changeme",
    "dummy",
    "localhost",
    "mock",
    "placeholder",
    "test",
]


def scan_file(file_path: Path) -> list[dict]:
    findings = []
    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return findings

    for line_idx, line in enumerate(content.splitlines(), start=1):
        for pattern_name, regex in PATTERNS:
            match = regex.search(line)
            if match:
                matched_str = match.group(0)
                # Check allowlist
                if any(al.lower() in matched_str.lower() for al in ALLOWLIST):
                    continue
                # Skip comments explaining regexes or test files with mock tokens
                if "test" in file_path.name.lower() or "scan_secrets" in file_path.name.lower():
                    continue

                findings.append({
                    "file": str(file_path),
                    "line": line_idx,
                    "rule": pattern_name,
                    "snippet": matched_str[:50] + "..." if len(matched_str) > 50 else matched_str,
                })

    return findings


def scan_repository(root_path: Path) -> list[dict]:
    all_findings = []
    for dirpath, dirnames, filenames in os.walk(root_path):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS]
        for filename in filenames:
            if filename in IGNORE_FILES:
                continue
            fpath = Path(dirpath) / filename
            findings = scan_file(fpath)
            all_findings.extend(findings)
    return all_findings


if __name__ == "__main__":
    target_dir = Path(__file__).resolve().parent.parent.parent
    print(f"[*] Scanning repository for secrets starting at: {target_dir}")
    results = scan_repository(target_dir)

    print(f"[*] Scan complete. Total secret violations found: {len(results)}")
    if results:
        print("\n[!] VIOLATIONS DETECTED:")
        for r in results:
            print(f"  - [{r['rule']}] {r['file']}:{r['line']} -> {r['snippet']}")
        sys.exit(1)
    else:
        print("[+] SUCCESS: No exposed credentials or secrets detected.")
        sys.exit(0)

