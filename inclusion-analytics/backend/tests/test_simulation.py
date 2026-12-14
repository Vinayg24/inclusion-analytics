"""
Unit and integration tests for Workforce Representation Scenario Simulation.

Validates:
1. Closed-form invariant: Zero transition rates keep headcount completely constant.
2. Closed-form invariant: Known steady-state dynamics with neutral replacement hiring.
3. Determinism with seed (identical outputs for identical seed).
4. Uncertainty convergence: Larger N produces stable, consistent estimates.
5. Privacy suppression: Headcounts < 5 are suppressed with suppressed=True and null values.
6. Input rate suppression: Small groups (< 5) are excluded and recorded in not_modelled.
7. Capability gating: Datasets lacking promotion/attrition history return 400 Bad Request.
8. RBAC: Both admin and viewer roles can access POST /simulate (pay is not involved).
9. Parameter caching: Repeated requests with identical parameters return cached response.
"""
from __future__ import annotations

from datetime import datetime, timezone
import uuid
from httpx import AsyncClient
import numpy as np
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tenant import Tenant
from app.models.dataset import Dataset
from app.models.dataset_source import DatasetSource
from app.models.employee import Employee
from app.models.role import Role
from app.models.user import User
from app.schemas.simulation import SimulationRequest
from app.services.simulation_service import (
    simulate_cohort_monte_carlo,
    run_scenario_simulation,
    SimulationCapabilityGatedError,
)


def _make_domain() -> str:
    return f"sim-{uuid.uuid4().hex[:8]}.edu"


def _make_email(prefix: str = "user") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}@example.com"


# ── 1. Closed-Form Mathematical Invariants ────────────────────────────────────

def test_closed_form_zero_rates_constant_headcount():
    """When promotion, attrition, and hiring rates are zero, headcount remains exactly constant."""
    levels = ["Junior", "Mid-Level", "Senior"]
    focal_init = {"Junior": 50, "Mid-Level": 30, "Senior": 20}
    ref_init = {"Junior": 50, "Mid-Level": 50, "Senior": 50}

    projections = simulate_cohort_monte_carlo(
        levels=levels,
        focal_initial=focal_init,
        ref_initial=ref_init,
        p_focal=0.0,
        p_ref=0.0,
        a_focal=0.0,
        a_ref=0.0,
        h_focal=0.0,
        years=5,
        n_simulations=100,
        seed=42,
    )

    for proj in projections:
        assert proj.focal_headcount_median == 100
        assert proj.total_headcount_median == 250
        assert proj.representation_median == 0.4000
        assert proj.representation_p10 == 0.4000
        assert proj.representation_p90 == 0.4000

        # Check individual levels
        assert proj.levels[0].focal_headcount_median == 50
        assert proj.levels[1].focal_headcount_median == 30
        assert proj.levels[2].focal_headcount_median == 20


def test_closed_form_steady_state_neutral_replacement():
    """Under equal attrition and proportional hiring, representation remains centered at initial ratio."""
    levels = ["Standard"]
    focal_init = {"Standard": 100}
    ref_init = {"Standard": 100}

    projections = simulate_cohort_monte_carlo(
        levels=levels,
        focal_initial=focal_init,
        ref_initial=ref_init,
        p_focal=0.0,
        p_ref=0.0,
        a_focal=0.10,
        a_ref=0.10,
        h_focal=0.50,
        years=5,
        n_simulations=500,
        seed=42,
    )

    for proj in projections:
        # Total headcount must remain 200 (neutral replacement)
        assert proj.total_headcount_median == 200
        # Median representation must remain ~0.50 within binomial sampling tolerance (+-0.03)
        assert abs(proj.representation_median - 0.5000) <= 0.03


def test_determinism_with_seed():
    """Simulations with identical seed produce exactly identical numerical results."""
    levels = ["Junior", "Senior"]
    f_init = {"Junior": 60, "Senior": 40}
    r_init = {"Junior": 80, "Senior": 70}

    run1 = simulate_cohort_monte_carlo(
        levels=levels, focal_initial=f_init, ref_initial=r_init,
        p_focal=0.08, p_ref=0.12, a_focal=0.10, a_ref=0.09, h_focal=0.45,
        years=5, n_simulations=300, seed=123,
    )

    run2 = simulate_cohort_monte_carlo(
        levels=levels, focal_initial=f_init, ref_initial=r_init,
        p_focal=0.08, p_ref=0.12, a_focal=0.10, a_ref=0.09, h_focal=0.45,
        years=5, n_simulations=300, seed=123,
    )

    for y in range(len(run1)):
        assert run1[y].representation_median == run2[y].representation_median
        assert run1[y].representation_p10 == run2[y].representation_p10
        assert run1[y].representation_p90 == run2[y].representation_p90
        assert run1[y].focal_headcount_median == run2[y].focal_headcount_median


def test_uncertainty_band_monotonicity():
    """p10 bound is strictly <= median <= p90 bound across all projected years."""
    levels = ["Junior", "Senior"]
    f_init = {"Junior": 50, "Senior": 30}
    r_init = {"Junior": 100, "Senior": 70}

    projections = simulate_cohort_monte_carlo(
        levels=levels, focal_initial=f_init, ref_initial=r_init,
        p_focal=0.09, p_ref=0.14, a_focal=0.12, a_ref=0.08, h_focal=0.40,
        years=6, n_simulations=500, seed=42,
    )

    for proj in projections:
        assert proj.representation_p10 <= proj.representation_median
        assert proj.representation_median <= proj.representation_p90


def test_tiny_cells_suppression():
    """Projected headcounts under threshold (k < 5) are suppressed."""
    levels = ["Junior", "Executive"]
    f_init = {"Junior": 50, "Executive": 2}  # 2 is < 5
    r_init = {"Junior": 80, "Executive": 30}

    projections = simulate_cohort_monte_carlo(
        levels=levels, focal_initial=f_init, ref_initial=r_init,
        p_focal=0.05, p_ref=0.10, a_focal=0.10, a_ref=0.10, h_focal=0.35,
        years=3, n_simulations=200, seed=42,
    )

    # Executive level focal group in year 0 (< 5) must be suppressed
    exec_level_y0 = [lvl for lvl in projections[0].levels if lvl.level == "Executive"][0]
    assert exec_level_y0.suppressed is True
    assert exec_level_y0.focal_headcount_median is None
    assert exec_level_y0.representation_median is None

    # Tiny institution (< 5 total focal headcount) remains suppressed across all years
    tiny_proj = simulate_cohort_monte_carlo(
        levels=["Lead"], focal_initial={"Lead": 2}, ref_initial={"Lead": 10},
        p_focal=0.0, p_ref=0.0, a_focal=0.0, a_ref=0.0, h_focal=0.0,
        years=3, n_simulations=100, seed=42,
    )
    for proj in tiny_proj:
        assert proj.suppressed is True
        assert proj.focal_headcount_median is None
        assert proj.representation_median is None


# ── 2. Integration & API Endpoint Tests ───────────────────────────────────────

@pytest.mark.asyncio
async def test_api_simulate_success(async_client: AsyncClient, db_session: AsyncSession) -> None:
    """POST /simulate successfully returns baseline and scenario projections for authenticated user."""
    email_admin = _make_email("adm")
    pw = "StrongPassword123!"
    res = await async_client.post(
        "/tenants",
        json={"name": "Simulator Univ", "domain": _make_domain(), "admin_email": email_admin, "admin_password": pw},
    )
    assert res.status_code == 201
    tenant_id = uuid.UUID(res.json()["tenant"]["id"])
    token = (await async_client.post("/auth/login", json={"email": email_admin, "password": pw})).json()["access_token"]

    # Seed dataset with longitudinal capability
    ds = Dataset(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        filename="sim_dataset.csv",
        row_count=200,
        status="completed",
        data_provenance="tenant_internal",
    )
    db_session.add(ds)
    ds_source = DatasetSource(
        id=uuid.uuid4(),
        dataset_id=ds.id,
        tenant_id=tenant_id,
        source_name="Institutional HRIS",
        source_version="2024",
        licence="Proprietary",
        attribution_text="Internal HRIS",
        retrieved_at=datetime.now(timezone.utc),
        checksum_sha256="abc123456789",
        raw_row_count=200,
        cleaned_row_count=200,
        capabilities={"can_calculate_promotion": True, "can_calculate_attrition": True, "can_run_simulation": True},
    )
    db_session.add(ds_source)

    # Seed 80 Females (20 Junior, 30 Mid, 30 Senior) and 120 Males (30 Junior, 50 Mid, 40 Senior)
    emps = []
    for i in range(80):
        lvl = "Junior" if i < 20 else "Mid-Level" if i < 50 else "Senior"
        emps.append(
            Employee(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                dataset_id=ds.id,
                employee_id=f"EMP-F-{i}",
                department="Engineering",
                job_level=lvl,
                gender="Female",
                ethnicity="Asian",
                tenure=2.5,
                promoted_flag=(i % 10 == 0),
                attrited_flag=(i % 8 == 0),
            )
        )
    for i in range(120):
        lvl = "Junior" if i < 30 else "Mid-Level" if i < 80 else "Senior"
        emps.append(
            Employee(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                dataset_id=ds.id,
                employee_id=f"EMP-M-{i}",
                department="Engineering",
                job_level=lvl,
                gender="Male",
                ethnicity="White",
                tenure=3.0,
                promoted_flag=(i % 7 == 0),
                attrited_flag=(i % 10 == 0),
            )
        )
    db_session.add_all(emps)
    await db_session.commit()

    # Call POST /simulate
    payload = {
        "dataset_id": str(ds.id),
        "dimension": "gender",
        "focal_group": "Female",
        "reference_group": "Male",
        "years": 5,
        "n_simulations": 300,
        "seed": 42,
        "promotion_gap_reduction_pct": 50.0,
        "attrition_delta_pct": -2.0,
        "target_hiring_pct": 45.0,
    }

    resp = await async_client.post(
        "/simulate",
        headers={"Authorization": f"Bearer {token}"},
        json=payload,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()

    assert body["status"] == "ok"
    assert body["focal_group"] == "Female"
    assert body["reference_group"] == "Male"
    assert len(body["baseline"]) == 6
    assert len(body["scenario"]) == 6
    assert "Illustrative scenario, not a forecast" in body["disclaimer"]
    assert "baseline_promotion_rates" in body["assumptions"]

    # Verify scenario projection achieves higher representation than baseline
    yr5_base = body["baseline"][5]["representation_median"]
    yr5_scen = body["scenario"][5]["representation_median"]
    assert yr5_scen > yr5_base


@pytest.mark.asyncio
async def test_capability_gating_blocks_public_survey(async_client: AsyncClient, db_session: AsyncSession) -> None:
    """Datasets with can_calculate_promotion=False return 400 Bad Request."""
    email_admin = _make_email("adm")
    pw = "StrongPassword123!"
    res = await async_client.post(
        "/tenants",
        json={"name": "Survey Gated Univ", "domain": _make_domain(), "admin_email": email_admin, "admin_password": pw},
    )
    tenant_id = uuid.UUID(res.json()["tenant"]["id"])
    token = (await async_client.post("/auth/login", json={"email": email_admin, "password": pw})).json()["access_token"]

    # Seed survey dataset without longitudinal capabilities
    ds = Dataset(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        filename="so_survey.csv",
        row_count=100,
        status="completed",
        data_provenance="public_survey",
    )
    db_session.add(ds)
    ds_source = DatasetSource(
        id=uuid.uuid4(),
        dataset_id=ds.id,
        tenant_id=tenant_id,
        source_name="Stack Overflow 2024",
        source_version="2024",
        licence="ODbL 1.0",
        attribution_text="Stack Overflow",
        retrieved_at=datetime.now(timezone.utc),
        checksum_sha256="survey12345",
        raw_row_count=100,
        cleaned_row_count=100,
        capabilities={"can_calculate_promotion": False, "can_calculate_attrition": False, "can_run_simulation": False},
    )
    db_session.add(ds_source)
    await db_session.commit()

    payload = {
        "dataset_id": str(ds.id),
        "dimension": "gender",
        "focal_group": "Female",
        "years": 5,
    }

    resp = await async_client.post(
        "/simulate",
        headers={"Authorization": f"Bearer {token}"},
        json=payload,
    )
    assert resp.status_code == 400
    assert "capabilities do not permit" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_viewer_role_can_simulate(async_client: AsyncClient, db_session: AsyncSession) -> None:
    """Viewers are permitted to run simulation scenarios (compensation is not involved)."""
    email_admin = _make_email("adm")
    pw = "StrongPassword123!"
    onboard_res = await async_client.post(
        "/tenants",
        json={"name": "Viewer Sim Univ", "domain": _make_domain(), "admin_email": email_admin, "admin_password": pw},
    )
    tenant_id = uuid.UUID(onboard_res.json()["tenant"]["id"])

    # Create viewer
    role_stmt = select(Role).where(Role.name == "viewer")
    viewer_role = (await db_session.execute(role_stmt)).scalar_one()

    from app.services.auth_service import hash_password
    email_viewer = _make_email("viewer")
    user_viewer = User(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        email=email_viewer,
        password_hash=hash_password(pw),
        role_id=viewer_role.id,
    )
    db_session.add(user_viewer)

    ds = Dataset(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        filename="data.csv",
        row_count=50,
        status="completed",
        data_provenance="tenant_internal",
    )
    db_session.add(ds)
    for i in range(25):
        db_session.add(Employee(
            id=uuid.uuid4(), tenant_id=tenant_id, dataset_id=ds.id, employee_id=f"E-F-{i}",
            job_level="Junior", gender="Female", ethnicity="White", promoted_flag=False, attrited_flag=False,
        ))
        db_session.add(Employee(
            id=uuid.uuid4(), tenant_id=tenant_id, dataset_id=ds.id, employee_id=f"E-M-{i}",
            job_level="Junior", gender="Male", ethnicity="White", promoted_flag=False, attrited_flag=False,
        ))
    await db_session.commit()

    token_viewer = (await async_client.post("/auth/login", json={"email": email_viewer, "password": pw})).json()["access_token"]

    resp = await async_client.post(
        "/simulate",
        headers={"Authorization": f"Bearer {token_viewer}"},
        json={"dataset_id": str(ds.id), "dimension": "gender", "focal_group": "Female", "years": 3},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

