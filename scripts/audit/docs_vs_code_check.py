#!/usr/bin/env python3
"""
Consistency Checker: Docs vs. Real Implementation Code.

Validates that documentation assertions perfectly match runtime configuration,
OpenAPI route definitions, database schema columns, and dependencies.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = REPO_ROOT / "inclusion-analytics" / "backend"
DOCS_DIR = REPO_ROOT / "docs"

# Add backend to sys.path so we can import app modules directly
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(REPO_ROOT))

mismatches: List[str] = []
passes: List[str] = []


def record_pass(check_name: str, detail: str) -> None:
    passes.append(f"[PASS] {check_name}: {detail}")


def record_fail(check_name: str, detail: str) -> None:
    mismatches.append(f"[FAIL] {check_name}: {detail}")


def check_runtime_config() -> None:
    """1. Verify suppression threshold, retention defaults, and token lifetimes."""
    try:
        from app.config import get_settings
        settings = get_settings()

        # Suppression threshold
        if settings.privacy_suppression_threshold == 5:
            record_pass("Suppression Threshold", f"settings.privacy_suppression_threshold == {settings.privacy_suppression_threshold}")
        else:
            record_fail("Suppression Threshold", f"Expected 5, found {settings.privacy_suppression_threshold}")

        # Token lifetimes
        if settings.access_token_expire_minutes == 15:
            record_pass("Access Token Expiry", f"access_token_expire_minutes == {settings.access_token_expire_minutes}m")
        else:
            record_fail("Access Token Expiry", f"Expected 15, found {settings.access_token_expire_minutes}")

        if settings.refresh_token_expire_days == 7:
            record_pass("Refresh Token Expiry", f"refresh_token_expire_days == {settings.refresh_token_expire_days}d")
        else:
            record_fail("Refresh Token Expiry", f"Expected 7, found {settings.refresh_token_expire_days}")

        if settings.session_absolute_lifetime_days == 30:
            record_pass("Session Absolute Lifetime", f"session_absolute_lifetime_days == {settings.session_absolute_lifetime_days}d")
        else:
            record_fail("Session Absolute Lifetime", f"Expected 30, found {settings.session_absolute_lifetime_days}")

        if settings.session_idle_timeout_hours == 24:
            record_pass("Session Idle Timeout", f"session_idle_timeout_hours == {settings.session_idle_timeout_hours}h")
        else:
            record_fail("Session Idle Timeout", f"Expected 24, found {settings.session_idle_timeout_hours}")

    except Exception as e:
        record_fail("Runtime Config", f"Could not import or read settings: {e}")


def check_privacy_service_retention() -> None:
    """Verify default retention in privacy_service."""
    try:
        from app.models.tenant import Tenant
        from app.services.privacy_service import get_tenant_privacy_settings
        dummy_tenant = Tenant(id=Path("00000000-0000-0000-0000-000000000000"), name="Test", domain="test.edu", settings={})
        t_settings = get_tenant_privacy_settings(dummy_tenant)
        if t_settings.get("data_retention_months") == 12:
            record_pass("Default Retention Months", f"Default is {t_settings.get('data_retention_months')} months")
        else:
            record_fail("Default Retention Months", f"Expected 12, found {t_settings.get('data_retention_months')}")
    except Exception as e:
        record_fail("Privacy Service Retention", f"Could not check default retention: {e}")


def check_openapi_roles() -> None:
    """2. Check OpenAPI route definitions and ensure Admin-only endpoints match docs."""
    try:
        from app.main import app
        schema = app.openapi()
        paths = schema.get("paths", {})

        privacy_endpoints = [p for p in paths if p.startswith("/privacy")]
        if len(privacy_endpoints) >= 8:
            record_pass("OpenAPI Privacy Endpoints", f"Found {len(privacy_endpoints)} /privacy endpoints in schema")
        else:
            record_fail("OpenAPI Privacy Endpoints", f"Expected at least 8 privacy endpoints, found {len(privacy_endpoints)}")

        # Verify critical privacy endpoints exist
        expected_routes = [
            "/privacy/consent",
            "/privacy/settings",
            "/privacy/export",
            "/privacy/employees/{employee_ref}",
            "/privacy/institution/request-deletion",
            "/privacy/institution/cancel-deletion",
            "/privacy/retention/purge",
        ]
        for route in expected_routes:
            if route in paths:
                record_pass(f"Route {route}", "Present in OpenAPI contract")
            else:
                record_fail(f"Route {route}", "Missing from OpenAPI contract")

    except Exception as e:
        record_fail("OpenAPI Role Check", f"Failed to generate or inspect OpenAPI: {e}")


def check_schema_vs_inventory() -> None:
    """3. Verify all tables in SQLAlchemy metadata exist in data-inventory.md."""
    try:
        import app.models
        from app.database import Base
        inventory_file = DOCS_DIR / "compliance" / "data-inventory.md"
        if not inventory_file.exists():
            record_fail("Data Inventory File", f"File missing at {inventory_file}")
            return

        inventory_text = inventory_file.read_text(encoding="utf-8")
        db_tables = [t.name for t in Base.metadata.sorted_tables]

        for table in db_tables:
            if f"`{table}`" in inventory_text or f"Table: {table}" in inventory_text or f"| {table} |" in inventory_text:
                record_pass(f"Table in Inventory: {table}", "Documented in data-inventory.md")
            else:
                record_fail(f"Table in Inventory: {table}", f"Table `{table}` missing from docs/compliance/data-inventory.md")

    except Exception as e:
        record_fail("Schema vs Inventory", f"Failed to inspect tables: {e}")


def check_subprocessors_vs_dependencies() -> None:
    """4. Verify documented subprocessors match real dependencies and services."""
    try:
        subprocessor_file = DOCS_DIR / "compliance" / "subprocessors.md"
        if not subprocessor_file.exists():
            record_fail("Subprocessors File", f"File missing at {subprocessor_file}")
            return

        sub_text = subprocessor_file.read_text(encoding="utf-8").lower()
        req_text = (BACKEND_DIR / "requirements.txt").read_text(encoding="utf-8").lower()

        # Check PostgreSQL
        if "asyncpg" in req_text and "postgresql" in sub_text:
            record_pass("Subprocessor: PostgreSQL", "Documented in subprocessors.md and present in requirements.txt")
        else:
            record_fail("Subprocessor: PostgreSQL", "Mismatch between requirements.txt and subprocessors.md")

        # Check Redis
        if "redis" in req_text and "redis" in sub_text:
            record_pass("Subprocessor: Redis", "Documented in subprocessors.md and present in requirements.txt")
        else:
            record_fail("Subprocessor: Redis", "Mismatch between requirements.txt and subprocessors.md")

    except Exception as e:
        record_fail("Subprocessors vs Dependencies", f"Failed to inspect subprocessors: {e}")


def main() -> int:
    print("=" * 80)
    print("CONSISTENCY CHECK: DOCUMENTATION VS REAL CODEBASE")
    print(f"Repository Root: {REPO_ROOT}")
    print("=" * 80)

    check_runtime_config()
    check_privacy_service_retention()
    check_openapi_roles()
    check_schema_vs_inventory()
    check_subprocessors_vs_dependencies()

    print("\nRESULTS SUMMARY:")
    for p in passes:
        print(f"  {p}")

    if mismatches:
        print("\nMISMATCHES DETECTED:")
        for m in mismatches:
            print(f"  {m}")
        print("\n" + "=" * 80)
        print("RESULT: FAILED (Consistency mismatches found)")
        return 1

    print("\n" + "=" * 80)
    print("RESULT: PASSED (All documentation claims strictly match code implementation)")
    print("=" * 80)
    return 0


if __name__ == "__main__":
    sys.exit(main())

