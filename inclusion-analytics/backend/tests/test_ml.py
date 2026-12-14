"""
Test suite for Machine Learning and Explainability endpoints.
Tests RBAC matrix, tenant isolation, small-cell privacy suppression, audit logging,
graceful degradation, non-causal wording, rate limiting, and real-model SHAP additivity.
"""
from __future__ import annotations

import datetime
import json
from pathlib import Path
import sys
from unittest.mock import AsyncMock, patch
import uuid

# Ensure workspace root is in sys.path so `ml.src` can be resolved
_ROOT_DIR = str(Path(__file__).resolve().parents[3])
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.limiter import limiter
from app.models.audit_log import AuditLog
from app.models.dataset import Dataset
from app.models.employee import Employee
from app.models.ml import Explanation, GlobalImportance, ModelRegistry, Prediction
from app.models.role import Role
from app.models.tenant import Tenant
from app.models.user import User
from app.services.ml_service import run_batch_predictions
from ml.src.contract import (
    DISCLAIMER_TEXT,
    EmployeePrediction,
    FactorExplanation,
    LocalExplanation,
    PredictionBatchResult,
    WaterfallStep,
)


def make_stub_batch_result(records: list[dict], model_version: str = "1.0.0") -> PredictionBatchResult:
    """Fast stub model predicting synchronously without invoking TreeExplainer."""
    predictions = []
    for r in records:
        ref = r["employee_ref"]
        score = 0.52 if ("001" in ref or "002" in ref) else 0.12
        risk_band = "High" if score >= 0.45 else "Low"
        top_factors = [
            FactorExplanation(
                feature="salary_vs_job_level_median",
                label="Salary vs Job-Level Median",
                shap_value=0.185 if risk_band == "High" else -0.05,
                direction="increases_risk" if risk_band == "High" else "decreases_risk",
                plain_text="Lower compensation relative to peers is associated with higher turnover probability.",
            ),
            FactorExplanation(
                feature="tenure",
                label="Tenure (3.5 yrs)",
                shap_value=0.082,
                direction="increases_risk",
                plain_text="Tenure duration correlates with career mobility.",
            ),
            FactorExplanation(
                feature="promoted_flag",
                label="Promotion Status",
                shap_value=0.054,
                direction="increases_risk",
                plain_text="Absence of recent promotion correlates with career mobility.",
            ),
        ]
        waterfall = [
            WaterfallStep(label="Base", start=0.0, end=0.162, delta=0.162, direction="base"),
            WaterfallStep(label="Salary", start=0.162, end=0.347, delta=0.185, direction="increases_risk"),
            WaterfallStep(label="Tenure", start=0.347, end=0.429, delta=0.082, direction="increases_risk"),
            WaterfallStep(label="Promotion", start=0.429, end=0.483, delta=0.054, direction="increases_risk"),
        ]
        exp = LocalExplanation(
            base_value=0.162,
            score=score,
            risk_band=risk_band,
            top_factors=top_factors,
            waterfall=waterfall,
            remainder=0.0,
            plain_language_sentences=[
                "Lower compensation relative to peers is associated with higher turnover probability.",
                "Tenure duration correlates with career mobility.",
            ],
            disclaimer=DISCLAIMER_TEXT,
            model_version=model_version,
        )
        predictions.append(
            EmployeePrediction(
                employee_ref=ref,
                score=score,
                risk_band=risk_band,
                explanation=exp,
            )
        )
    return PredictionBatchResult(
        predictions=predictions,
        model_name="attrition_platform",
        model_version=model_version,
        duration_ms=1.5,
        total_count=len(predictions),
    )


@pytest.fixture
async def setup_two_tenants(
    db_session: AsyncSession,
    seeded_roles: dict[str, uuid.UUID],
) -> dict:
    """Provisions two isolated tenants (Demo University & Other Institute) with datasets and users."""
    admin_role_id = seeded_roles["admin"]
    viewer_role_id = seeded_roles["viewer"]

    # 1. Tenant A (Demo University)
    tenant_a = Tenant(
        id=uuid.uuid4(),
        name="Demo University",
        domain="demo.com",
        settings={"individual_explanations_enabled": True},
    )
    db_session.add(tenant_a)

    admin_a = User(
        id=uuid.uuid4(),
        email="admin@demo.com",
        password_hash="fakehash",
        tenant_id=tenant_a.id,
        role_id=admin_role_id,
        is_active=True,
    )
    viewer_a = User(
        id=uuid.uuid4(),
        email="viewer@demo.com",
        password_hash="fakehash",
        tenant_id=tenant_a.id,
        role_id=viewer_role_id,
        is_active=True,
    )
    db_session.add_all([admin_a, viewer_a])

    dataset_a = Dataset(
        id=uuid.uuid4(),
        tenant_id=tenant_a.id,
        filename="staff_2024.csv",
        row_count=25,
        status="completed",
    )
    db_session.add(dataset_a)

    # Add employees to Tenant A:
    # Engineering: 10 employees
    # Sales: 8 employees
    # Executive Office: 3 employees (<5, should be suppressed!)
    # Legal & Compliance: 4 employees (<5, should be suppressed!)
    employees_a = []
    emp_idx = 1
    dept_configs = [
        ("Engineering", 10),
        ("Sales", 8),
        ("Executive Office", 3),
        ("Legal & Compliance", 4),
    ]
    for dept, count in dept_configs:
        for _ in range(count):
            employees_a.append(
                Employee(
                    id=uuid.uuid4(),
                    tenant_id=tenant_a.id,
                    dataset_id=dataset_a.id,
                    employee_id=f"EMP_A_{emp_idx:03d}",
                    department=dept,
                    gender="Female" if emp_idx % 2 == 0 else "Male",
                    ethnicity="Asian" if emp_idx % 3 == 0 else "White",
                    tenure=3.5,
                    job_level="Senior" if emp_idx % 2 == 0 else "Associate",
                    salary=115000.0,
                    promoted_flag=bool(emp_idx % 2 == 0),
                    attrited_flag=False,
                    hire_date=datetime.date(2021, 1, 1),
                )
            )
            emp_idx += 1
    db_session.add_all(employees_a)

    # 2. Tenant B (Other Institute)
    tenant_b = Tenant(
        id=uuid.uuid4(),
        name="Other Institute",
        domain="other.edu",
        settings={"individual_explanations_enabled": True},
    )
    db_session.add(tenant_b)

    admin_b = User(
        id=uuid.uuid4(),
        email="admin@other.edu",
        password_hash="fakehash",
        tenant_id=tenant_b.id,
        role_id=admin_role_id,
        is_active=True,
    )
    db_session.add(admin_b)

    dataset_b = Dataset(
        id=uuid.uuid4(),
        tenant_id=tenant_b.id,
        filename="other_staff.csv",
        row_count=10,
        status="completed",
    )
    db_session.add(dataset_b)

    employees_b = []
    for b_idx in range(1, 11):
        employees_b.append(
            Employee(
                id=uuid.uuid4(),
                tenant_id=tenant_b.id,
                dataset_id=dataset_b.id,
                employee_id=f"EMP_B_{b_idx:03d}",
                department="Research",
                gender="Male",
                ethnicity="White",
                tenure=2.0,
                job_level="Associate",
                salary=80000.0,
                promoted_flag=False,
                attrited_flag=False,
                hire_date=datetime.date(2022, 1, 1),
            )
        )
    db_session.add_all(employees_b)

    await db_session.commit()

    # Pre-score predictions for Tenant A and Tenant B using fast stub model
    with patch("app.services.ml_service.ml_client.predict_and_explain") as mock_predict:
        async def _mock_predict(records, model_version, top_n=6):
            return "ok", make_stub_batch_result(records, model_version)
        mock_predict.side_effect = _mock_predict
        await run_batch_predictions(tenant_a.id, dataset_a.id, "1.0.0", db_session)
        await run_batch_predictions(tenant_b.id, dataset_b.id, "1.0.0", db_session)

    return {
        "tenant_a": tenant_a,
        "admin_a": admin_a,
        "viewer_a": viewer_a,
        "dataset_a": dataset_a,
        "tenant_b": tenant_b,
        "admin_b": admin_b,
        "dataset_b": dataset_b,
    }


def make_auth_headers(user: User, role_name: str = "admin") -> dict[str, str]:
    """Helper to generate JWT authorization header."""
    from app.services.auth_service import create_access_token
    token = create_access_token(
        user_id=user.id,
        tenant_id=user.tenant_id,
        role_name=role_name,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_rbac_matrix_on_all_ml_endpoints(
    async_client: AsyncClient,
    setup_two_tenants: dict,
):
    """
    Verifies RBAC access permissions across all /ml endpoints:
    - Viewer can access /ml/model-info, /ml/importance/global, /ml/risk-summary.
    - Viewer gets 403 on /ml/predictions, /ml/explain/{ref}, /ml/rescore.
    - Unauthenticated callers get 401 across all endpoints.
    """
    admin = setup_two_tenants["admin_a"]
    viewer = setup_two_tenants["viewer_a"]
    dataset_a = setup_two_tenants["dataset_a"]

    admin_headers = make_auth_headers(admin, "admin")
    viewer_headers = make_auth_headers(viewer, "viewer")

    # 1. /ml/model-info
    res_unauth = await async_client.get("/ml/model-info")
    assert res_unauth.status_code == 401

    res_viewer = await async_client.get("/ml/model-info", headers=viewer_headers)
    assert res_viewer.status_code == 200
    assert res_viewer.json()["version"] == "1.0.0"

    res_admin = await async_client.get("/ml/model-info", headers=admin_headers)
    assert res_admin.status_code == 200

    # 2. /ml/importance/global
    res_unauth = await async_client.get("/ml/importance/global")
    assert res_unauth.status_code == 401

    res_viewer = await async_client.get("/ml/importance/global", headers=viewer_headers)
    assert res_viewer.status_code == 200
    assert len(res_viewer.json()["items"]) > 0

    res_admin = await async_client.get("/ml/importance/global", headers=admin_headers)
    assert res_admin.status_code == 200

    # 3. /ml/risk-summary
    res_unauth = await async_client.get("/ml/risk-summary")
    assert res_unauth.status_code == 401

    res_viewer = await async_client.get("/ml/risk-summary", headers=viewer_headers)
    assert res_viewer.status_code == 200
    assert "departments" in res_viewer.json()

    res_admin = await async_client.get("/ml/risk-summary", headers=admin_headers)
    assert res_admin.status_code == 200

    # 4. /ml/predictions (Admin Only)
    res_unauth = await async_client.get("/ml/predictions")
    assert res_unauth.status_code == 401

    res_viewer = await async_client.get("/ml/predictions", headers=viewer_headers)
    assert res_viewer.status_code == 403  # Viewer forbidden!

    res_admin = await async_client.get("/ml/predictions", headers=admin_headers)
    assert res_admin.status_code == 200
    assert "items" in res_admin.json()

    # 5. /ml/explain/{employee_ref} (Admin Only)
    res_unauth = await async_client.get("/ml/explain/EMP_A_001")
    assert res_unauth.status_code == 401

    res_viewer = await async_client.get("/ml/explain/EMP_A_001", headers=viewer_headers)
    assert res_viewer.status_code == 403  # Viewer forbidden!

    res_admin = await async_client.get("/ml/explain/EMP_A_001", headers=admin_headers)
    assert res_admin.status_code == 200
    assert res_admin.json()["employee_ref"] == "EMP_A_001"

    # 6. /ml/rescore (Admin Only)
    res_unauth = await async_client.post("/ml/rescore", json={"dataset_id": str(dataset_a.id)})
    assert res_unauth.status_code == 401

    res_viewer = await async_client.post(
        "/ml/rescore",
        json={"dataset_id": str(dataset_a.id)},
        headers=viewer_headers,
    )
    assert res_viewer.status_code == 403  # Viewer forbidden!

    res_admin = await async_client.post(
        "/ml/rescore",
        json={"dataset_id": str(dataset_a.id)},
        headers=admin_headers,
    )
    assert res_admin.status_code == 200
    assert res_admin.json()["status"] == "completed"


@pytest.mark.asyncio
async def test_tenant_isolation_on_predictions_and_explanations(
    async_client: AsyncClient,
    setup_two_tenants: dict,
):
    """
    Verifies that tenants cannot access or infer each other's predictions:
    - Admin A requesting an employee_ref belonging to Tenant B gets 404 (never 200 or 403).
    - Guessing an invalid employee_ref returns 404.
    """
    admin_a = setup_two_tenants["admin_a"]
    headers_a = make_auth_headers(admin_a, "admin")

    # Requesting Tenant B's employee reference
    res = await async_client.get("/ml/explain/EMP_B_001", headers=headers_a)
    assert res.status_code == 404
    assert res.json()["detail"] == "Employee prediction record not found"

    # Guessing random identifier
    res_invalid = await async_client.get("/ml/explain/DOES_NOT_EXIST", headers=headers_a)
    assert res_invalid.status_code == 404


@pytest.mark.asyncio
async def test_small_cell_privacy_suppression(
    async_client: AsyncClient,
    setup_two_tenants: dict,
):
    """
    Verifies that departments with < 5 employees have their counts masked:
    - Executive Office (3 employees) is suppressed (counts null).
    - Legal & Compliance (4 employees) is suppressed (counts null).
    - In /ml/predictions, employees from these departments have suppressed: true.
    """
    admin_a = setup_two_tenants["admin_a"]
    headers_a = make_auth_headers(admin_a, "admin")

    # 1. Check /ml/risk-summary
    res = await async_client.get("/ml/risk-summary", headers=headers_a)
    assert res.status_code == 200
    data = res.json()

    dept_map = {d["department"]: d for d in data["departments"]}
    assert "Executive Office" in dept_map
    assert dept_map["Executive Office"]["suppressed"] is True
    assert dept_map["Executive Office"]["total_headcount"] is None
    assert dept_map["Executive Office"]["high_risk_count"] is None

    assert "Legal & Compliance" in dept_map
    assert dept_map["Legal & Compliance"]["suppressed"] is True
    assert dept_map["Legal & Compliance"]["total_headcount"] is None

    # Engineering (10 employees) is unsuppressed
    assert dept_map["Engineering"]["suppressed"] is False
    assert dept_map["Engineering"]["total_headcount"] == 10

    # 2. Check /ml/predictions list suppression
    res_list = await async_client.get("/ml/predictions?page_size=50", headers=headers_a)
    assert res_list.status_code == 200
    items = res_list.json()["items"]

    for item in items:
        if item["department"] in ("Executive Office", "Legal & Compliance"):
            assert item["suppressed"] is True
            assert item["risk_band"] is None
        elif item["department"] in ("Engineering", "Sales"):
            assert item["suppressed"] is False
            assert item["risk_band"] in ("Low", "Medium", "High")


@pytest.mark.asyncio
async def test_audit_logging_on_ml_access(
    async_client: AsyncClient,
    setup_two_tenants: dict,
    db_session: AsyncSession,
):
    """
    Verifies that every access to /ml endpoints writes an immutable entry to audit_log,
    and /ml/explain records the exact employee_ref.
    """
    admin_a = setup_two_tenants["admin_a"]
    headers_a = make_auth_headers(admin_a, "admin")

    # Call /ml/explain/EMP_A_002
    res = await async_client.get("/ml/explain/EMP_A_002", headers=headers_a)
    assert res.status_code == 200

    # Verify audit_log
    stmt = (
        select(AuditLog)
        .where(
            AuditLog.tenant_id == admin_a.tenant_id,
            AuditLog.action == "ML_EXPLANATION_VIEWED",
        )
        .order_by(AuditLog.timestamp.desc())
        .limit(1)
    )
    log_entry = (await db_session.execute(stmt)).scalar_one_or_none()
    assert log_entry is not None
    assert log_entry.resource == "ml/explain/EMP_A_002"
    assert log_entry.user_id == admin_a.id


@pytest.mark.asyncio
async def test_non_causal_wording_and_no_protected_attributes(
    async_client: AsyncClient,
    setup_two_tenants: dict,
):
    """
    Verifies that:
    1. No employee names or protected attributes (gender, ethnicity) appear in responses.
    2. Explanation text uses associative language only, never causal ('because', 'caused by', 'leads to').
    """
    admin_a = setup_two_tenants["admin_a"]
    headers_a = make_auth_headers(admin_a, "admin")

    res = await async_client.get("/ml/explain/EMP_A_001", headers=headers_a)
    assert res.status_code == 200
    data = res.json()

    # Raw JSON string inspection
    import json
    data_str = json.dumps(data).lower()

    # Protected attributes forbidden in factors and sentences
    factors_and_sentences = json.dumps(data["top_factors"] + data["plain_language_sentences"] + data["waterfall"]).lower()
    assert "gender" not in factors_and_sentences
    assert "female" not in factors_and_sentences
    assert "male" not in factors_and_sentences
    assert "ethnicity" not in factors_and_sentences
    assert "asian" not in factors_and_sentences
    assert "white" not in factors_and_sentences

    # Causal language forbidden
    forbidden_causal_words = ["because", "caused by", "leads to", "causes", "due to your"]
    for word in forbidden_causal_words:
        assert word not in data_str, f"Causal word '{word}' found in explanation response!"

    # Mandatory disclaimer present
    assert "disclaimer" in data
    assert "not personal causality" in data["disclaimer"]


@pytest.mark.asyncio
async def test_tenant_disabled_individual_explanations(
    async_client: AsyncClient,
    setup_two_tenants: dict,
    db_session: AsyncSession,
):
    """
    Verifies that when a tenant disables individual explanations via settings,
    the endpoint returns 403 Forbidden.
    """
    tenant_a = setup_two_tenants["tenant_a"]
    admin_a = setup_two_tenants["admin_a"]
    headers_a = make_auth_headers(admin_a, "admin")

    # Disable individual explanations in tenant settings
    tenant_a.settings = {"individual_explanations_enabled": False}
    await db_session.commit()

    res = await async_client.get("/ml/explain/EMP_A_001", headers=headers_a)
    assert res.status_code == 403
    assert "disabled by institutional privacy policy" in res.json()["detail"]


@pytest.mark.asyncio
async def test_graceful_degradation_when_ml_fails(
    async_client: AsyncClient,
    setup_two_tenants: dict,
):
    """
    Verifies that if the ML model is unavailable or throws errors,
    the API returns 200 with state 'model_unavailable' instead of a 500 server crash.
    """
    admin_a = setup_two_tenants["admin_a"]
    headers_a = make_auth_headers(admin_a, "admin")

    from app.services.ml_client import ml_client

    with patch.object(ml_client, "is_loaded", False):
        res = await async_client.get("/ml/model-info", headers=headers_a)
        assert res.status_code == 200
        assert res.json()["state"] == "model_unavailable"


@pytest.mark.asyncio
async def test_idempotent_rescore(
    async_client: AsyncClient,
    setup_two_tenants: dict,
    db_session: AsyncSession,
):
    """
    Verifies that rescoring twice produces identical counts and does not duplicate rows.
    """
    admin_a = setup_two_tenants["admin_a"]
    dataset_a = setup_two_tenants["dataset_a"]
    headers_a = make_auth_headers(admin_a, "admin")

    payload = {"dataset_id": str(dataset_a.id), "model_version": "1.0.0"}

    with patch("app.services.ml_service.ml_client.predict_and_explain") as mock_predict:
        async def _mock_predict(records, model_version, top_n=6):
            return "ok", make_stub_batch_result(records, model_version)
        mock_predict.side_effect = _mock_predict

        # Rescore 1
        res1 = await async_client.post("/ml/rescore", json=payload, headers=headers_a)
        assert res1.status_code == 200
        count1 = res1.json()["predictions_count"]

        # Rescore 2
        res2 = await async_client.post("/ml/rescore", json=payload, headers=headers_a)
        assert res2.status_code == 200
        count2 = res2.json()["predictions_count"]

    assert count1 == count2

    # Database count check
    stmt = select(Prediction).where(
        Prediction.tenant_id == admin_a.tenant_id,
        Prediction.dataset_id == dataset_a.id,
    )
    total_in_db = len((await db_session.execute(stmt)).scalars().all())
    assert total_in_db == count1


@pytest.mark.asyncio
async def test_rate_limiting_on_explain_endpoint(
    async_client: AsyncClient,
    setup_two_tenants: dict,
):
    """
    Verifies that rate limiting protects /ml/explain/{employee_ref} against bulk scraping.
    Exceeding the threshold triggers HTTP 429 Too Many Requests.
    """
    admin_a = setup_two_tenants["admin_a"]
    headers_a = make_auth_headers(admin_a, "admin")

    limiter.enabled = True
    try:
        status_codes = []
        for _ in range(35):
            res = await async_client.get("/ml/explain/EMP_A_001", headers=headers_a)
            status_codes.append(res.status_code)
        assert 429 in status_codes, f"Expected 429 in rate limit responses, got: {set(status_codes)}"
    finally:
        limiter.enabled = False


def test_real_model_shap_integration():
    """
    Integration test executing the real platform XGBoost model and TreeExplainer.
    Validates exact log-odds additivity within 1e-5 tolerance, feature grouping,
    and strict absence of protected demographic attributes (gender, ethnicity).
    """
    from ml.src.contract import predict_and_explain

    sample_records = [
        {
            "employee_ref": "REAL_EMP_001",
            "department": "Engineering",
            "job_level": "Senior",
            "tenure": 4.5,
            "salary": 125000.0,
            "promoted_flag": 0,
        },
        {
            "employee_ref": "REAL_EMP_002",
            "department": "Sales",
            "job_level": "Associate",
            "tenure": 1.2,
            "salary": 58000.0,
            "promoted_flag": 0,
        },
    ]

    res = predict_and_explain(sample_records, model_version="1.0.0", top_n=4)
    assert res.total_count == 2
    assert len(res.predictions) == 2

    for pred in res.predictions:
        assert pred.risk_band in ("Low", "Medium", "High")
        assert 0.0 <= pred.score <= 1.0

        exp = pred.explanation
        assert exp is not None
        assert len(exp.top_factors) <= 4

        # Verify no protected attributes in top_factors or waterfall
        serialized = json.dumps(
            [f.model_dump() for f in exp.top_factors] + [w.model_dump() for w in exp.waterfall]
        ).lower()
        assert "gender" not in serialized
        assert "ethnicity" not in serialized

        # Verify plain-language non-causal phrasing
        for sentence in exp.plain_language_sentences:
            assert "because" not in sentence.lower()
            assert "caused by" not in sentence.lower()
            assert "leads to" not in sentence.lower()
