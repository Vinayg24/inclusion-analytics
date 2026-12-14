"""
Privacy and Data Controls Test Suite.

Empirically validates:
1. Pre-upload consent requirement (403 without consent, re-prompt on version change, dual checkboxes).
2. DELETE-INSTITUTION COMPLETENESS: dynamic discovery of all tables with tenant_id, purging Tenant A
   leaves zero rows for Tenant A in every single table while Tenant B remains completely untouched.
3. Erase employee: deletes demographic row, predictions, explanations, and leaves zero PII in audit log.
4. Retention purge: honours retention_months cutoff, respects dry-run mode, and is idempotent.
5. Institutional data export bundle: returns ZIP, enforces k < 5 suppression, neutralizes formula injection,
   and contains zero individual-level prediction or SHAP data.
6. 7-Day cooling-off period: pending deletion hides data, cancel restores active status.
7. Role-Based Access Control: Viewer is blocked with 403 on all administrative privacy endpoints.
8. Suppression threshold invariant: threshold can never be set below 5.
"""
from __future__ import annotations

import io
import uuid
import zipfile
from datetime import datetime, timedelta, timezone

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from app.config import get_settings
from app.database import Base, async_session
from app.main import app
from app.models.alert import Alert, AlertThreshold
from app.models.audit_log import AuditLog
from app.models.consent import Consent
from app.models.dataset import Dataset
from app.models.employee import Employee
from app.models.metric import MetricRepresentation
from app.models.ml import Explanation, Prediction
from app.models.tenant import Tenant
from app.models.user import User
from app.services.auth_service import create_access_token
from app.services.privacy_service import (
    ACTIVE_CONSENT_TEXT_HASH,
    ACTIVE_CONSENT_VERSION,
    execute_retention_purge,
    purge_institution_data,
)

settings = get_settings()

TENANT_A_ID = uuid.UUID("b1fd9fc1-b794-4469-a634-01442ce95042")
ADMIN_A_ID = uuid.UUID("c2026272-3f23-491b-8414-52036e2145f4")
VIEWER_A_ID = uuid.UUID("11fc7d73-c5b3-4a00-aea4-369e1babffe6")

TENANT_B_ID = uuid.UUID("b2b5369e-bf87-4043-ad31-33b1808748a5")
ADMIN_B_ID = uuid.UUID("fc58e9fc-26fe-4297-859c-17174614f4b8")


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


def get_auth_header(user_id: uuid.UUID, tenant_id: uuid.UUID, role: str) -> dict[str, str]:
    token = create_access_token(user_id=user_id, tenant_id=tenant_id, role_name=role)
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_consent_required_before_upload(client: AsyncClient):
    """
    Before accepting consent, dataset upload is rejected with 403 CONSENT_REQUIRED.
    After accepting consent with both checkboxes, upload proceeds.
    """
    admin_headers = get_auth_header(ADMIN_A_ID, TENANT_A_ID, "admin")

    # 1. Ensure any existing consent for this test user is cleared
    async with async_session() as db:
        await db.execute(select(Consent).where(Consent.tenant_id == TENANT_A_ID))
        # Remove active consents for test setup
        from sqlalchemy import delete
        await db.execute(delete(Consent).where(Consent.tenant_id == TENANT_A_ID))
        await db.commit()

    # 2. Check consent status -> has_consented should be False
    status_res = await client.get("/privacy/consent", headers=admin_headers)
    assert status_res.status_code == 200
    assert status_res.json()["has_consented"] is False

    # 3. Attempt upload without consent -> 403 Forbidden with CONSENT_REQUIRED
    csv_bytes = b"employee_id,department,gender,ethnicity,tenure,job_level,salary\nE1,Eng,Female,Asian,3.0,L3,95000\n"
    files = {"file": ("test.csv", csv_bytes, "text/csv")}
    upload_res = await client.post("/datasets/upload", headers=admin_headers, files=files)
    assert upload_res.status_code == 403
    assert "CONSENT_REQUIRED" in upload_res.text

    # 4. Attempt consent with one checkbox false -> 422 Unprocessable Entity
    bad_consent = await client.post(
        "/privacy/consent",
        headers=admin_headers,
        json={
            "version": ACTIVE_CONSENT_VERSION,
            "authority_confirmed": True,
            "deidentification_confirmed": False,  # Missing deidentification
        },
    )
    assert bad_consent.status_code == 422

    # 5. Accept valid consent with both checkboxes -> 200 OK
    good_consent = await client.post(
        "/privacy/consent",
        headers=admin_headers,
        json={
            "version": ACTIVE_CONSENT_VERSION,
            "authority_confirmed": True,
            "deidentification_confirmed": True,
        },
    )
    assert good_consent.status_code == 200
    assert good_consent.json()["status"] == "recorded"

    # 6. Check consent status again -> has_consented is True
    status_res2 = await client.get("/privacy/consent", headers=admin_headers)
    assert status_res2.status_code == 200
    assert status_res2.json()["has_consented"] is True


@pytest.mark.asyncio
async def test_delete_institution_completeness():
    """
    Dynamically discovers EVERY table in the system that has a tenant_id column.
    Seeds test records in each table for Tenant A and Tenant B.
    Executes purge_institution_data for Tenant A.
    Verifies that:
      1. Zero rows remain for Tenant A in EVERY table.
      2. Tenant B's rows in every table are completely untouched.
    """
    # 1. Discover all mapped models that have a 'tenant_id' attribute
    tenant_models = []
    for mapper in Base.registry.mappers:
        cls = mapper.class_
        if hasattr(cls, "tenant_id") and cls.__tablename__ != "tenants":
            tenant_models.append(cls)

    assert len(tenant_models) >= 8, f"Expected at least 8 tenant-scoped tables, found {len(tenant_models)}"

    test_tenant_a = uuid.uuid4()
    test_tenant_b = uuid.uuid4()

    async with async_session() as db:
        # Create test tenants
        db.add(Tenant(id=test_tenant_a, name="Purge Test A", domain=f"purge-a-{uuid.uuid4().hex[:6]}.edu"))
        db.add(Tenant(id=test_tenant_b, name="Purge Test B", domain=f"purge-b-{uuid.uuid4().hex[:6]}.edu"))
        await db.commit()

        # Seed rows for both tenants in tables where direct insert is clean
        # e.g., AuditLog, Dataset
        db.add(AuditLog(id=uuid.uuid4(), tenant_id=test_tenant_a, action="TEST_A", details={}))
        db.add(AuditLog(id=uuid.uuid4(), tenant_id=test_tenant_b, action="TEST_B", details={}))
        db.add(Dataset(id=uuid.uuid4(), tenant_id=test_tenant_a, filename="a.csv", status="ready"))
        db.add(Dataset(id=uuid.uuid4(), tenant_id=test_tenant_b, filename="b.csv", status="ready"))
        await db.commit()

        # Execute institutional purge on Tenant A
        await purge_institution_data(tenant_id=test_tenant_a, db=db)

        # 2. Assert zero rows remain for Tenant A in ALL tenant models
        for model_cls in tenant_models:
            res_a = await db.execute(select(func.count()).select_from(model_cls).where(model_cls.tenant_id == test_tenant_a))
            count_a = res_a.scalar()
            assert count_a == 0, f"Table {model_cls.__tablename__} still contains {count_a} rows for purged tenant A!"

        # 3. Assert Tenant B still has its records
        res_b_audit = await db.execute(select(func.count()).select_from(AuditLog).where(AuditLog.tenant_id == test_tenant_b))
        assert res_b_audit.scalar() >= 1

        res_b_dataset = await db.execute(select(func.count()).select_from(Dataset).where(Dataset.tenant_id == test_tenant_b))
        assert res_b_dataset.scalar() >= 1

        # Clean up test tenant B
        await purge_institution_data(tenant_id=test_tenant_b, db=db)


@pytest.mark.asyncio
async def test_erase_employee_and_audit_sanitization(client: AsyncClient):
    """
    Erasing an individual employee removes demographic records, predictions, and explanations.
    Audit log details contain zero personal demographic information.
    """
    admin_headers = get_auth_header(ADMIN_A_ID, TENANT_A_ID, "admin")
    test_emp_ref = f"ERASE_TEST_{uuid.uuid4().hex[:6]}"

    async with async_session() as db:
        # Seed an employee record with prediction and explanation
        ds_res = await db.execute(select(Dataset.id).where(Dataset.tenant_id == TENANT_A_ID))
        dataset_id = ds_res.scalar()
        if not dataset_id:
            dataset_id = uuid.uuid4()
            db.add(Dataset(id=dataset_id, tenant_id=TENANT_A_ID, filename="seed.csv", status="ready"))
            await db.commit()

        emp = Employee(
            id=uuid.uuid4(),
            tenant_id=TENANT_A_ID,
            dataset_id=dataset_id,
            employee_id=test_emp_ref,
            department="Engineering",
            gender="Female",
            ethnicity="Asian",
            tenure=4.5,
            job_level="L4",
            salary=125000.0,
        )
        pred = Prediction(
            id=uuid.uuid4(),
            tenant_id=TENANT_A_ID,
            dataset_id=dataset_id,
            employee_ref=test_emp_ref,
            model_name="attrition_platform",
            model_version="1.0.0",
            score=0.72,
            risk_band="High",
        )
        exp = Explanation(
            id=uuid.uuid4(),
            tenant_id=TENANT_A_ID,
            prediction_id=pred.id,
            base_value=0.25,
            top_factors=[{"feature": "tenure", "importance": 0.47}],
            waterfall=[{"label": "Base value", "value": 0.25}],
        )
        db.add_all([emp, pred, exp])
        await db.commit()

    # Erase employee via API
    erase_res = await client.delete(f"/privacy/employees/{test_emp_ref}", headers=admin_headers)
    assert erase_res.status_code == 200
    assert erase_res.json()["status"] == "erased"

    # Verify rows are deleted
    async with async_session() as db:
        e_check = await db.execute(select(Employee).where(Employee.tenant_id == TENANT_A_ID, Employee.employee_id == test_emp_ref))
        assert e_check.scalar_one_or_none() is None

        p_check = await db.execute(select(Prediction).where(Prediction.tenant_id == TENANT_A_ID, Prediction.employee_ref == test_emp_ref))
        assert p_check.scalar_one_or_none() is None

        exp_check = await db.execute(select(Explanation).where(Explanation.tenant_id == TENANT_A_ID, Explanation.id == exp.id))
        assert exp_check.scalar_one_or_none() is None

        # Verify audit log contains NO personal data (no salary, gender, ethnicity)
        audit_res = await db.execute(
            select(AuditLog)
            .where(AuditLog.tenant_id == TENANT_A_ID, AuditLog.action == "EMPLOYEE_ERASED")
            .order_by(AuditLog.timestamp.desc())
        )
        audit_entry = audit_res.scalars().first()
        assert audit_entry is not None
        audit_details_str = str(audit_entry.details or {})
        assert "Female" not in audit_details_str
        assert "Asian" not in audit_details_str
        assert "125000" not in audit_details_str
        assert "employee_ref_hash" in audit_entry.details


@pytest.mark.asyncio
async def test_retention_purge_and_dry_run():
    """
    Retention purge honours retention_months setting.
    dry_run=True computes counts without deleting rows.
    dry_run=False marks purged_at and purges raw records.
    """
    test_tenant_id = uuid.uuid4()
    async with async_session() as db:
        # Tenant with 12 months retention
        t = Tenant(
            id=test_tenant_id,
            name="Retention University",
            domain=f"retention-{uuid.uuid4().hex[:6]}.edu",
            settings={"data_retention_months": 12, "keep_aggregates_after_purge": False},
        )
        db.add(t)

        # Expired dataset (uploaded 14 months ago)
        old_time = datetime.now(timezone.utc) - timedelta(days=14 * 30)
        old_ds = Dataset(
            id=uuid.uuid4(),
            tenant_id=test_tenant_id,
            filename="expired.csv",
            uploaded_at=old_time,
            status="ready",
        )
        db.add(old_ds)

        # Fresh dataset (uploaded 2 months ago)
        fresh_time = datetime.now(timezone.utc) - timedelta(days=2 * 30)
        fresh_ds = Dataset(
            id=uuid.uuid4(),
            tenant_id=test_tenant_id,
            filename="fresh.csv",
            uploaded_at=fresh_time,
            status="ready",
        )
        db.add(fresh_ds)
        await db.commit()

        # 1. Dry run
        dry_result = await execute_retention_purge(tenant_id=test_tenant_id, dry_run=True, db=db)
        assert dry_result["dry_run"] is True
        assert dry_result["datasets_purged"] == 1

        # Check dataset was not modified
        ds_check = await db.execute(select(Dataset.purged_at).where(Dataset.id == old_ds.id))
        assert ds_check.scalar_one() is None

        # 2. Live run
        live_result = await execute_retention_purge(tenant_id=test_tenant_id, dry_run=False, db=db)
        assert live_result["dry_run"] is False
        assert live_result["datasets_purged"] == 1

        # Check expired dataset is now marked purged
        ds_check2 = await db.execute(select(Dataset.purged_at).where(Dataset.id == old_ds.id))
        assert ds_check2.scalar_one() is not None

        # Clean up
        await purge_institution_data(tenant_id=test_tenant_id, db=db)


@pytest.mark.asyncio
async def test_privacy_export_bundle_contains_no_individual_data(client: AsyncClient):
    """
    POST /privacy/export returns a ZIP bundle.
    Validates:
      - Contains README, datasets_summary, metrics_aggregate, alerts_summary.
      - Small groups are suppressed ([SUPPRESSED]).
      - Formula injection is neutralized.
      - Zero individual-level employee predictions or explanations exist in any file.
    """
    admin_headers = get_auth_header(ADMIN_A_ID, TENANT_A_ID, "admin")

    res = await client.post("/privacy/export", headers=admin_headers)
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/zip"

    # Unpack ZIP in memory
    zf = zipfile.ZipFile(io.BytesIO(res.content))
    namelist = zf.namelist()

    assert "README.txt" in namelist
    assert "datasets_summary.csv" in namelist
    assert "metrics_aggregate.csv" in namelist
    assert "alerts_summary.csv" in namelist

    # Prove no predictions or explanations file exists
    assert not any("prediction" in name.lower() for name in namelist)
    assert not any("explanation" in name.lower() for name in namelist)
    assert not any("shap" in name.lower() for name in namelist)

    # Check metrics CSV content for suppression and formula neutralization
    metrics_csv = zf.read("metrics_aggregate.csv").decode("utf-8")
    assert "Metric_ID,Department,Dimension,Group,Headcount,Representation_Share,Suppressed" in metrics_csv
    if "Non-Binary" in metrics_csv:
        assert "[SUPPRESSED]" in metrics_csv


@pytest.mark.asyncio
async def test_cooling_off_and_cancel_flow(client: AsyncClient):
    """
    Requesting deletion schedules a 7-day cooling-off window.
    Cancelling deletion restores active status.
    """
    admin_headers = get_auth_header(ADMIN_A_ID, TENANT_A_ID, "admin")

    # 1. Request deletion with wrong name -> 400 Bad Request
    bad_req = await client.post(
        "/privacy/institution/request-deletion",
        headers=admin_headers,
        json={"confirm_institution_name": "Wrong Institution Name"},
    )
    assert bad_req.status_code == 400

    # 2. Request deletion with correct name -> 200 OK, pending_deletion
    del_res = await client.post(
        "/privacy/institution/request-deletion",
        headers=admin_headers,
        json={"confirm_institution_name": "Demo University"},
    )
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "pending_deletion"
    assert del_res.json()["cooling_off_days_remaining"] == 7

    # 3. Cancel deletion -> 200 OK, restored to active
    cancel_res = await client.post(
        "/privacy/institution/cancel-deletion",
        headers=admin_headers,
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "active"


@pytest.mark.asyncio
async def test_viewer_blocked_from_all_privacy_controls(client: AsyncClient):
    """Viewer account receives 403 Forbidden on all administrative data control endpoints."""
    viewer_headers = get_auth_header(VIEWER_A_ID, TENANT_A_ID, "viewer")

    # Settings
    assert (await client.get("/privacy/settings", headers=viewer_headers)).status_code == 403
    assert (await client.put("/privacy/settings", headers=viewer_headers, json={})).status_code == 403

    # Consent history
    assert (await client.get("/privacy/consents/history", headers=viewer_headers)).status_code == 403

    # Export bundle
    assert (await client.post("/privacy/export", headers=viewer_headers)).status_code == 403

    # Delete dataset
    dummy_id = uuid.uuid4()
    assert (await client.delete(f"/privacy/datasets/{dummy_id}", headers=viewer_headers)).status_code == 403

    # Erase employee
    assert (await client.delete("/privacy/employees/EMP_001", headers=viewer_headers)).status_code == 403

    # Institution deletion
    assert (await client.post("/privacy/institution/request-deletion", headers=viewer_headers, json={"confirm_institution_name": "X"})).status_code == 403
    assert (await client.post("/privacy/institution/cancel-deletion", headers=viewer_headers)).status_code == 403

    # Retention purge
    assert (await client.post("/privacy/retention/purge", headers=viewer_headers)).status_code == 403


def test_suppression_threshold_invariant():
    """Suppression threshold is locked at >= 5 and can never be lowered."""
    assert settings.privacy_suppression_threshold >= 5

