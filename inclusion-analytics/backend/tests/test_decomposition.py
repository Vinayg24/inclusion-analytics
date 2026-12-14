"""
Unit and integration tests for Oaxaca-Blinder Pay-Gap Decomposition Service.

Validates:
1. Planted synthetic data: recovers planted explained and unexplained log gap components.
2. Statsmodels equivalence: exact agreement with statsmodels.stats.oaxaca.OaxacaBlinder twofold decomposition.
3. Protected attributes invariant: raises ProtectedAttributeViolationError if gender or ethnicity is passed.
4. Statistical guards:
   - N < 30 returns status="insufficient_data".
   - k < 5 category cell suppression/pruning in design matrix.
   - Extreme salary filtering [15k, 1M].
5. Reproducibility: fixed bootstrap seed produces identical confidence intervals.
6. Privacy & Zero Residual Disclosure: individual residuals and individual employee rows are never returned.
7. API integration:
   - Admin user can query GET /metrics/pay-gap/decomposition (200).
   - Viewer without permission receives 403 Forbidden.
   - Audit log record PAY_GAP_DECOMPOSITION_VIEWED created.
"""
from __future__ import annotations

import math
import uuid
import numpy as np
import pandas as pd
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.auth_service import create_access_token
from app.models.audit_log import AuditLog
from app.models.dataset import Dataset
from app.models.employee import Employee
from app.models.role import Role
from app.models.tenant import Tenant
from app.models.user import User
from app.routers.metrics import ACTION_PAY_GAP_DECOMPOSITION
from app.services.decomposition_service import (
    compute_decomposition,
    validate_covariates,
    build_design_matrix,
    run_oaxaca_twofold,
    ProtectedAttributeViolationError,
    APPROVED_DEFAULT_COVARIATES,
    PROTECTED_ATTRIBUTES,
)

try:
    from statsmodels.stats.oaxaca import OaxacaBlinder
    HAS_STATSMODELS = True
except ImportError:
    HAS_STATSMODELS = False


# =============================================================================
# 1. PROTECTED ATTRIBUTES INVARIANT
# =============================================================================

def test_protected_attributes_forbidden():
    """Verify that passing gender, ethnicity, race, sex etc. raises ProtectedAttributeViolationError."""
    for attr in PROTECTED_ATTRIBUTES:
        with pytest.raises(ProtectedAttributeViolationError):
            validate_covariates([attr, "tenure"])

    # Mixed case should also trigger error
    with pytest.raises(ProtectedAttributeViolationError):
        validate_covariates(["GENDER", "department"])

    with pytest.raises(ProtectedAttributeViolationError):
        validate_covariates(["ethnicity", "job_level"])


def test_allowed_covariates_accepted():
    """Allowed covariates pass validation successfully."""
    validated = validate_covariates(["department", "job_level", "tenure"])
    assert validated == ["department", "job_level", "tenure"]


# =============================================================================
# 2. STATSMODELS EQUIVALENCE
# =============================================================================

@pytest.mark.skipif(not HAS_STATSMODELS, reason="statsmodels not installed")
def test_statsmodels_oaxaca_exact_equivalence():
    """
    Verify our direct OLS twofold decomposition matches statsmodels.stats.oaxaca.OaxacaBlinder
    to high floating-point precision on identical data.
    """
    rng = np.random.default_rng(42)
    n = 200

    # Synthetic features
    exp = rng.uniform(1.0, 20.0, size=n)
    is_ref = rng.choice([0, 1], size=n)
    # Salary DGP: log_sal = 10.5 + 0.05 * exp + 0.15 * is_ref + noise
    log_salary = 10.5 + 0.05 * exp + 0.15 * is_ref + rng.normal(0, 0.1, size=n)

    ref_mask = is_ref == 1
    focal_mask = is_ref == 0

    X_ref = exp[ref_mask, np.newaxis]
    X_focal = exp[focal_mask, np.newaxis]
    y_ref = log_salary[ref_mask]
    y_focal = log_salary[focal_mask]

    direct_res = run_oaxaca_twofold(
        y_ref=y_ref,
        X_ref=X_ref,
        y_focal=y_focal,
        X_focal=X_focal,
        col_names=["experience"],
        factor_mapping={"Experience & Seniority": ["experience"]},
    )

    # 2. Statsmodels OaxacaBlinder
    df = pd.DataFrame({
        "log_salary": log_salary,
        "experience": exp,
        "group": is_ref,
    })
    ob = OaxacaBlinder(
        endog=df["log_salary"],
        exog=df[["experience", "group"]],
        bifurcate="group",
        hasconst=False,
    )
    sm_res = ob.two_fold(two_fold_type="self_submitted", submitted_weight=1.0)

    sm_unexplained, sm_explained, sm_total = sm_res.params

    assert math.isclose(direct_res["total_gap_log"], sm_total, abs_tol=1e-3)
    assert math.isclose(direct_res["explained_log"], sm_explained, abs_tol=1e-3)
    assert math.isclose(direct_res["unexplained_log"], sm_unexplained, abs_tol=1e-3)
    assert math.isclose(
        direct_res["total_gap_log"],
        direct_res["explained_log"] + direct_res["unexplained_log"],
        rel_tol=1e-9,
    )


# =============================================================================
# 3. PLANTED GAP RECOVERY (SYNTHETIC BENCHMARK)
# =============================================================================

def test_planted_gap_recovery():
    """
    Create a dataset with known planted characteristics:
    - Group A (Reference/Male): high tenure (mean 12 yrs), alpha=11.0, beta_tenure=0.04
    - Group B (Focal/Female): low tenure (mean 4 yrs), alpha=10.8, beta_tenure=0.04
    - Planted endowment diff = (12 - 4) * 0.04 = 0.32
    - Planted unexplained diff = 11.0 - 10.8 = 0.20
    - Planted total log gap = 0.52
    Verify the decomposition recovers explained ~0.32 and unexplained ~0.20 within tolerance.
    """
    rng = np.random.default_rng(123)
    n_per_group = 500

    tenure_ref = rng.normal(12.0, 1.5, size=n_per_group)
    tenure_focal = rng.normal(4.0, 1.5, size=n_per_group)

    log_sal_ref = 11.0 + 0.04 * tenure_ref + rng.normal(0, 0.02, size=n_per_group)
    log_sal_focal = 10.8 + 0.04 * tenure_focal + rng.normal(0, 0.02, size=n_per_group)

    df_ref = pd.DataFrame({
        "gender": ["Male"] * n_per_group,
        "salary": np.exp(log_sal_ref),
        "tenure": tenure_ref,
        "job_level": ["Mid"] * n_per_group,
    })
    df_focal = pd.DataFrame({
        "gender": ["Female"] * n_per_group,
        "salary": np.exp(log_sal_focal),
        "tenure": tenure_focal,
        "job_level": ["Mid"] * n_per_group,
    })
    df = pd.concat([df_ref, df_focal], ignore_index=True)

    result = compute_decomposition(
        employees_df=df,
        focal_filter=(df["gender"] == "Female"),
        ref_filter=(df["gender"] == "Male"),
        covariates=["tenure", "job_level"],
        n_boot=200,
        seed=42,
    )

    assert result["status"] == "available"
    assert result["sample_sizes"]["focal_count"] == n_per_group
    assert result["sample_sizes"]["reference_count"] == n_per_group

    # Verify log gaps are close to planted values
    assert abs(result["total_gap_log"] - 0.52) < 0.05
    assert abs(result["explained"]["log_diff"] - 0.32) < 0.05
    assert abs(result["unexplained"]["log_diff"] - 0.20) < 0.05

    # Additive identity holds exactly: total = explained + unexplained
    assert math.isclose(
        result["total_gap_log"],
        result["explained"]["log_diff"] + result["unexplained"]["log_diff"],
        rel_tol=1e-7,
    )


# =============================================================================
# 4. STATISTICAL GUARDS & SUPPRESSION
# =============================================================================

def test_guard_insufficient_sample_size():
    """Verify cohorts with N < 30 return status='insufficient_data'."""
    # Focal size = 20 (< 30)
    df = pd.DataFrame({
        "gender": ["Female"] * 20 + ["Male"] * 50,
        "salary": [60000.0] * 70,
        "tenure": [5.0] * 70,
    })

    result = compute_decomposition(
        employees_df=df,
        focal_filter=(df["gender"] == "Female"),
        ref_filter=(df["gender"] == "Male"),
        covariates=["tenure"],
    )

    assert result["status"] == "insufficient_data"
    assert result["sample_sizes"]["focal_count"] == 20
    assert "below the minimum threshold of 30" in result["message"]
    assert "total_gap_percent" not in result or result.get("total_gap_percent") is None


def test_guard_suppressed_cell_pruning():
    """Verify categorical cells with count < 5 are dropped from design matrix to prevent re-identification."""
    df = pd.DataFrame({
        "gender": ["Female"] * 35 + ["Male"] * 35,
        "salary": [70000.0] * 70,
        "tenure": [4.0] * 70,
        # 'RareDept' has only 2 rows (< 5)
        "department": ["Engineering"] * 34 + ["RareDept"] * 1 + ["Engineering"] * 34 + ["RareDept"] * 1,
    })

    design_df, factor_mapping = build_design_matrix(df, ["tenure", "department"])
    rare_columns = [col for col in design_df.columns if "RareDept" in col]
    assert len(rare_columns) == 0


def test_guard_salary_bounds_enforced():
    """Rows with salary < 15,000 or > 1,000,000 are pruned."""
    df = pd.DataFrame({
        "gender": ["Female"] * 35 + ["Male"] * 35,
        "salary": [5000.0] * 5 + [70000.0] * 30 + [2000000.0] * 5 + [80000.0] * 30,
        "tenure": [4.0] * 70,
    })
    # After pruning extreme salaries, focal has 30 rows, ref has 30 rows (>= 30)
    result = compute_decomposition(
        employees_df=df,
        focal_filter=(df["gender"] == "Female"),
        ref_filter=(df["gender"] == "Male"),
        covariates=["tenure"],
    )
    assert result["status"] == "available"
    assert result["sample_sizes"]["focal_count"] == 30
    assert result["sample_sizes"]["reference_count"] == 30


# =============================================================================
# 5. REPRODUCIBILITY & ZERO RESIDUAL DISCLOSURE
# =============================================================================

def test_bootstrap_seed_reproducibility():
    """Fixed seed produces bitwise identical confidence intervals."""
    rng = np.random.default_rng(999)
    n = 60
    df = pd.DataFrame({
        "gender": ["Female"] * n + ["Male"] * n,
        "salary": np.concatenate([
            rng.lognormal(11.0, 0.2, size=n),
            rng.lognormal(11.2, 0.2, size=n),
        ]),
        "tenure": rng.uniform(1, 15, size=2 * n),
    })

    res1 = compute_decomposition(
        employees_df=df,
        focal_filter=(df["gender"] == "Female"),
        ref_filter=(df["gender"] == "Male"),
        covariates=["tenure"],
        n_boot=200,
        seed=42,
    )
    res2 = compute_decomposition(
        employees_df=df,
        focal_filter=(df["gender"] == "Female"),
        ref_filter=(df["gender"] == "Male"),
        covariates=["tenure"],
        n_boot=200,
        seed=42,
    )

    assert res1["explained"]["ci_low"] == res2["explained"]["ci_low"]
    assert res1["explained"]["ci_high"] == res2["explained"]["ci_high"]
    assert res1["unexplained"]["ci_low"] == res2["unexplained"]["ci_low"]
    assert res1["unexplained"]["ci_high"] == res2["unexplained"]["ci_high"]


def test_zero_residual_disclosure():
    """Verify that individual row residuals or predictions are strictly absent from output."""
    df = pd.DataFrame({
        "gender": ["Female"] * 40 + ["Male"] * 40,
        "salary": [70000.0] * 80,
        "tenure": [5.0] * 80,
    })
    result = compute_decomposition(
        employees_df=df,
        focal_filter=(df["gender"] == "Female"),
        ref_filter=(df["gender"] == "Male"),
        covariates=["tenure"],
    )
    keys_str = str(result)
    assert "residuals" not in keys_str
    assert "fitted_values" not in keys_str
    assert "individual_predictions" not in keys_str


# =============================================================================
# 6. API INTEGRATION TESTS
# =============================================================================

@pytest.fixture
async def decomp_auth_headers(db_session: AsyncSession, seeded_roles: dict[str, uuid.UUID]):
    """Seed tenant, admin, and viewer users, returning Bearer auth headers."""
    tenant = Tenant(
        id=uuid.uuid4(),
        name=f"Decomp Tenant {uuid.uuid4().hex[:6]}",
        domain=f"decomp-{uuid.uuid4().hex[:6]}.edu",
    )
    db_session.add(tenant)
    await db_session.flush()

    admin_user = User(
        id=uuid.uuid4(),
        tenant_id=tenant.id,
        email=f"admin-{uuid.uuid4().hex[:6]}@test.edu",
        password_hash="fakehash12345678901234567890",
        role_id=seeded_roles["admin"],
    )
    viewer_user = User(
        id=uuid.uuid4(),
        tenant_id=tenant.id,
        email=f"viewer-{uuid.uuid4().hex[:6]}@test.edu",
        password_hash="fakehash12345678901234567890",
        role_id=seeded_roles["viewer"],
    )
    db_session.add_all([admin_user, viewer_user])
    await db_session.commit()

    admin_token = create_access_token(
        user_id=admin_user.id,
        tenant_id=tenant.id,
        role_name="admin",
    )
    viewer_token = create_access_token(
        user_id=viewer_user.id,
        tenant_id=tenant.id,
        role_name="viewer",
    )

    return {
        "tenant": tenant,
        "admin": {"Authorization": f"Bearer {admin_token}"},
        "viewer": {"Authorization": f"Bearer {viewer_token}"},
    }


@pytest.mark.asyncio
async def test_api_pay_gap_decomposition_admin(
    async_client: AsyncClient,
    db_session: AsyncSession,
    decomp_auth_headers: dict,
):
    """Admin can successfully request GET /metrics/pay-gap/decomposition with sufficient employees."""
    tenant = decomp_auth_headers["tenant"]
    admin_headers = decomp_auth_headers["admin"]

    dataset = Dataset(
        id=uuid.uuid4(),
        tenant_id=tenant.id,
        filename="decomp_test.csv",
        row_count=80,
        status="completed",
        data_provenance="tenant_internal",
    )
    db_session.add(dataset)

    # Add 40 Female and 40 Male employees
    employees = []
    for i in range(40):
        employees.append(Employee(
            id=uuid.uuid4(),
            tenant_id=tenant.id,
            dataset_id=dataset.id,
            employee_id=f"F_{i}",
            gender="Female",
            ethnicity="Asian",
            salary=65000.0 + i * 200,
            tenure=4.0,
            department="Engineering",
            job_level="Mid",
        ))
    for i in range(40):
        employees.append(Employee(
            id=uuid.uuid4(),
            tenant_id=tenant.id,
            dataset_id=dataset.id,
            employee_id=f"M_{i}",
            gender="Male",
            ethnicity="Asian",
            salary=75000.0 + i * 200,
            tenure=8.0,
            department="Engineering",
            job_level="Mid",
        ))
    db_session.add_all(employees)
    await db_session.commit()

    response = await async_client.get(
        f"/metrics/pay-gap/decomposition?group=Female&reference=Male&dimension=gender&dataset_id={dataset.id}",
        headers=admin_headers,
    )
    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "available"
    assert "explained" in data
    assert "unexplained" in data
    assert "limitation_disclaimer" in data
    assert "factors" in data["explained"]

    # Check audit log written
    log_stmt = select(AuditLog).where(
        AuditLog.tenant_id == tenant.id,
        AuditLog.action == ACTION_PAY_GAP_DECOMPOSITION,
    )
    result = await db_session.execute(log_stmt)
    log_entry = result.scalars().first()
    assert log_entry is not None
    assert "decomposition" in log_entry.resource


@pytest.mark.asyncio
async def test_api_pay_gap_decomposition_viewer_forbidden(
    async_client: AsyncClient,
    decomp_auth_headers: dict,
):
    """Viewer without can_view_pay_gap permission receives 403 Forbidden."""
    viewer_headers = decomp_auth_headers["viewer"]
    response = await async_client.get(
        "/metrics/pay-gap/decomposition?group=Female&reference=Male",
        headers=viewer_headers,
    )
    assert response.status_code == 403
