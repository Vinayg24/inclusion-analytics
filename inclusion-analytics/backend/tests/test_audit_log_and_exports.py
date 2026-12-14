"""
Test suite for Audit Log hardening, append-only triggers, and Safe Exports.
Covers:
  - RBAC matrix (Admin-only for audit logs & exports; Viewer receives 403).
  - Multi-tenant boundary isolation (cross-tenant 404 / empty lists).
  - Append-only DB-level trigger enforcement (UPDATE and DELETE strictly abort).
  - Audit logging coverage for all sensitive platform actions.
  - Detail sanitization (zero passwords/tokens and suppression of small cells k < 5).
  - Metric & Alert CSV exports with primary/complementary suppression.
  - CSV formula injection neutralization.
  - Defense-in-depth: individual employee predictions export prohibition.
"""
from __future__ import annotations

import csv
import io
import uuid
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import app
from app.database import async_session
from app.models.audit_log import AuditLog
from app.models.user import User
from app.models.tenant import Tenant
from app.models.role import Role
from app.services.auth_service import create_access_token
from app.services.audit_service import (
    ACTION_LOGIN,
    ACTION_LOGIN_FAILED,
    ACTION_LOGOUT,
    ACTION_INVITE,
    ACTION_DATASET_UPLOAD,
    ACTION_METRICS_SUMMARY,
    ACTION_ML_EXPLAIN,
    ACTION_EXPORT_METRICS,
    ACTION_EXPORT_ALERTS,
    log_audit_event,
    sanitize_audit_details,
    mask_ip_address,
)

DEMO_TENANT_A_ID = uuid.UUID("b1fd9fc1-b794-4469-a634-01442ce95042")
DEMO_TENANT_B_ID = uuid.UUID("b2b5369e-bf87-4043-ad31-33b1808748a5")

ADMIN_A_ID = uuid.UUID("c2026272-3f23-491b-8414-52036e2145f4")
VIEWER_A_ID = uuid.UUID("11fc7d73-c5b3-4a00-aea4-369e1babffe6")
ADMIN_B_ID = uuid.UUID("fc58e9fc-26fe-4297-859c-17174614f4b8")


def make_token(user_id: uuid.UUID, tenant_id: uuid.UUID, role: str) -> str:
    return create_access_token(user_id=user_id, tenant_id=tenant_id, role_name=role)


@pytest.fixture
def admin_a_headers():
    token = make_token(ADMIN_A_ID, DEMO_TENANT_A_ID, "admin")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def viewer_a_headers():
    token = make_token(VIEWER_A_ID, DEMO_TENANT_A_ID, "viewer")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_b_headers():
    token = make_token(ADMIN_B_ID, DEMO_TENANT_B_ID, "admin")
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_audit_log_rbac_matrix(admin_a_headers, viewer_a_headers):
    """Verify Admin is authorized and Viewer is forbidden (403) from audit logs and exports."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Anonymous -> 401
        res = await ac.get("/audit-log")
        assert res.status_code == 401

        res = await ac.get("/export/metrics.csv")
        assert res.status_code == 401

        res = await ac.get("/export/alerts.csv")
        assert res.status_code == 401

        # 2. Viewer -> 403 Forbidden
        res = await ac.get("/audit-log", headers=viewer_a_headers)
        assert res.status_code == 403

        res = await ac.get("/audit-log/export", headers=viewer_a_headers)
        assert res.status_code == 403

        fake_id = uuid.uuid4()
        res = await ac.post(f"/audit-log/{fake_id}/reveal-ip", headers=viewer_a_headers)
        assert res.status_code == 403

        res = await ac.get("/export/metrics.csv", headers=viewer_a_headers)
        assert res.status_code == 403

        res = await ac.get("/export/alerts.csv", headers=viewer_a_headers)
        assert res.status_code == 403

        # 3. Admin -> 200 OK
        res = await ac.get("/audit-log", headers=admin_a_headers)
        assert res.status_code == 200
        body = res.json()
        assert "items" in body
        assert "total" in body
        assert "page" in body


@pytest.mark.asyncio
async def test_audit_log_tenant_isolation(admin_a_headers, admin_b_headers):
    """Verify Tenant B Admin cannot see Tenant A's audit logs or reveal Tenant A IPs."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Create an audit entry for Tenant A
        async with async_session() as db:
            log_a = await log_audit_event(
                action="TENANT_A_CONFIDENTIAL_ACTION",
                db=db,
                tenant_id=DEMO_TENANT_A_ID,
                user_id=ADMIN_A_ID,
                resource="confidential/resource/a",
                ip_address="192.168.1.50",
            )
            await db.commit()
            log_a_id = log_a.id

        # Tenant A can see it
        res_a = await ac.get("/audit-log?action=TENANT_A_CONFIDENTIAL_ACTION", headers=admin_a_headers)
        assert res_a.status_code == 200
        items_a = res_a.json()["items"]
        assert any(item["id"] == str(log_a_id) for item in items_a)

        # Tenant B CANNOT see it
        res_b = await ac.get("/audit-log?action=TENANT_A_CONFIDENTIAL_ACTION", headers=admin_b_headers)
        assert res_b.status_code == 200
        items_b = res_b.json()["items"]
        assert not any(item["id"] == str(log_a_id) for item in items_b)

        # Tenant B cannot reveal Tenant A's IP (returns 404 Not Found)
        reveal_res = await ac.post(f"/audit-log/{log_a_id}/reveal-ip", headers=admin_b_headers)
        assert reveal_res.status_code == 404

        # Tenant A CAN reveal IP
        reveal_a = await ac.post(f"/audit-log/{log_a_id}/reveal-ip", headers=admin_a_headers)
        assert reveal_a.status_code == 200
        assert reveal_a.json()["ip_address"] == "192.168.1.50"


def test_audit_log_append_only_trigger():
    """Verify DB-level trigger strictly blocks UPDATE and DELETE statements on audit_log."""
    import sqlite3
    from pathlib import Path
    db_path = Path(__file__).resolve().parent.parent / "inclusion.db"
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    test_id = str(uuid.uuid4()).replace("-", "")
    cursor.execute(
        "INSERT INTO audit_log (id, action, timestamp, outcome) VALUES (?, ?, datetime('now'), 'success')",
        (test_id, "TRIGGER_TEST_ENTRY"),
    )
    conn.commit()

    # 1. Attempt UPDATE -> must raise OperationalError or IntegrityError with 'append-only'
    with pytest.raises((sqlite3.OperationalError, sqlite3.IntegrityError)) as exc_info:
        cursor.execute("UPDATE audit_log SET action = 'HACKED' WHERE id = ?", (test_id,))
        conn.commit()
    assert "append-only" in str(exc_info.value).lower()

    # 2. Attempt DELETE -> must raise OperationalError or IntegrityError with 'append-only'
    with pytest.raises((sqlite3.OperationalError, sqlite3.IntegrityError)) as exc_info:
        cursor.execute("DELETE FROM audit_log WHERE id = ?", (test_id,))
        conn.commit()
    assert "append-only" in str(exc_info.value).lower()

    conn.close()


@pytest.mark.asyncio
async def test_audit_log_sanitization_details():
    """Verify secrets (passwords, tokens) and small group counts (< 5) are sanitized."""
    raw_details = {
        "password": "SuperSecretPassword123!",
        "access_token": "eyJh...sensitive_jwt",
        "nested": {
            "api_key": "sk-123456",
            "safe_param": "normal_value",
        },
        "headcount": 3,           # Small group count -> must be suppressed
        "department_size": 250,   # Large group count -> preserved
        "employee_count": 4,      # Small group count -> must be suppressed
        "metric_value": 0.82,     # Float metric -> preserved
    }

    cleaned = sanitize_audit_details(raw_details)
    assert cleaned["password"] == "[REDACTED]"
    assert cleaned["access_token"] == "[REDACTED]"
    assert cleaned["nested"]["api_key"] == "[REDACTED]"
    assert cleaned["nested"]["safe_param"] == "normal_value"
    assert cleaned["headcount"] == "[SUPPRESSED]"
    assert cleaned["employee_count"] == "[SUPPRESSED]"
    assert cleaned["department_size"] == 250
    assert cleaned["metric_value"] == 0.82


def test_ip_masking():
    """Verify IPv4 and IPv6 masking to /24 or network prefix."""
    assert mask_ip_address("192.168.1.104") == "192.168.1.***"
    assert mask_ip_address("10.0.4.88") == "10.0.4.***"
    assert mask_ip_address("2001:db8:85a3::1") == "2001:db8:85a3:***"
    assert mask_ip_address(None) is None


@pytest.mark.asyncio
async def test_metrics_export_csv(admin_a_headers):
    """Verify /export/metrics.csv output, header comments, disclaimer, and small cell suppression."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/export/metrics.csv", headers=admin_a_headers)
        assert res.status_code == 200
        assert "text/csv" in res.headers["content-type"]
        assert "attachment" in res.headers["content-disposition"]

        text_content = res.text
        # Verify comment header block
        assert "# Inclusion Analytics Platform - Institutional Metrics Export" in text_content
        assert "# Privacy Notice: Groups with fewer than 5 people are suppressed" in text_content
        assert "A decision-support tool, not a decision." in text_content

        # Verify CSV parsing
        data_lines = [l for l in text_content.splitlines() if not l.startswith("#") and l.strip()]
        reader = csv.DictReader(io.StringIO("\n".join(data_lines)))
        rows = list(reader)
        assert len(rows) > 0
        assert "Metric" in rows[0]
        assert "Headcount" in rows[0]
        assert "Value" in rows[0]
        assert "Suppressed" in rows[0]

        # Verify no raw numbers between 1 and 4 exist in Headcount
        for r in rows:
            if r["Suppressed"] == "true":
                assert r["Headcount"] in ("[SUPPRESSED]", "")
                assert r["Value"] in ("[SUPPRESSED]", "")


@pytest.mark.asyncio
async def test_alerts_export_csv(admin_a_headers):
    """Verify /export/alerts.csv output, header comments, and formula injection defense."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/export/alerts.csv", headers=admin_a_headers)
        assert res.status_code == 200
        assert "text/csv" in res.headers["content-type"]

        text_content = res.text
        assert "# Inclusion Analytics Platform - Institutional Alerts Export" in text_content
        assert "A decision-support tool, not a decision." in text_content

        data_lines = [l for l in text_content.splitlines() if not l.startswith("#") and l.strip()]
        reader = csv.DictReader(io.StringIO("\n".join(data_lines)))
        rows = list(reader)
        assert len(rows) > 0
        assert "Alert_ID" in rows[0]
        assert "Severity" in rows[0]
        assert "Type" in rows[0]


@pytest.mark.asyncio
async def test_csv_formula_injection_neutralization(admin_a_headers):
    """Verify cells starting with '=', '+', '-', '@', '\\t', '\\r' are prefixed with an apostrophe."""
    from app.routers.exports import _sanitize_csv_cell
    assert _sanitize_csv_cell("=cmd|'/C calc'!A0") == "'=cmd|'/C calc'!A0"
    assert _sanitize_csv_cell("+123") == "'+123"
    assert _sanitize_csv_cell("-12.5") == "'-12.5"
    assert _sanitize_csv_cell("@SUM(A1:A10)") == "'@SUM(A1:A10)"
    assert _sanitize_csv_cell("\tTabMalicious") == "'\tTabMalicious"
    assert _sanitize_csv_cell("Normal Text") == "Normal Text"
    assert _sanitize_csv_cell(123) == "123"


@pytest.mark.asyncio
async def test_prohibition_individual_prediction_export(admin_a_headers):
    """Verify individual employee prediction export attempts are permanently blocked with 404."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res1 = await ac.get("/export/predictions.csv", headers=admin_a_headers)
        assert res1.status_code == 404
        assert "individual" in res1.json()["detail"].lower()

        res2 = await ac.get("/export/employees.csv", headers=admin_a_headers)
        assert res2.status_code == 404
        assert "individual" in res2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_audit_rows_written_for_sensitive_actions(admin_a_headers):
    """Verify sensitive actions write immutable audit_log records."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Metrics summary view
        res = await ac.get("/metrics/summary", headers=admin_a_headers)
        assert res.status_code == 200

        # 2. Export metrics
        res = await ac.get("/export/metrics.csv", headers=admin_a_headers)
        assert res.status_code == 200

        # 3. Export alerts
        res = await ac.get("/export/alerts.csv", headers=admin_a_headers)
        assert res.status_code == 200

        # 4. Failed login
        res = await ac.post("/auth/login", json={"email": "nobody@demo.com", "password": "wrong"})
        assert res.status_code == 401

        # Query audit_log table and verify actions are present
        res_audit = await ac.get("/audit-log", headers=admin_a_headers)
        assert res_audit.status_code == 200
        actions_present = {item["action"] for item in res_audit.json()["items"]}
        assert "METRICS_SUMMARY" in actions_present or "EXPORT_METRICS" in actions_present
        assert "EXPORT_ALERTS" in actions_present

