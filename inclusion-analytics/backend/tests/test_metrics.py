"""
Test suite for Phase 2: Core Inclusion Metrics Service & Recompute Pipeline.

Features:
- Hand-crafted 30-employee fixture with verbatim hand-calculated expected values.
- Edge case coverage: missing salary, single-member group, all/none promoted, division-by-zero.
- Multi-tenant isolation verification: Tenant A recomputation never touches Tenant B data.
"""
from __future__ import annotations

import uuid
import pandas as pd
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dataset import Dataset
from app.models.employee import Employee
from app.models.metric import (
    MetricAttrition,
    MetricPayGap,
    MetricPromotionGap,
    MetricRepresentation,
)
from app.models.tenant import Tenant
from app.services.metrics_service import (
    calculate_attrition,
    calculate_pay_gap,
    calculate_promotion_gap,
    calculate_representation,
    recompute_metrics,
)


@pytest.fixture
def handcrafted_30_employees_df() -> pd.DataFrame:
    """
    Hand-crafted 30-employee dataset across 2 departments (Engineering: 20, Marketing: 10).

    DEMOGRAPHIC TOTALS:
    - Gender: Female=12 (40.0%), Male=15 (50.0%), Non-binary=3 (10.0%)
    - Ethnicity: Asian=10 (33.3333%), Black=8 (26.6667%), White=12 (40.0%)

    DEPARTMENT 1: Engineering (20 employees)
    - Female: 6 employees (30.0% of dept, vs 40.0% of inst -> Rep Ratio = 0.30/0.40 = 0.7500)
    - Male: 12 employees (60.0% of dept, vs 50.0% of inst -> Rep Ratio = 0.60/0.50 = 1.2000)
    - Non-binary: 2 employees (10.0% of dept, vs 10.0% of inst -> Rep Ratio = 0.10/0.10 = 1.0000)

    Promotions in Engineering (6 total promoted):
    - Female: 1 promoted out of 6 -> Rate = 16.6667%
    - Reference (14 non-Female): 5 promoted out of 14 -> Rate = 35.7143%
    - Promotion Gap (Female): 16.6667% - 35.7143% = -19.0476 percentage points

    Salaries in Engineering:
    - Senior (10 employees: 3 Female, 6 Male, 1 Non-binary):
      - Female salaries: [110000, 120000, 130000] -> Median = 120,000
      - Reference salaries (7 non-Female): [130000, 135000, 140000, 140000, 145000, 150000, 160000] -> Median = 140,000
      - Within-Level Pay Gap: (140,000 - 120,000) / 140,000 * 100% = 14.2857%
    - Junior (10 employees: 3 Female, 6 Male, 1 Non-binary):
      - Female salaries: [70000, 75000, 80000] -> Median = 75,000
      - Reference salaries (7 non-Female): [80000, 82000, 85000, 85000, 88000, 90000, 95000] -> Median = 85,000
      - Within-Level Pay Gap: (85,000 - 75,000) / 85,000 * 100% = 11.7647%
    - Unadjusted Department Pay Gap (Female vs Reference in Engineering):
      - Female (6): [70000, 75000, 80000, 110000, 120000, 130000] -> Median = (80000+110000)/2 = 95,000
      - Reference (14): 7 Juniors [80k..95k] + 7 Seniors [130k..160k] -> Median = (95000+130000)/2 = 112,500
      - Unadjusted Pay Gap: (112,500 - 95,000) / 112,500 * 100% = 15.5556%

    Attrition in Engineering (3 total attrited):
    - Female: 2 attrited out of 6 -> Rate = 33.3333%
    - Reference (14 non-Female): 1 attrited out of 14 -> Rate = 7.1429%

    DEPARTMENT 2: Marketing (10 employees) - EDGE CASES:
    - Missing salaries: All 10 employees have salary = None.
    - Single-member group: Non-binary has exactly 1 employee.
    - Zero promotions: promoted_flag = False for all 10 employees (gap = 0.0 pp).
    """
    rows = []

    # ─────────────────────────────────────────────────────────────────────────
    # ENGINEERING (20 employees)
    # ─────────────────────────────────────────────────────────────────────────
    # Senior Level (10 employees)
    # 3 Female Seniors:
    rows.append({"employee_id": "ENG-S-F1", "department": "Engineering", "gender": "Female", "ethnicity": "Asian", "tenure": 5.0, "job_level": "Senior", "salary": 110000.0, "promoted_flag": True, "attrited_flag": False})
    rows.append({"employee_id": "ENG-S-F2", "department": "Engineering", "gender": "Female", "ethnicity": "White", "tenure": 6.0, "job_level": "Senior", "salary": 120000.0, "promoted_flag": False, "attrited_flag": True})
    rows.append({"employee_id": "ENG-S-F3", "department": "Engineering", "gender": "Female", "ethnicity": "Black", "tenure": 7.0, "job_level": "Senior", "salary": 130000.0, "promoted_flag": False, "attrited_flag": False})

    # 6 Male Seniors:
    rows.append({"employee_id": "ENG-S-M1", "department": "Engineering", "gender": "Male", "ethnicity": "Asian", "tenure": 5.5, "job_level": "Senior", "salary": 130000.0, "promoted_flag": True, "attrited_flag": False})
    rows.append({"employee_id": "ENG-S-M2", "department": "Engineering", "gender": "Male", "ethnicity": "Asian", "tenure": 6.0, "job_level": "Senior", "salary": 135000.0, "promoted_flag": True, "attrited_flag": False})
    rows.append({"employee_id": "ENG-S-M3", "department": "Engineering", "gender": "Male", "ethnicity": "White", "tenure": 6.5, "job_level": "Senior", "salary": 140000.0, "promoted_flag": True, "attrited_flag": False})
    rows.append({"employee_id": "ENG-S-M4", "department": "Engineering", "gender": "Male", "ethnicity": "White", "tenure": 7.0, "job_level": "Senior", "salary": 145000.0, "promoted_flag": False, "attrited_flag": True})
    rows.append({"employee_id": "ENG-S-M5", "department": "Engineering", "gender": "Male", "ethnicity": "Black", "tenure": 7.5, "job_level": "Senior", "salary": 150000.0, "promoted_flag": False, "attrited_flag": False})
    rows.append({"employee_id": "ENG-S-M6", "department": "Engineering", "gender": "Male", "ethnicity": "Black", "tenure": 8.0, "job_level": "Senior", "salary": 160000.0, "promoted_flag": False, "attrited_flag": False})

    # 1 Non-binary Senior:
    rows.append({"employee_id": "ENG-S-NB1", "department": "Engineering", "gender": "Non-binary", "ethnicity": "Asian", "tenure": 5.0, "job_level": "Senior", "salary": 140000.0, "promoted_flag": True, "attrited_flag": False})

    # Junior Level (10 employees)
    # 3 Female Juniors:
    rows.append({"employee_id": "ENG-J-F1", "department": "Engineering", "gender": "Female", "ethnicity": "Asian", "tenure": 1.0, "job_level": "Junior", "salary": 70000.0, "promoted_flag": False, "attrited_flag": True})
    rows.append({"employee_id": "ENG-J-F2", "department": "Engineering", "gender": "Female", "ethnicity": "White", "tenure": 2.0, "job_level": "Junior", "salary": 75000.0, "promoted_flag": False, "attrited_flag": False})
    rows.append({"employee_id": "ENG-J-F3", "department": "Engineering", "gender": "Female", "ethnicity": "Black", "tenure": 2.5, "job_level": "Junior", "salary": 80000.0, "promoted_flag": False, "attrited_flag": False})

    # 6 Male Juniors:
    rows.append({"employee_id": "ENG-J-M1", "department": "Engineering", "gender": "Male", "ethnicity": "Asian", "tenure": 1.5, "job_level": "Junior", "salary": 80000.0, "promoted_flag": True, "attrited_flag": False})
    rows.append({"employee_id": "ENG-J-M2", "department": "Engineering", "gender": "Male", "ethnicity": "Asian", "tenure": 2.0, "job_level": "Junior", "salary": 82000.0, "promoted_flag": False, "attrited_flag": False})
    rows.append({"employee_id": "ENG-J-M3", "department": "Engineering", "gender": "Male", "ethnicity": "White", "tenure": 2.2, "job_level": "Junior", "salary": 85000.0, "promoted_flag": False, "attrited_flag": False})
    rows.append({"employee_id": "ENG-J-M4", "department": "Engineering", "gender": "Male", "ethnicity": "White", "tenure": 2.8, "job_level": "Junior", "salary": 88000.0, "promoted_flag": False, "attrited_flag": False})
    rows.append({"employee_id": "ENG-J-M5", "department": "Engineering", "gender": "Male", "ethnicity": "Black", "tenure": 3.0, "job_level": "Junior", "salary": 90000.0, "promoted_flag": False, "attrited_flag": False})
    rows.append({"employee_id": "ENG-J-M6", "department": "Engineering", "gender": "Male", "ethnicity": "Black", "tenure": 3.2, "job_level": "Junior", "salary": 95000.0, "promoted_flag": False, "attrited_flag": False})

    # 1 Non-binary Junior:
    rows.append({"employee_id": "ENG-J-NB1", "department": "Engineering", "gender": "Non-binary", "ethnicity": "White", "tenure": 1.8, "job_level": "Junior", "salary": 85000.0, "promoted_flag": False, "attrited_flag": False})

    # ─────────────────────────────────────────────────────────────────────────
    # MARKETING (10 employees) — Edge Cases
    # ─────────────────────────────────────────────────────────────────────────
    # 6 Female Marketers (all salary=None, promoted=False):
    rows.append({"employee_id": "MKT-1", "department": "Marketing", "gender": "Female", "ethnicity": "Asian", "tenure": 3.0, "job_level": "Senior", "salary": None, "promoted_flag": False, "attrited_flag": False})
    rows.append({"employee_id": "MKT-2", "department": "Marketing", "gender": "Female", "ethnicity": "Asian", "tenure": 4.0, "job_level": "Senior", "salary": None, "promoted_flag": False, "attrited_flag": False})
    rows.append({"employee_id": "MKT-3", "department": "Marketing", "gender": "Female", "ethnicity": "Asian", "tenure": 2.0, "job_level": "Junior", "salary": None, "promoted_flag": False, "attrited_flag": False})
    rows.append({"employee_id": "MKT-4", "department": "Marketing", "gender": "Female", "ethnicity": "White", "tenure": 1.5, "job_level": "Junior", "salary": None, "promoted_flag": False, "attrited_flag": True})
    rows.append({"employee_id": "MKT-5", "department": "Marketing", "gender": "Female", "ethnicity": "White", "tenure": 2.5, "job_level": "Junior", "salary": None, "promoted_flag": False, "attrited_flag": False})
    rows.append({"employee_id": "MKT-6", "department": "Marketing", "gender": "Female", "ethnicity": "Black", "tenure": 3.5, "job_level": "Senior", "salary": None, "promoted_flag": False, "attrited_flag": False})

    # 3 Male Marketers:
    rows.append({"employee_id": "MKT-7", "department": "Marketing", "gender": "Male", "ethnicity": "White", "tenure": 3.0, "job_level": "Senior", "salary": None, "promoted_flag": False, "attrited_flag": False})
    rows.append({"employee_id": "MKT-8", "department": "Marketing", "gender": "Male", "ethnicity": "White", "tenure": 2.0, "job_level": "Junior", "salary": None, "promoted_flag": False, "attrited_flag": False})
    rows.append({"employee_id": "MKT-9", "department": "Marketing", "gender": "Male", "ethnicity": "Black", "tenure": 1.0, "job_level": "Junior", "salary": None, "promoted_flag": False, "attrited_flag": False})

    # 1 Non-binary Marketer (single-member group in Marketing):
    rows.append({"employee_id": "MKT-10", "department": "Marketing", "gender": "Non-binary", "ethnicity": "Black", "tenure": 4.0, "job_level": "Senior", "salary": None, "promoted_flag": False, "attrited_flag": False})

    return pd.DataFrame(rows)


# =============================================================================
# 1. REPRESENTATION RATIO TESTS
# =============================================================================

def test_representation_ratio_exact_hand_calculations(handcrafted_30_employees_df):
    tenant_id = uuid.uuid4()
    dataset_id = uuid.uuid4()

    metrics = calculate_representation(
        handcrafted_30_employees_df,
        tenant_id=tenant_id,
        dataset_id=dataset_id,
        include_intersectional=True,
    )
    assert len(metrics) > 0

    # Look up Female in Engineering
    f_eng = next(
        m for m in metrics
        if m.dimension == "gender" and m.group_key == "Female" and m.department == "Engineering" and m.job_level is None
    )
    # Hand calculation: Dept share = 6/20 (0.30), Inst share = 12/30 (0.40) -> Ratio = 0.30/0.40 = 0.7500
    assert f_eng.group_size == 6
    assert f_eng.value == 0.7500
    assert f_eng.reference_value == 0.4000
    assert f_eng.details["group_share"] == 0.3000

    # Look up Male in Engineering
    m_eng = next(
        m for m in metrics
        if m.dimension == "gender" and m.group_key == "Male" and m.department == "Engineering" and m.job_level is None
    )
    # Hand calculation: Dept share = 12/20 (0.60), Inst share = 15/30 (0.50) -> Ratio = 0.60/0.50 = 1.2000
    assert m_eng.group_size == 12
    assert m_eng.value == 1.2000

    # Look up Female in Marketing
    f_mkt = next(
        m for m in metrics
        if m.dimension == "gender" and m.group_key == "Female" and m.department == "Marketing" and m.job_level is None
    )
    # Hand calculation: Dept share = 6/10 (0.60), Inst share = 12/30 (0.40) -> Ratio = 0.60/0.40 = 1.5000
    assert f_mkt.group_size == 6
    assert f_mkt.value == 1.5000

    # Intersectional compound: Female:Asian in Engineering
    # 2 Female Asians in Engineering (out of 20 = 10%)
    # Inst Female:Asian = 5 out of 30 = 16.6667%
    # Expected Ratio: (2/20) / (5/30) = 0.10 / (1/6) = 0.6000
    fa_eng = next(
        m for m in metrics
        if m.dimension == "intersectional" and m.group_key == "Female:Asian" and m.department == "Engineering" and m.job_level is None
    )
    assert fa_eng.group_size == 2
    assert fa_eng.value == 0.6000


# =============================================================================
# 2. PROMOTION GAP TESTS
# =============================================================================

def test_promotion_gap_exact_hand_calculations(handcrafted_30_employees_df):
    tenant_id = uuid.uuid4()
    dataset_id = uuid.uuid4()

    metrics = calculate_promotion_gap(
        handcrafted_30_employees_df,
        tenant_id=tenant_id,
        dataset_id=dataset_id,
    )
    assert len(metrics) > 0

    # Female in Engineering
    # Promoted Female = 1 / 6 (16.6667%)
    # Promoted Ref (14 non-Female) = 5 / 14 (35.7143%)
    # Gap = 16.6667 - 35.7143 = -19.0476 percentage points
    f_promo = next(
        m for m in metrics
        if m.dimension == "gender" and m.group_key == "Female" and m.department == "Engineering"
    )
    assert f_promo.group_size == 6
    assert f_promo.value == -19.0476
    assert f_promo.reference_value == 35.7143
    assert f_promo.details["group_promotions"] == 1
    assert f_promo.details["ref_promotions"] == 5

    # Marketing edge case: Zero promotions across all 10 employees
    # Both group and ref rates are 0.0 -> Gap must be 0.0, never NaN or crash
    mkt_promo = next(
        m for m in metrics
        if m.dimension == "gender" and m.group_key == "Female" and m.department == "Marketing"
    )
    assert mkt_promo.value == 0.0
    assert mkt_promo.reference_value == 0.0


# =============================================================================
# 3. PAY GAP TESTS (UNADJUSTED & WITHIN-JOB-LEVEL)
# =============================================================================

def test_pay_gap_exact_hand_calculations(handcrafted_30_employees_df):
    tenant_id = uuid.uuid4()
    dataset_id = uuid.uuid4()

    metrics = calculate_pay_gap(
        handcrafted_30_employees_df,
        tenant_id=tenant_id,
        dataset_id=dataset_id,
    )
    assert len(metrics) > 0

    # 1. Within-Level Senior Female in Engineering
    # Female median: 120,000. Ref median: 140,000.
    # Gap: (140,000 - 120,000) / 140,000 * 100% = 14.2857%
    f_senior = next(
        m for m in metrics
        if m.dimension == "gender" and m.group_key == "Female" and m.department == "Engineering" and m.job_level == "Senior"
    )
    assert f_senior.value == 14.2857
    assert f_senior.reference_value == 140000.0
    assert f_senior.details["group_median"] == 120000.0

    # 2. Within-Level Junior Female in Engineering
    # Female median: 75,000. Ref median: 85,000.
    # Gap: (85,000 - 75,000) / 85,000 * 100% = 11.7647%
    f_junior = next(
        m for m in metrics
        if m.dimension == "gender" and m.group_key == "Female" and m.department == "Engineering" and m.job_level == "Junior"
    )
    assert f_junior.value == 11.7647
    assert f_junior.reference_value == 85000.0
    assert f_junior.details["group_median"] == 75000.0

    # 3. Unadjusted Department-wide Female in Engineering
    # Female median: 95,000. Ref median: 112,500.
    # Gap: (112,500 - 95,000) / 112,500 * 100% = 15.5556%
    f_unadjusted = next(
        m for m in metrics
        if m.dimension == "gender" and m.group_key == "Female" and m.department == "Engineering" and m.job_level is None
    )
    assert f_unadjusted.value == 15.5556
    assert f_unadjusted.reference_value == 112500.0
    assert f_unadjusted.details["group_median"] == 95000.0

    # 4. Missing salary edge case in Marketing
    # All employees in Marketing have salary = None
    mkt_pay = [m for m in metrics if m.department == "Marketing"]
    assert len(mkt_pay) > 0
    for m in mkt_pay:
        assert m.value is None
        assert m.reference_value is None
        assert m.details["status"] in {"missing_salary", "insufficient_data"}


# =============================================================================
# 4. ATTRITION RATE TESTS
# =============================================================================

def test_attrition_rate_exact_hand_calculations(handcrafted_30_employees_df):
    tenant_id = uuid.uuid4()
    dataset_id = uuid.uuid4()

    metrics = calculate_attrition(
        handcrafted_30_employees_df,
        tenant_id=tenant_id,
        dataset_id=dataset_id,
    )
    assert len(metrics) > 0

    # Female in Engineering
    # 2 leavers out of 6 -> Rate = 33.3333%
    # Ref: 1 leaver out of 14 -> Rate = 7.1429%
    f_att = next(
        m for m in metrics
        if m.dimension == "gender" and m.group_key == "Female" and m.department == "Engineering"
    )
    assert f_att.group_size == 6
    assert f_att.value == 33.3333
    assert f_att.reference_value == 7.1429
    assert f_att.details["leavers"] == 2
    assert f_att.details["ref_leavers"] == 1


# =============================================================================
# 5. MULTI-TENANT ISOLATION & IDEMPOTENT RECOMPUTE PIPELINE TESTS
# =============================================================================

@pytest.mark.asyncio
async def test_recompute_metrics_multi_tenant_isolation(
    db_session,
    handcrafted_30_employees_df,
):
    """
    Verify that:
    1. recompute_metrics computes and stores rows for Tenant A.
    2. Tenant A's metrics NEVER contain or touch Tenant B data.
    3. Re-running recompute_metrics is completely idempotent (replaces same rows without duplicates).
    """
    # 1. Create Tenant A and Tenant B
    tenant_a = Tenant(id=uuid.uuid4(), name="Alpha University", domain=f"alpha-{uuid.uuid4().hex[:6]}.edu")
    tenant_b = Tenant(id=uuid.uuid4(), name="Beta Institute", domain=f"beta-{uuid.uuid4().hex[:6]}.edu")
    db_session.add_all([tenant_a, tenant_b])
    await db_session.flush()

    # 2. Create Datasets for both tenants
    dataset_a = Dataset(id=uuid.uuid4(), tenant_id=tenant_a.id, filename="data_a.csv", status="completed")
    dataset_b = Dataset(id=uuid.uuid4(), tenant_id=tenant_b.id, filename="data_b.csv", status="completed")
    db_session.add_all([dataset_a, dataset_b])
    await db_session.flush()

    # 3. Insert 30 employees for Tenant A
    for _, row in handcrafted_30_employees_df.iterrows():
        emp_a = Employee(
            id=uuid.uuid4(),
            tenant_id=tenant_a.id,
            dataset_id=dataset_a.id,
            employee_id=f"A-{row['employee_id']}",
            department=row["department"],
            gender=row["gender"],
            ethnicity=row["ethnicity"],
            tenure=row["tenure"],
            job_level=row["job_level"],
            salary=row["salary"],
            promoted_flag=row["promoted_flag"],
            attrited_flag=row["attrited_flag"],
        )
        db_session.add(emp_a)

    # 4. Insert 5 distinct employees for Tenant B (all in "Research", all Male, all $200k)
    for i in range(5):
        emp_b = Employee(
            id=uuid.uuid4(),
            tenant_id=tenant_b.id,
            dataset_id=dataset_b.id,
            employee_id=f"B-RES-{i}",
            department="Research",
            gender="Male",
            ethnicity="White",
            tenure=4.0,
            job_level="Senior",
            salary=200000.0,
            promoted_flag=True,
            attrited_flag=False,
        )
        db_session.add(emp_b)

    await db_session.flush()

    # 5. Run recompute_metrics for Tenant A ONLY
    res_a1 = await recompute_metrics(
        tenant_id=tenant_a.id,
        dataset_id=dataset_a.id,
        db=db_session,
    )
    assert res_a1["total"] > 0

    # 6. Verify Tenant A metrics are stored
    stmt_rep_a = select(MetricRepresentation).where(MetricRepresentation.tenant_id == tenant_a.id)
    rep_a = (await db_session.execute(stmt_rep_a)).scalars().all()
    assert len(rep_a) == res_a1["representation"]

    # 7. PROVE ISOLATION: Tenant B has ZERO metric records
    stmt_b = select(MetricRepresentation).where(MetricRepresentation.tenant_id == tenant_b.id)
    assert len((await db_session.execute(stmt_b)).scalars().all()) == 0

    stmt_b_pay = select(MetricPayGap).where(MetricPayGap.tenant_id == tenant_b.id)
    assert len((await db_session.execute(stmt_b_pay)).scalars().all()) == 0

    # 8. PROVE IDEMPOTENCY: Re-running recompute for Tenant A does NOT duplicate rows
    res_a2 = await recompute_metrics(
        tenant_id=tenant_a.id,
        dataset_id=dataset_a.id,
        db=db_session,
    )
    assert res_a2["total"] == res_a1["total"]

    rep_a_after = (await db_session.execute(stmt_rep_a)).scalars().all()
    assert len(rep_a_after) == len(rep_a)


@pytest.mark.asyncio
async def test_metrics_summary_endpoint_admin_and_viewer(async_client, db_session: AsyncSession) -> None:
    """Verify GET /metrics/summary returns valid institutional KPI summary and enforces pay gap privacy."""
    from scripts.seed import DEMO_ADMIN_PASSWORD, DEMO_VIEWER_PASSWORD, seed

    # 0. Seed test database
    await seed(db_session)

    # 1. Login as Admin
    login_admin = await async_client.post(
        "/auth/login",
        json={"email": "admin@demo.com", "password": DEMO_ADMIN_PASSWORD},
    )
    assert login_admin.status_code == 200
    admin_token = login_admin.json()["access_token"]

    # 2. Admin calls /metrics/summary
    res_admin = await async_client.get(
        "/metrics/summary",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res_admin.status_code == 200
    data_admin = res_admin.json()
    assert data_admin["tenant_name"] == "Demo University"
    assert "metrics" in data_admin
    assert data_admin["metrics"]["pay_gap"]["isSuppressed"] is False
    assert data_admin["metrics"]["representation"]["id"] == "representation"

    # 3. Login as Viewer
    login_viewer = await async_client.post(
        "/auth/login",
        json={"email": "viewer@demo.com", "password": DEMO_VIEWER_PASSWORD},
    )
    assert login_viewer.status_code == 200
    viewer_token = login_viewer.json()["access_token"]

    # 4. Viewer calls /metrics/summary (pay gap must be suppressed)
    res_viewer = await async_client.get(
        "/metrics/summary",
        headers={"Authorization": f"Bearer {viewer_token}"},
    )
    assert res_viewer.status_code == 200
    data_viewer = res_viewer.json()
    assert data_viewer["metrics"]["pay_gap"]["isSuppressed"] is True
    assert data_viewer["metrics"]["pay_gap"]["value"] == "Restricted"
    assert data_viewer["metrics"]["pay_gap"]["rawValue"] is None

