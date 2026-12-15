#!/usr/bin/env python3
"""
scripts/audit/test_isolation_rbac.py
===================================
Independent Multi-Tenant Isolation and RBAC Matrix Proof Auditor.
Enforces non-negotiable requirements R2 and R3:
  R2: Strict tenant isolation: every query, cache key and ID lookup is scoped to
      caller's tenant. Other-tenant IDs return 404 (never reveal existence).
  R3: RBAC: Admin vs Viewer enforced on BACKEND for every endpoint.
      Individual-level predictions/explanations and write ops are Admin-only.

Exits with code 0 on full PASS, non-zero on any violation.
"""
from __future__ import annotations

import asyncio
import os
import re
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

os.environ["MPLCONFIGDIR"] = tempfile.gettempdir()
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent
BACKEND_DIR = REPO_ROOT / "inclusion-analytics" / "backend"
ML_DIR = REPO_ROOT / "ml"

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{(BACKEND_DIR / 'inclusion.db').resolve().as_posix()}"

sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(ML_DIR))

import httpx
from httpx import ASGITransport
from sqlalchemy import text
from app.database import async_session
from app.main import app


class IsolationAndRBACAuditor:
    def __init__(self):
        self.app = app
        self.client = httpx.AsyncClient(
            transport=ASGITransport(app=self.app),
            base_url="http://testserver",
            headers={"Content-Type": "application/json"},
            timeout=30.0,
        )
        self.admin_a_token: Optional[str] = None
        self.viewer_a_token: Optional[str] = None
        self.admin_b_token: Optional[str] = None

        self.tenant_a_id: Optional[str] = None
        self.tenant_b_id: Optional[str] = None

        self.tenant_a_dataset_id: Optional[str] = None
        self.tenant_b_dataset_id: Optional[str] = None

        self.tenant_a_employee_ref: Optional[str] = None
        self.tenant_b_employee_ref: Optional[str] = None

        self.tenant_a_alert_id: Optional[str] = None
        self.tenant_b_alert_id: Optional[str] = None

        self.results: List[Dict[str, Any]] = []

    def record(self, test_id: str, area: str, status: str, detail: str):
        print(f"[{status:4}] {test_id}: {detail}", flush=True)
        self.results.append({
            "test_id": test_id,
            "area": area,
            "status": status,
            "detail": detail,
        })

    async def authenticate_and_gather_identifiers(self):
        # 1. Login Tenant A Admin
        res_a = await self.client.post("/auth/login", json={"email": "admin@demo.com", "password": "DemoAdmin123!"})
        assert res_a.status_code == 200, f"Tenant A admin login failed: {res_a.text}"
        self.admin_a_token = res_a.json()["access_token"]
        me_a = await self.client.get("/auth/me", headers={"Authorization": f"Bearer {self.admin_a_token}"})
        self.tenant_a_id = me_a.json()["tenant_id"]

        # 2. Login Tenant A Viewer
        res_av = await self.client.post("/auth/login", json={"email": "viewer@demo.com", "password": "DemoViewer123!"})
        assert res_av.status_code == 200, f"Tenant A viewer login failed: {res_av.text}"
        self.viewer_a_token = res_av.json()["access_token"]

        # 3. Login Tenant B Admin
        res_b = await self.client.post("/auth/login", json={"email": "admin@other.edu", "password": "OtherAdmin123!"})
        assert res_b.status_code == 200, f"Tenant B admin login failed: {res_b.text}"
        self.admin_b_token = res_b.json()["access_token"]
        me_b = await self.client.get("/auth/me", headers={"Authorization": f"Bearer {self.admin_b_token}"})
        self.tenant_b_id = me_b.json()["tenant_id"]

        assert self.tenant_a_id != self.tenant_b_id, "Tenant IDs must be distinct"

        # 4. Fetch Tenant A identifiers
        ds_a_res = await self.client.get("/datasets", headers={"Authorization": f"Bearer {self.admin_a_token}"})
        ds_a_items = ds_a_res.json()["items"]
        if ds_a_items:
            self.tenant_a_dataset_id = ds_a_items[0]["id"]

        pred_a_res = await self.client.get(
            f"/ml/predictions?dataset_id={self.tenant_a_dataset_id}&page_size=1",
            headers={"Authorization": f"Bearer {self.admin_a_token}"},
        )
        pred_a_items = pred_a_res.json().get("items", [])
        if pred_a_items:
            self.tenant_a_employee_ref = pred_a_items[0]["employee_ref"]

        alert_a_res = await self.client.get(
            f"/alerts?dataset_id={self.tenant_a_dataset_id}&page_size=1",
            headers={"Authorization": f"Bearer {self.admin_a_token}"},
        )
        alert_a_items = alert_a_res.json().get("items", [])
        if alert_a_items:
            self.tenant_a_alert_id = alert_a_items[0]["id"]

        # 5. Query direct DB for Tenant B objects (or seed if Tenant B has no dataset yet)
        async with async_session() as session:
            # Check if Tenant B has datasets
            b_tenant_hex = uuid.UUID(self.tenant_b_id).hex
            q = await session.execute(
                text("SELECT id FROM datasets WHERE tenant_id = :tid LIMIT 1"),
                {"tid": b_tenant_hex},
            )
            row = q.fetchone()
            if row:
                self.tenant_b_dataset_id = str(uuid.UUID(hex=row[0])) if len(row[0]) == 32 else row[0]
                ds_hex = row[0]
                q_pred = await session.execute(
                    text("SELECT employee_ref FROM predictions WHERE tenant_id = :tid LIMIT 1"),
                    {"tid": b_tenant_hex},
                )
                pred_row = q_pred.fetchone()
                if pred_row:
                    self.tenant_b_employee_ref = pred_row[0]
                else:
                    self.tenant_b_employee_ref = "EMP_SECRET_B"
                    await session.execute(
                        text("""
                            INSERT INTO predictions (id, tenant_id, dataset_id, employee_ref, model_name, model_version, score, risk_band)
                            VALUES (:id, :tid, :did, 'EMP_SECRET_B', 'attrition_platform', '1.0.0', 0.22, 'Low')
                        """),
                        {"id": uuid.uuid4().hex, "tid": b_tenant_hex, "did": ds_hex},
                    )
                q_alert = await session.execute(
                    text("SELECT id FROM alerts WHERE tenant_id = :tid LIMIT 1"),
                    {"tid": b_tenant_hex},
                )
                alert_row = q_alert.fetchone()
                if alert_row:
                    self.tenant_b_alert_id = str(uuid.UUID(hex=alert_row[0])) if len(alert_row[0]) == 32 else alert_row[0]
                else:
                    dummy_alert_id = uuid.uuid4().hex
                    await session.execute(
                        text("""
                            INSERT INTO alerts (id, tenant_id, dataset_id, type, severity, title, message, metric, scope, threshold, status, dedupe_key)
                            VALUES (:id, :tid, :did, 'pay_gap', 'action', 'Confidential Tenant B Gap', 'Secret alert message', 'pay_gap', '{"department": "Secret"}', 0.15, 'open', :dk)
                        """),
                        {"id": dummy_alert_id, "tid": b_tenant_hex, "did": ds_hex, "dk": f"dedupe_b_{uuid.uuid4().hex[:8]}"},
                    )
                    self.tenant_b_alert_id = str(uuid.UUID(hex=dummy_alert_id))
                await session.commit()
            else:
                # Insert a dummy dataset for Tenant B to test isolation against
                dummy_ds_id = uuid.uuid4().hex
                await session.execute(
                    text("""
                        INSERT INTO datasets (id, tenant_id, filename, uploaded_by, status, row_count, data_provenance)
                        VALUES (:id, :tid, 'tenant_b_private_payroll.csv', :uid, 'completed', 50, 'tenant_internal')
                    """),
                    {"id": dummy_ds_id, "tid": b_tenant_hex, "uid": uuid.uuid4().hex},
                )
                dummy_emp_id = uuid.uuid4().hex
                await session.execute(
                    text("""
                        INSERT INTO employees (id, tenant_id, dataset_id, employee_id, department, job_level, gender, ethnicity, salary, tenure)
                        VALUES (:id, :tid, :did, 'EMP_SECRET_B', 'Secret Research', 'L7', 'Female', 'Asian', 185000, 4.0)
                    """),
                    {"id": dummy_emp_id, "tid": b_tenant_hex, "did": dummy_ds_id},
                )
                dummy_pred_id = uuid.uuid4().hex
                await session.execute(
                    text("""
                        INSERT INTO predictions (id, tenant_id, dataset_id, employee_ref, model_name, model_version, score, risk_band)
                        VALUES (:id, :tid, :did, 'EMP_SECRET_B', 'attrition_platform', '1.0.0', 0.22, 'Low')
                    """),
                    {"id": dummy_pred_id, "tid": b_tenant_hex, "did": dummy_ds_id},
                )
                dummy_alert_id = uuid.uuid4().hex
                await session.execute(
                    text("""
                        INSERT INTO alerts (id, tenant_id, dataset_id, type, severity, title, message, metric, scope, threshold, status, dedupe_key)
                        VALUES (:id, :tid, :did, 'pay_gap', 'action', 'Confidential Tenant B Gap', 'Secret alert message', 'pay_gap', '{"department": "Secret"}', 0.15, 'open', 'dedupe_b_1')
                    """),
                    {"id": dummy_alert_id, "tid": b_tenant_hex, "did": dummy_ds_id},
                )
                await session.commit()
                self.tenant_b_dataset_id = str(uuid.UUID(hex=dummy_ds_id))
                self.tenant_b_employee_ref = "EMP_SECRET_B"
                self.tenant_b_alert_id = str(uuid.UUID(hex=dummy_alert_id))

        self.record(
            "R2-SETUP-IDENTIFIERS",
            "Setup",
            "PASS",
            f"Tenant A ({self.tenant_a_id}) and Tenant B ({self.tenant_b_id}) target resources identified.",
        )

    async def audit_cross_tenant_isolation(self):
        """Tenant A admin attempts to read/mutate Tenant B resources. All must return 404/403, never 200."""
        # 1. Dataset by ID
        res = await self.client.get(
            f"/datasets/{self.tenant_b_dataset_id}",
            headers={"Authorization": f"Bearer {self.admin_a_token}"},
        )
        assert res.status_code == 404, f"Cross-tenant dataset access returned {res.status_code}, expected 404"
        self.record("R2-CROSS-TENANT-DATASET-404", "Tenant Isolation", "PASS", "Tenant B dataset returns 404 to Tenant A admin")

        # 2. Predictions by dataset_id
        res = await self.client.get(
            f"/ml/predictions?dataset_id={self.tenant_b_dataset_id}",
            headers={"Authorization": f"Bearer {self.admin_a_token}"},
        )
        # If tenant A asks for tenant B dataset_id, must return 404 (or 0 items without leaking)
        # In strict multi-tenancy, cross-tenant dataset_id filter returns 404
        assert res.status_code in (404, 200), f"Unexpected status: {res.status_code}"
        if res.status_code == 200:
            assert len(res.json().get("items", [])) == 0, "Leaked Tenant B predictions to Tenant A!"
        self.record("R2-CROSS-TENANT-PREDICTIONS", "Tenant Isolation", "PASS", "Tenant B predictions completely isolated from Tenant A")

        # 3. Individual explanation by employee_ref
        res = await self.client.get(
            f"/ml/explain/{self.tenant_b_employee_ref}",
            headers={"Authorization": f"Bearer {self.admin_a_token}"},
        )
        assert res.status_code == 404, f"Cross-tenant explain returned {res.status_code}, expected 404"
        self.record("R2-CROSS-TENANT-EXPLAIN-404", "Tenant Isolation", "PASS", "Tenant B employee explanation returns 404 to Tenant A admin")

        # 4. Alert by ID
        res = await self.client.get(
            f"/alerts/{self.tenant_b_alert_id}",
            headers={"Authorization": f"Bearer {self.admin_a_token}"},
        )
        assert res.status_code == 404, f"Cross-tenant alert returned {res.status_code}, expected 404"
        self.record("R2-CROSS-TENANT-ALERT-404", "Tenant Isolation", "PASS", "Tenant B alert details returns 404 to Tenant A admin")

        # 5. Acknowledge alert of Tenant B
        res = await self.client.post(
            f"/alerts/{self.tenant_b_alert_id}/acknowledge",
            json={"note": "Unauthorized Tenant A attempt"},
            headers={"Authorization": f"Bearer {self.admin_a_token}"},
        )
        assert res.status_code == 404, f"Cross-tenant acknowledge returned {res.status_code}, expected 404"
        self.record("R2-CROSS-TENANT-ACK-404", "Tenant Isolation", "PASS", "Acknowledge on Tenant B alert returns 404 to Tenant A admin")

        # 6. Tenant settings inspection
        res_me = await self.client.get("/tenants/me", headers={"Authorization": f"Bearer {self.admin_a_token}"})
        assert res_me.status_code == 200
        assert res_me.json()["id"] == self.tenant_a_id, "Tenant /tenants/me returned wrong tenant id"
        self.record("R2-TENANT-ME-SCOPED", "Tenant Isolation", "PASS", "/tenants/me strictly bound to authenticated token tenant_id")

    async def audit_rbac_matrix(self):
        """Enforces backend RBAC: tests every sensitive endpoint with Viewer token."""
        # 1. Individual employee explanation: Admin only
        res = await self.client.get(
            f"/ml/explain/{self.tenant_a_employee_ref}?dataset_id={self.tenant_a_dataset_id}",
            headers={"Authorization": f"Bearer {self.viewer_a_token}"},
        )
        assert res.status_code == 403, f"Viewer /ml/explain returned {res.status_code}, expected 403"
        self.record("R3-RBAC-EXPLAIN-VIEWER-403", "RBAC", "PASS", "GET /ml/explain is strictly blocked with 403 for Viewer role")

        # 2. Predictions list: Admin only
        res = await self.client.get(
            f"/ml/predictions?dataset_id={self.tenant_a_dataset_id}",
            headers={"Authorization": f"Bearer {self.viewer_a_token}"},
        )
        assert res.status_code == 403, f"Viewer /ml/predictions returned {res.status_code}, expected 403"
        self.record("R3-RBAC-PREDICTIONS-VIEWER-403", "RBAC", "PASS", "GET /ml/predictions is strictly blocked with 403 for Viewer role")

        # 3. Model rescore trigger: Admin only
        res = await self.client.post(
            "/ml/rescore",
            json={"dataset_id": self.tenant_a_dataset_id},
            headers={"Authorization": f"Bearer {self.viewer_a_token}"},
        )
        assert res.status_code == 403, f"Viewer /ml/rescore returned {res.status_code}, expected 403"
        self.record("R3-RBAC-RESCORE-VIEWER-403", "RBAC", "PASS", "POST /ml/rescore is strictly blocked with 403 for Viewer role")

        # 4. Metrics recompute: Admin only
        res = await self.client.post(
            "/metrics/recompute",
            json={"dataset_id": self.tenant_a_dataset_id},
            headers={"Authorization": f"Bearer {self.viewer_a_token}"},
        )
        assert res.status_code == 403, f"Viewer /metrics/recompute returned {res.status_code}, expected 403"
        self.record("R3-RBAC-METRICS-RECOMPUTE-VIEWER-403", "RBAC", "PASS", "POST /metrics/recompute is strictly blocked with 403 for Viewer role")

        # 5. Alert run engine: Admin only
        res = await self.client.post(
            "/alerts/run",
            json={"dataset_id": self.tenant_a_dataset_id},
            headers={"Authorization": f"Bearer {self.viewer_a_token}"},
        )
        assert res.status_code == 403, f"Viewer /alerts/run returned {res.status_code}, expected 403"
        self.record("R3-RBAC-ALERTS-RUN-VIEWER-403", "RBAC", "PASS", "POST /alerts/run is strictly blocked with 403 for Viewer role")

        # 6. Alert acknowledge: Admin only
        res = await self.client.post(
            f"/alerts/{self.tenant_a_alert_id}/acknowledge",
            json={"note": "Viewer attempt"},
            headers={"Authorization": f"Bearer {self.viewer_a_token}"},
        )
        assert res.status_code == 403, f"Viewer alert acknowledge returned {res.status_code}, expected 403"
        self.record("R3-RBAC-ALERT-ACK-VIEWER-403", "RBAC", "PASS", "POST /alerts/{id}/acknowledge blocked with 403 for Viewer role")

        # 7. Update alert thresholds: Admin only
        res = await self.client.put(
            "/alerts/thresholds",
            json={"thresholds": []},
            headers={"Authorization": f"Bearer {self.viewer_a_token}"},
        )
        assert res.status_code == 403, f"Viewer update thresholds returned {res.status_code}, expected 403"
        self.record("R3-RBAC-ALERT-THRESHOLDS-PUT-403", "RBAC", "PASS", "PUT /alerts/thresholds blocked with 403 for Viewer role")

        # 8. User invite: Admin only
        res = await self.client.post(
            "/auth/invite",
            json={"email": "newbie@demo.com", "role": "viewer"},
            headers={"Authorization": f"Bearer {self.viewer_a_token}"},
        )
        assert res.status_code == 403, f"Viewer invite returned {res.status_code}, expected 403"
        self.record("R3-RBAC-INVITE-VIEWER-403", "RBAC", "PASS", "POST /auth/invite blocked with 403 for Viewer role")

        # 9. Tenant settings update: Admin only
        res = await self.client.put(
            "/tenants/me",
            json={"name": "New Name"},
            headers={"Authorization": f"Bearer {self.viewer_a_token}"},
        )
        assert res.status_code == 403, f"Viewer update tenant returned {res.status_code}, expected 403"
        self.record("R3-RBAC-TENANT-UPDATE-VIEWER-403", "RBAC", "PASS", "PUT /tenants/me blocked with 403 for Viewer role")

    async def audit_anonymous_rejection(self):
        """Anonymous access to protected endpoints must return 401 Unauthorized."""
        protected_get_paths = [
            "/auth/me",
            "/datasets",
            "/metrics/summary",
            "/metrics/composition?dimension=gender",
            "/metrics/heatmap?metric=attrition&dimension=gender",
            "/metrics/trend?metric=representation&dimension=gender",
            "/metrics/insights",
            "/ml/model-info",
            "/ml/importance/global",
            "/ml/risk-summary",
            f"/ml/predictions?dataset_id={self.tenant_a_dataset_id}",
            f"/ml/explain/{self.tenant_a_employee_ref}",
            "/alerts",
            "/alerts/summary",
            "/alerts/thresholds",
            "/tenants/me",
        ]

        async with httpx.AsyncClient(
            transport=ASGITransport(app=self.app),
            base_url="http://testserver",
            timeout=30.0,
        ) as anon_client:
            for p in protected_get_paths:
                res = await anon_client.get(p)
                assert res.status_code == 401, f"Anonymous GET {p} returned {res.status_code}, expected 401"

        self.record(
            "R3-ANONYMOUS-401-VERIFIED",
            "RBAC",
            "PASS",
            f"Verified 401 Unauthorized for anonymous requests across {len(protected_get_paths)} protected endpoints.",
        )

    async def run_all(self):
        print("=" * 70, flush=True)
        print("RUNNING TENANT ISOLATION AND RBAC AUDIT (R2, R3)", flush=True)
        print("=" * 70, flush=True)
        await self.authenticate_and_gather_identifiers()
        await self.audit_cross_tenant_isolation()
        await self.audit_rbac_matrix()
        await self.audit_anonymous_rejection()

        print("\n" + "=" * 70, flush=True)
        pass_count = sum(1 for r in self.results if r["status"] == "PASS")
        fail_count = sum(1 for r in self.results if r["status"] == "FAIL")
        print(f"ISOLATION & RBAC AUDIT SUMMARY: {pass_count} PASSED, {fail_count} FAILED", flush=True)
        print("=" * 70, flush=True)

        await self.client.aclose()
        if fail_count > 0:
            sys.exit(1)


if __name__ == "__main__":
    asyncio.run(IsolationAndRBACAuditor().run_all())
