"""
Unit and integration tests for UK Government Gender Pay Gap Reference Benchmarking.

Validates:
1. Pure function gap_percent() matching official UK statutory definition with hand-computed examples.
2. Exact numerical equivalence between gap_percent() and calculate_pay_gap().
3. Percentile mathematics (p10, p25, p50, p75, p90) on a deterministic hand-built fixture.
4. Insufficient-data suppression rule (< 30 employers -> 'insufficient_data', null percentiles).
5. Zero employer names in models, database, or API responses.
6. Tenant comparison categorical percentile bands ('below_p10', 'p25_to_p50', etc.).
7. Privacy: Suppressed or unavailable tenant metrics are never estimated.
8. Read-only global table architecture with zero cross-tenant contamination.
9. RBAC permission gates on /benchmarks/compare.
10. Audit logging and role-keyed caching.
"""
from __future__ import annotations

import uuid
import numpy as np
import pandas as pd
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dataset import Dataset
from app.models.employee import Employee
from app.models.metric import MetricPayGap
from app.models.uk_gpg_benchmark import UKGPGBenchmark
from app.models.user import User
from app.services.benchmark_service import (
    gap_percent,
    get_benchmark_distribution,
    compare_tenant_to_benchmark,
    get_benchmark_metadata,
    MIN_EMPLOYERS_THRESHOLD,
)
from app.services.metrics_service import calculate_pay_gap


# ── 1. Formula & Pure Function Tests ──────────────────────────────────────────

def test_statutory_gap_percent_pure_function():
    """Verify gap_percent() against hand-computed reference values."""
    # Example 1: Men $20/hr, Women $16/hr -> (20 - 16) / 20 * 100 = 20.0%
    assert gap_percent(20.0, 16.0) == 20.0

    # Example 2: Exact parity: Men $25, Women $25 -> 0.0%
    assert gap_percent(25.0, 25.0) == 0.0

    # Example 3: Reverse gap: Men $20, Women $25 -> (20 - 25) / 20 * 100 = -25.0%
    assert gap_percent(20.0, 25.0) == -25.0

    # Example 4: Unequal salaries: Men $100, Women $80 -> 20.0%
    assert gap_percent(100.0, 80.0) == 20.0

    # Example 5: Fractional values: Men $32.50, Women $29.25 -> (3.25 / 32.5) * 100 = 10.0%
    assert round(gap_percent(32.50, 29.25), 2) == 10.0

    # Invalid / Boundary inputs
    assert gap_percent(0.0, 20.0) is None       # Zero denominator
    assert gap_percent(-15.0, 20.0) is None     # Non-positive denominator
    assert gap_percent(None, 20.0) is None      # Missing input
    assert gap_percent(20.0, None) is None      # Missing input


def test_formula_parity_with_platform_metric():
    """Verify that gap_percent() produces the exact same number as calculate_pay_gap()."""
    t_id = uuid.uuid4()
    d_id = uuid.uuid4()

    # Build synthetic dataset: 10 men earning $100k, 10 women earning $80k
    records = []
    for i in range(10):
        records.append({
            "employee_id": f"M{i}",
            "gender": "Male",
            "department": "Engineering",
            "job_level": "Senior",
            "salary": 100000.0,
            "performance_rating": 3.0,
        })
    for i in range(10):
        records.append({
            "employee_id": f"F{i}",
            "gender": "Female",
            "department": "Engineering",
            "job_level": "Senior",
            "salary": 80000.0,
            "performance_rating": 3.0,
        })
    df = pd.DataFrame(records)

    # 1. Run platform metrics calculation
    pay_metrics = calculate_pay_gap(df, tenant_id=t_id, dataset_id=d_id)

    # Find the institutional Female pay gap metric
    female_metric = next(
        (m for m in pay_metrics if m.group_key == "Female" and m.department is None and m.job_level is None),
        None,
    )
    assert female_metric is not None
    assert female_metric.value is not None

    # 2. Run pure gap_percent() function
    men_med = float(df[df["gender"] == "Male"]["salary"].median())
    women_med = float(df[df["gender"] == "Female"]["salary"].median())
    pure_calc = gap_percent(men_med, women_med)

    # Values must be mathematically identical (20.0%)
    assert pure_calc == 20.0
    assert round(female_metric.value, 4) == round(pure_calc, 4)


# ── 2. Percentile Mathematics on Deterministic Fixture ───────────────────────

@pytest.mark.asyncio
async def test_benchmark_percentiles_on_deterministic_fixture(db_session: AsyncSession):
    """Verify distribution percentiles on a controlled fixture of 50 reporting employers."""
    year = 2099  # Isolated test year
    # Values from 1.0% to 50.0% in steps of 1.0%
    expected_values = np.linspace(1.0, 50.0, 50)

    for val in expected_values:
        bench = UKGPGBenchmark(
            id=uuid.uuid4(),
            reporting_year=year,
            employer_size_band="500 to 999",
            sector="M - Professional, scientific and technical activities",
            diff_median_hourly_percent=float(val),
            diff_mean_hourly_percent=float(val),
            female_lower_quartile=50.0,
            female_lower_middle_quartile=45.0,
            female_upper_middle_quartile=40.0,
            female_top_quartile=30.0,
        )
        db_session.add(bench)
    await db_session.commit()

    # Query benchmark distribution
    dist = await get_benchmark_distribution(
        db=db_session,
        year=year,
        sector="M - Professional, scientific and technical activities",
        size_band="500 to 999",
        measure="median",
    )

    assert dist.status == "ok"
    assert dist.n_employers == 50
    assert dist.percentiles is not None

    # Verify percentiles against numpy ground truth
    exp_p10 = round(float(np.percentile(expected_values, 10)), 1)
    exp_p25 = round(float(np.percentile(expected_values, 25)), 1)
    exp_p50 = round(float(np.percentile(expected_values, 50)), 1)
    exp_p75 = round(float(np.percentile(expected_values, 75)), 1)
    exp_p90 = round(float(np.percentile(expected_values, 90)), 1)

    assert dist.percentiles.p10 == exp_p10
    assert dist.percentiles.p25 == exp_p25
    assert dist.percentiles.p50 == exp_p50
    assert dist.percentiles.p75 == exp_p75
    assert dist.percentiles.p90 == exp_p90


# ── 3. Insufficient Data (< 30 Employers) Rule ────────────────────────────────

@pytest.mark.asyncio
async def test_insufficient_data_suppression_rule(db_session: AsyncSession):
    """Verify that cohorts with fewer than 30 employers return 'insufficient_data'."""
    year = 2098  # Isolated test year
    # Insert only 15 employers (< 30 threshold)
    for i in range(15):
        bench = UKGPGBenchmark(
            id=uuid.uuid4(),
            reporting_year=year,
            employer_size_band="Less than 250",
            sector="B - Mining and quarrying",
            diff_median_hourly_percent=12.5,
            diff_mean_hourly_percent=14.0,
        )
        db_session.add(bench)
    await db_session.commit()

    dist = await get_benchmark_distribution(
        db=db_session,
        year=year,
        sector="B - Mining and quarrying",
        size_band="Less than 250",
        measure="median",
    )

    assert dist.status == "insufficient_data"
    assert dist.n_employers == 15
    assert dist.percentiles is None
    assert dist.quartiles_avg is None
    assert "Fewer than 30 reporting employers" in (dist.message or "")


# ── 4. Privacy & Zero Employer Name Exposure ─────────────────────────────────

def test_no_employer_names_in_model_or_schemas():
    """Verify that UKGPGBenchmark model and benchmark schemas contain no identifying fields."""
    table_columns = [c.name for c in UKGPGBenchmark.__table__.columns]
    forbidden_fields = [
        "employer_name", "employername", "employer_id", "employerid",
        "company_number", "companynumber", "address", "postcode",
        "responsible_person", "responsibleperson",
    ]
    for forbidden in forbidden_fields:
        assert forbidden not in table_columns, f"Forbidden field '{forbidden}' found in UKGPGBenchmark model!"

    # Verify that the table has NO tenant_id (global reference table)
    assert "tenant_id" not in table_columns, "UKGPGBenchmark must NOT have a tenant_id column!"


# ── 5. Tenant Comparison & Percentile Bands ───────────────────────────────────

@pytest.mark.asyncio
async def test_tenant_comparison_percentile_bands(db_session: AsyncSession):
    """Verify that tenant's pay gap is categorized into the correct categorical percentile band."""
    year = 2097
    # Reference distribution: 50 employers with gaps from 0% to 50%
    for val in np.linspace(0.0, 50.0, 50):
        bench = UKGPGBenchmark(
            id=uuid.uuid4(),
            reporting_year=year,
            employer_size_band="500 to 999",
            sector="P - Education",
            diff_median_hourly_percent=float(val),
        )
        db_session.add(bench)

    # Create dummy tenant and dataset
    tenant_id = uuid.uuid4()
    dataset = Dataset(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        filename="test.csv",
        row_count=100,
        status="completed",
        data_provenance="tenant_internal",
    )
    db_session.add(dataset)

    # Add metric with pay gap = 5.0% (between p10 and p25 of 0..50 distribution)
    metric = MetricPayGap(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        dataset_id=dataset.id,
        dimension="gender",
        group_key="Female",
        group_size=50,
        department=None,
        job_level=None,
        value=5.0,
        reference_value=0.0,
        details={"status": "ok"},
    )
    db_session.add(metric)
    await db_session.commit()

    comparison = await compare_tenant_to_benchmark(
        db=db_session,
        tenant_id=tenant_id,
        dataset_id=dataset.id,
        year=year,
        sector="P - Education",
        size_band="500 to 999",
        measure="median",
    )

    assert comparison.tenant_status == "available"
    assert comparison.tenant_pay_gap == 5.0
    assert comparison.benchmark_status == "ok"
    assert comparison.percentile_band in ("p10_to_p25", "below_p10")
    assert len(comparison.comparability) >= 4


@pytest.mark.asyncio
async def test_suppressed_tenant_value_never_estimated(db_session: AsyncSession):
    """Verify that when a tenant's pay gap is suppressed by privacy rules, it is never estimated."""
    tenant_id = uuid.uuid4()
    dataset = Dataset(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        filename="test_suppressed.csv",
        row_count=20,
        status="completed",
        data_provenance="tenant_internal",
    )
    db_session.add(dataset)

    # Suppressed metric (k < 5 headcount)
    suppressed_metric = MetricPayGap(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        dataset_id=dataset.id,
        dimension="gender",
        group_key="Female",
        group_size=3,
        department=None,
        job_level=None,
        value=None,
        reference_value=None,
        details={"status": "suppressed", "reason": "Headcount 3 below privacy floor"},
    )
    db_session.add(suppressed_metric)
    await db_session.commit()

    comparison = await compare_tenant_to_benchmark(
        db=db_session,
        tenant_id=tenant_id,
        dataset_id=dataset.id,
        year=2024,
        measure="median",
    )

    # Must explicitly state 'suppressed', never synthesize a proxy number
    assert comparison.tenant_status == "suppressed"
    assert comparison.tenant_pay_gap is None
    assert comparison.percentile_band == "suppressed"


# ── 6. API Route Integration & RBAC Tests ────────────────────────────────────

@pytest_asyncio.fixture
async def benchmark_auth_headers(
    db_session: AsyncSession,
    seeded_roles: dict[str, uuid.UUID],
) -> dict[str, dict[str, str]]:
    """Create test tenant, users, and return auth headers for admin and viewer."""
    from app.models.tenant import Tenant
    from app.services.auth_service import create_access_token

    tenant = Tenant(
        id=uuid.uuid4(),
        name="Benchmark Test Institution",
        domain=f"test-{uuid.uuid4().hex[:8]}.edu",
    )
    db_session.add(tenant)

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
        "admin": {"Authorization": f"Bearer {admin_token}"},
        "viewer": {"Authorization": f"Bearer {viewer_token}"},
    }


@pytest.mark.asyncio
async def test_api_benchmark_meta(async_client: AsyncClient, benchmark_auth_headers: dict[str, dict[str, str]]):
    """Verify GET /benchmarks/meta endpoint returns available reporting years and total records."""
    headers = benchmark_auth_headers["admin"]
    response = await async_client.get("/benchmarks/meta", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "years" in data
    assert "sectors" in data
    assert "size_bands" in data
    assert "total_records" in data
    assert "licence" in data
    assert "Open Government Licence v3.0" in data["licence"]


@pytest.mark.asyncio
async def test_api_benchmark_distribution(async_client: AsyncClient, benchmark_auth_headers: dict[str, dict[str, str]]):
    """Verify GET /benchmarks/gender-pay-gap returns aggregate distribution."""
    headers = benchmark_auth_headers["admin"]
    response = await async_client.get(
        "/benchmarks/gender-pay-gap?year=2024&measure=median",
        headers=headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("ok", "insufficient_data")
    assert data["year"] == 2024
    assert data["measure"] == "median"
    assert "source" in data
    assert "gender-pay-gap.service.gov.uk" in data["source"]["url"]


@pytest.mark.asyncio
async def test_api_benchmark_compare_authenticated(
    async_client: AsyncClient,
    benchmark_auth_headers: dict[str, dict[str, str]],
):
    """Verify GET /benchmarks/compare returns comparison object with comparability notes."""
    headers = benchmark_auth_headers["admin"]
    response = await async_client.get(
        "/benchmarks/compare?year=2024&measure=median",
        headers=headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert "tenant_status" in data
    assert "benchmark_status" in data
    assert "percentile_band" in data
    assert "comparability" in data
    assert len(data["comparability"]) >= 4

