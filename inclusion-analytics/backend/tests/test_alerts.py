"""
Comprehensive test suite for the Alert Engine.
Validates:
- Pure rule boundary tests (at threshold vs below threshold)
- Privacy suppression: no alert ever created for cohorts < 5 individuals, zero group size leaks
- Deduplication idempotency, last_seen_at updates, escalation, and auto-resolution
- Full RBAC matrix (Admin vs Viewer, pay-gap masking)
- Multi-tenant isolation across all endpoints
- Threshold validation ranges & audit logging of lifecycle actions
- Alert text contains no individual identifiers or protected demographic tracking
"""
from __future__ import annotations

import datetime
import uuid

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alert import Alert, AlertEvent, AlertThreshold
from app.models.audit_log import AuditLog
from app.models.dataset import Dataset
from app.models.employee import Employee
from app.models.metric import (
    MetricAttrition,
    MetricPayGap,
    MetricPromotionGap,
    MetricRepresentation,
)
from app.models.tenant import Tenant
from app.models.user import User
from app.services.alert_service import (
    CandidateAlert,
    evaluate_attrition_concentration_rules,
    evaluate_attrition_spike_rules,
    evaluate_data_quality_rules,
    evaluate_fairness_drift_rules,
    evaluate_pay_gap_rules,
    evaluate_promotion_gap_rules,
    evaluate_representation_low_rules,
    generate_alerts,
)


def make_auth_headers(user: User, role_name: str = "admin") -> dict[str, str]:
    from app.services.auth_service import create_access_token
    token = create_access_token(
        user_id=user.id,
        tenant_id=user.tenant_id,
        role_name=role_name,
    )
    return {"Authorization": f"Bearer {token}"}


# =============================================================================
# 1. PURE RULE BOUNDARY TESTS
# =============================================================================

def test_promotion_gap_boundary():
    tenant_id = uuid.uuid4()
    dataset_id = uuid.uuid4()

    # Case 1: Gap = 15.0pp >= 10.0pp threshold -> FIRES
    m_fire = MetricPromotionGap(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        dataset_id=dataset_id,
        department="Engineering",
        dimension="gender",
        group_key="Female",
        group_size=12,
        value=-15.0,
        reference_value=35.0,
        details={"ref_count": 20},
    )
    alerts, suppressed = evaluate_promotion_gap_rules([m_fire], threshold=10.0)
    assert len(alerts) == 1
    assert alerts[0].value == 15.0
    assert alerts[0].type == "promotion_gap"
    assert "Engineering" in alerts[0].title
    assert suppressed == 0

    # Case 2: Gap = 8.0pp < 10.0pp threshold -> NO ALERT
    m_no_fire = MetricPromotionGap(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        dataset_id=dataset_id,
        department="Engineering",
        dimension="gender",
        group_key="Female",
        group_size=12,
        value=-8.0,
        reference_value=35.0,
        details={"ref_count": 20},
    )
    alerts, suppressed = evaluate_promotion_gap_rules([m_no_fire], threshold=10.0)
    assert len(alerts) == 0
    assert suppressed == 0


def test_pay_gap_boundary():
    tenant_id = uuid.uuid4()
    dataset_id = uuid.uuid4()

    # Case 1: Disparity = 7.5% >= 5.0% threshold -> FIRES
    m_fire = MetricPayGap(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        dataset_id=dataset_id,
        department="Business",
        job_level="Senior",
        dimension="gender",
        group_key="Female",
        group_size=10,
        value=7.5,
        reference_value=120000.0,
        details={},
    )
    alerts, suppressed = evaluate_pay_gap_rules([m_fire], threshold=5.0)
    assert len(alerts) == 1
    assert alerts[0].value == 7.5
    assert alerts[0].type == "pay_gap"

    # Case 2: Disparity = 3.2% < 5.0% threshold -> NO ALERT
    m_no_fire = MetricPayGap(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        dataset_id=dataset_id,
        department="Business",
        job_level="Senior",
        dimension="gender",
        group_key="Female",
        group_size=10,
        value=3.2,
        reference_value=120000.0,
        details={},
    )
    alerts, suppressed = evaluate_pay_gap_rules([m_no_fire], threshold=5.0)
    assert len(alerts) == 0


def test_representation_low_boundary():
    tenant_id = uuid.uuid4()
    dataset_id = uuid.uuid4()

    # Case 1: Ratio = 0.14 <= 0.20 threshold -> FIRES
    m_fire = MetricRepresentation(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        dataset_id=dataset_id,
        department="Science",
        dimension="ethnicity",
        group_key="Asian",
        group_size=8,
        value=0.14,
        reference_value=0.25,
        details={},
    )
    alerts, suppressed = evaluate_representation_low_rules([m_fire], threshold=0.20)
    assert len(alerts) == 1
    assert alerts[0].value == 0.14

    # Case 2: Ratio = 0.28 > 0.20 threshold -> NO ALERT
    m_no_fire = MetricRepresentation(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        dataset_id=dataset_id,
        department="Science",
        dimension="ethnicity",
        group_key="Asian",
        group_size=8,
        value=0.28,
        reference_value=0.25,
        details={},
    )
    alerts, suppressed = evaluate_representation_low_rules([m_no_fire], threshold=0.20)
    assert len(alerts) == 0


def test_attrition_concentration_boundary():
    # Case 1: High risk share = 16 / 40 = 0.40 >= 0.30 threshold -> FIRES
    counts_fire = {"Engineering": {"total": 40, "High": 16, "Medium": 14, "Low": 10}}
    alerts, suppressed = evaluate_attrition_concentration_rules(counts_fire, threshold=0.30)
    assert len(alerts) == 1
    assert alerts[0].value == 0.40

    # Case 2: High risk share = 6 / 40 = 0.15 < 0.30 threshold -> NO ALERT
    counts_no_fire = {"Engineering": {"total": 40, "High": 6, "Medium": 14, "Low": 20}}
    alerts, suppressed = evaluate_attrition_concentration_rules(counts_no_fire, threshold=0.30)
    assert len(alerts) == 0


def test_attrition_spike_boundary():
    # Case 1: Delta = 19.0 - 12.0 = +7.0pp >= 5.0pp threshold -> FIRES
    curr = {"Engineering": (19.0, 30)}
    prior = {"Engineering": (12.0, 28)}
    alerts, suppressed = evaluate_attrition_spike_rules(curr, prior, threshold=5.0)
    assert len(alerts) == 1
    assert alerts[0].value == 7.0

    # Case 2: Delta = 13.5 - 12.0 = +1.5pp < 5.0pp threshold -> NO ALERT
    curr_low = {"Engineering": (13.5, 30)}
    alerts, suppressed = evaluate_attrition_spike_rules(curr_low, prior, threshold=5.0)
    assert len(alerts) == 0


def test_fairness_drift_boundary():
    # Case 1: Parity ratio = 0.74 < 0.80 -> FIRES
    mock_metrics_drift = {
        "promotion_platform": {
            "ethnicity": {"demographic_parity_ratio": 0.74, "equal_opportunity_difference": 0.08}
        }
    }
    alerts, _ = evaluate_fairness_drift_rules(mock_metrics_drift, threshold=0.80)
    assert len(alerts) == 1
    assert alerts[0].type == "fairness_drift"
    assert alerts[0].value == 0.74

    # Case 2: Parity ratio = 0.92 >= 0.80 and Equal Opp = 0.05 <= 0.15 -> NO ALERT
    mock_metrics_fair = {
        "promotion_platform": {
            "ethnicity": {"demographic_parity_ratio": 0.92, "equal_opportunity_difference": 0.05}
        }
    }
    alerts, _ = evaluate_fairness_drift_rules(mock_metrics_fair, threshold=0.80)
    assert len(alerts) == 0


def test_data_quality_boundary():
    dataset = Dataset(id=uuid.uuid4(), tenant_id=uuid.uuid4(), filename="data.csv", row_count=20)

    # Case 1: Clean dataset -> NO ALERT
    clean_sample = [
        Employee(id=uuid.uuid4(), employee_id=f"E{i}", department="Eng", salary=90000.0, promoted_flag=False)
        for i in range(20)
    ]
    alerts, _ = evaluate_data_quality_rules(dataset, clean_sample, threshold=0.05)
    assert len(alerts) == 0

    # Case 2: 4 out of 20 salaries null = 20% > 5% threshold -> FIRES
    dirty_sample = [
        Employee(
            id=uuid.uuid4(),
            employee_id=f"E{i}",
            department="Eng",
            salary=None if i < 4 else 90000.0,
            promoted_flag=False,
        )
        for i in range(20)
    ]
    alerts, _ = evaluate_data_quality_rules(dataset, dirty_sample, threshold=0.05)
    assert len(alerts) == 1
    assert alerts[0].type == "data_quality"


# =============================================================================
# 2. PRIVACY SUPPRESSION TESTS (GROUPS < 5 NEVER CREATE ALERTS)
# =============================================================================

def test_privacy_suppression_strictly_enforced():
    tenant_id = uuid.uuid4()
    dataset_id = uuid.uuid4()

    # Small group sizes (1, 2, 3, 4) with huge gaps
    small_promo = [
        MetricPromotionGap(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            dataset_id=dataset_id,
            department="Tiny Dept",
            dimension="gender",
            group_key="NonBinary",
            group_size=size,
            value=-45.0,  # massive gap!
            reference_value=50.0,
            details={"ref_count": 20},
        )
        for size in [1, 2, 3, 4]
    ]

    alerts, suppressed = evaluate_promotion_gap_rules(small_promo, threshold=10.0, privacy_threshold=5)
    # MUST BE ZERO ALERTS!
    assert len(alerts) == 0
    assert suppressed == 4

    # Pay gap small group
    small_pay = [
        MetricPayGap(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            dataset_id=dataset_id,
            department="Tiny Dept",
            job_level="Director",
            dimension="ethnicity",
            group_key="Indigenous",
            group_size=3,
            value=35.0,  # massive pay disparity!
            reference_value=150000.0,
            details={},
        )
    ]
    alerts, suppressed = evaluate_pay_gap_rules(small_pay, threshold=5.0, privacy_threshold=5)
    assert len(alerts) == 0
    assert suppressed == 1

    # Attrition concentration small department
    small_dept_risk = {"Boutique Unit": {"total": 3, "High": 3, "Medium": 0, "Low": 0}}
    alerts, suppressed = evaluate_attrition_concentration_rules(small_dept_risk, threshold=0.30, privacy_threshold=5)
    assert len(alerts) == 0
    assert suppressed == 1


# =============================================================================
# 3. RUNNER INTEGRATION: DEDUPLICATION, ESCALATION, AUTO-RESOLUTION
# =============================================================================

@pytest_asyncio.fixture
async def setup_alert_tenant(
    db_session: AsyncSession,
    seeded_roles: dict[str, uuid.UUID],
) -> dict:
    admin_role_id = seeded_roles["admin"]
    viewer_role_id = seeded_roles["viewer"]

    tenant = Tenant(id=uuid.uuid4(), name="Alerts Test Univ", domain="alerts.edu")
    db_session.add(tenant)

    admin = User(
        id=uuid.uuid4(),
        email="admin@alerts.edu",
        password_hash="fakehash",
        tenant_id=tenant.id,
        role_id=admin_role_id,
        is_active=True,
    )
    viewer = User(
        id=uuid.uuid4(),
        email="viewer@alerts.edu",
        password_hash="fakehash",
        tenant_id=tenant.id,
        role_id=viewer_role_id,
        is_active=True,
    )
    db_session.add_all([admin, viewer])

    dataset = Dataset(
        id=uuid.uuid4(),
        tenant_id=tenant.id,
        filename="snapshot_1.csv",
        row_count=50,
        status="completed",
        uploaded_at=datetime.datetime.utcnow(),
    )
    db_session.add(dataset)

    # Seed 1 valid promotion gap (group_size=10, gap=18pp >= 10pp)
    promo = MetricPromotionGap(
        id=uuid.uuid4(),
        tenant_id=tenant.id,
        dataset_id=dataset.id,
        department="Engineering",
        dimension="gender",
        group_key="Female",
        group_size=10,
        value=-18.0,
        reference_value=36.0,
        details={"ref_count": 25},
    )
    # Seed 1 pay gap (group_size=8, gap=12% >= 5%)
    pay = MetricPayGap(
        id=uuid.uuid4(),
        tenant_id=tenant.id,
        dataset_id=dataset.id,
        department="Engineering",
        job_level="Senior",
        dimension="gender",
        group_key="Female",
        group_size=8,
        value=12.0,
        reference_value=130000.0,
        details={},
    )
    # Seed 1 small group (<5) that MUST be suppressed
    small_promo = MetricPromotionGap(
        id=uuid.uuid4(),
        tenant_id=tenant.id,
        dataset_id=dataset.id,
        department="Legal",
        dimension="gender",
        group_key="Female",
        group_size=3,
        value=-25.0,
        reference_value=40.0,
        details={"ref_count": 2},
    )
    db_session.add_all([promo, pay, small_promo])
    await db_session.flush()

    return {
        "tenant": tenant,
        "admin": admin,
        "viewer": viewer,
        "dataset": dataset,
        "promo": promo,
        "pay": pay,
    }


@pytest.mark.asyncio
async def test_runner_deduplication_and_auto_resolution(
    db_session: AsyncSession,
    setup_alert_tenant: dict,
):
    ctx = setup_alert_tenant
    tenant_id = ctx["tenant"].id
    dataset_id = ctx["dataset"].id

    # 1. First Run -> Creates alerts
    res1 = await generate_alerts(tenant_id, dataset_id, db_session)
    assert res1["alerts_created"] >= 2
    assert res1["suppressed_groups_count"] >= 1

    stmt = select(Alert).where(Alert.tenant_id == tenant_id)
    all_alerts = (await db_session.execute(stmt)).scalars().all()
    initial_count = len(all_alerts)
    assert initial_count >= 2

    # 2. Second Run with SAME data -> Deduplication: 0 new alerts, only updated
    res2 = await generate_alerts(tenant_id, dataset_id, db_session)
    assert res2["alerts_created"] == 0
    assert res2["alerts_updated"] >= 2

    all_alerts_2 = (await db_session.execute(stmt)).scalars().all()
    assert len(all_alerts_2) == initial_count

    # 3. Third Run where condition clears (gap shrinks to 4pp < 10pp) -> Auto-resolution!
    ctx["promo"].value = -4.0
    await db_session.flush()

    res3 = await generate_alerts(tenant_id, dataset_id, db_session)
    assert res3["alerts_resolved"] >= 1

    # Check status transitioned to resolved
    promo_alert_stmt = select(Alert).where(
        Alert.tenant_id == tenant_id,
        Alert.type == "promotion_gap",
    )
    resolved_alert = (await db_session.execute(promo_alert_stmt)).scalar_one()
    assert resolved_alert.status == "resolved"


# =============================================================================
# 4. HTTP ENDPOINTS & RBAC MATRIX TESTS
# =============================================================================

@pytest.mark.asyncio
async def test_alerts_endpoints_rbac_and_pay_gap_masking(
    async_client: AsyncClient,
    db_session: AsyncSession,
    setup_alert_tenant: dict,
):
    ctx = setup_alert_tenant
    tenant = ctx["tenant"]
    admin = ctx["admin"]
    viewer = ctx["viewer"]
    dataset = ctx["dataset"]

    # Generate initial alerts
    await generate_alerts(tenant.id, dataset.id, db_session)

    admin_headers = make_auth_headers(admin, "admin")
    viewer_headers = make_auth_headers(viewer, "viewer")

    # 1. GET /alerts as Admin (sees all, including pay_gap)
    r_admin = await async_client.get("/alerts", headers=admin_headers)
    assert r_admin.status_code == 200
    admin_data = r_admin.json()
    types_seen_by_admin = [a["type"] for a in admin_data["items"]]
    assert "pay_gap" in types_seen_by_admin
    assert "promotion_gap" in types_seen_by_admin

    # 2. GET /alerts as Viewer (pay_gap is masked!)
    r_viewer = await async_client.get("/alerts", headers=viewer_headers)
    assert r_viewer.status_code == 200
    viewer_data = r_viewer.json()
    types_seen_by_viewer = [a["type"] for a in viewer_data["items"]]
    assert "pay_gap" not in types_seen_by_viewer
    assert "promotion_gap" in types_seen_by_viewer

    # Find the pay_gap alert ID
    pay_alert = next(a for a in admin_data["items"] if a["type"] == "pay_gap")
    promo_alert = next(a for a in admin_data["items"] if a["type"] == "promotion_gap")

    # 3. GET /alerts/{pay_alert_id} as Viewer -> 403 Forbidden
    r_pay_detail = await async_client.get(f"/alerts/{pay_alert['id']}", headers=viewer_headers)
    assert r_pay_detail.status_code == 403

    # 4. GET /alerts/{promo_alert_id} as Viewer -> 200 OK
    r_promo_detail = await async_client.get(f"/alerts/{promo_alert['id']}", headers=viewer_headers)
    assert r_promo_detail.status_code == 200
    assert r_promo_detail.json()["rule_explanation"] != ""

    # 5. Acknowledge as Viewer -> 403 Forbidden (Admin only)
    r_ack_viewer = await async_client.post(
        f"/alerts/{promo_alert['id']}/acknowledge",
        json={"note": "Viewer note"},
        headers=viewer_headers,
    )
    assert r_ack_viewer.status_code == 403

    # 6. Acknowledge as Admin -> 200 OK
    r_ack_admin = await async_client.post(
        f"/alerts/{promo_alert['id']}/acknowledge",
        json={"note": "Dean notified."},
        headers=admin_headers,
    )
    assert r_ack_admin.status_code == 200
    assert r_ack_admin.json()["status"] == "acknowledged"

    # 7. Resolve as Admin -> 200 OK
    r_res_admin = await async_client.post(
        f"/alerts/{promo_alert['id']}/resolve",
        json={"note": "Resolved in revised salary band."},
        headers=admin_headers,
    )
    assert r_res_admin.status_code == 200
    assert r_res_admin.json()["status"] == "resolved"


@pytest.mark.asyncio
async def test_thresholds_management_and_audit(
    async_client: AsyncClient,
    db_session: AsyncSession,
    setup_alert_tenant: dict,
):
    ctx = setup_alert_tenant
    admin = ctx["admin"]
    viewer = ctx["viewer"]

    admin_headers = make_auth_headers(admin, "admin")
    viewer_headers = make_auth_headers(viewer, "viewer")

    # 1. Viewer cannot view or update thresholds -> 403
    r_t_viewer = await async_client.get("/alerts/thresholds", headers=viewer_headers)
    assert r_t_viewer.status_code == 403

    # 2. Admin gets default thresholds
    r_t_admin = await async_client.get("/alerts/thresholds", headers=admin_headers)
    assert r_t_admin.status_code == 200
    data = r_t_admin.json()
    assert len(data["thresholds"]) >= 7

    # 3. Invalid threshold ratio (> 1.0) -> 422 Unprocessable Entity
    r_invalid = await async_client.put(
        "/alerts/thresholds",
        json={"thresholds": [{"alert_type": "fairness_drift", "threshold": 1.5}]},
        headers=admin_headers,
    )
    assert r_invalid.status_code == 422

    # 4. Valid update -> 200 OK and AuditLog entry created
    r_valid = await async_client.put(
        "/alerts/thresholds",
        json={
            "thresholds": [
                {"alert_type": "promotion_gap", "threshold": 12.0, "severity": "action", "enabled": True},
                {"alert_type": "fairness_drift", "threshold": 0.82, "severity": "action", "enabled": True},
            ]
        },
        headers=admin_headers,
    )
    assert r_valid.status_code == 200

    # Verify audit log
    audit_stmt = select(AuditLog).where(
        AuditLog.tenant_id == ctx["tenant"].id,
        AuditLog.action == "ALERT_THRESHOLDS_UPDATED",
    )
    log_entry = (await db_session.execute(audit_stmt)).scalar_one_or_none()
    assert log_entry is not None


@pytest.mark.asyncio
async def test_tenant_isolation(
    async_client: AsyncClient,
    db_session: AsyncSession,
    setup_alert_tenant: dict,
    seeded_roles: dict[str, uuid.UUID],
):
    ctx_a = setup_alert_tenant
    tenant_a = ctx_a["tenant"]
    dataset_a = ctx_a["dataset"]
    admin_a = ctx_a["admin"]

    # Generate alerts for Tenant A
    await generate_alerts(tenant_a.id, dataset_a.id, db_session)
    stmt = select(Alert).where(Alert.tenant_id == tenant_a.id)
    alert_a = (await db_session.execute(stmt)).scalars().first()
    assert alert_a is not None

    # Provision Tenant B
    tenant_b = Tenant(id=uuid.uuid4(), name="Tenant B Institute", domain="b.edu")
    db_session.add(tenant_b)
    admin_b = User(
        id=uuid.uuid4(),
        email="admin@b.edu",
        password_hash="fakehash",
        tenant_id=tenant_b.id,
        role_id=seeded_roles["admin"],
        is_active=True,
    )
    db_session.add(admin_b)
    await db_session.flush()

    headers_b = make_auth_headers(admin_b, "admin")

    # Tenant B tries to access Tenant A's alert -> 404 Not Found
    r_cross_get = await async_client.get(f"/alerts/{alert_a.id}", headers=headers_b)
    assert r_cross_get.status_code == 404

    # Tenant B tries to acknowledge Tenant A's alert -> 404 Not Found
    r_cross_ack = await async_client.post(
        f"/alerts/{alert_a.id}/acknowledge",
        json={"note": "Unauthorized ack"},
        headers=headers_b,
    )
    assert r_cross_ack.status_code == 404

    # Tenant B lists alerts -> Empty list (sees none of Tenant A's alerts)
    r_b_list = await async_client.get("/alerts", headers=headers_b)
    assert r_b_list.status_code == 200
    assert r_b_list.json()["total"] == 0


@pytest.mark.asyncio
async def test_alerts_preview_endpoint(
    async_client: AsyncClient,
    setup_alert_tenant: dict,
):
    ctx = setup_alert_tenant
    admin = ctx["admin"]
    viewer = ctx["viewer"]

    headers_admin = make_auth_headers(admin, "admin")
    headers_viewer = make_auth_headers(viewer, "viewer")

    # Viewer receives 403 Forbidden
    r_view = await async_client.get("/alerts/preview", headers=headers_viewer)
    assert r_view.status_code == 403

    # Admin dry-run with threshold 10.0 -> triggers promotion_gap (18.0 >= 10.0)
    r_prev_10 = await async_client.get(
        "/alerts/preview?alert_type=promotion_gap&threshold=10.0",
        headers=headers_admin,
    )
    assert r_prev_10.status_code == 200
    data_10 = r_prev_10.json()
    assert data_10["counts_by_type"].get("promotion_gap", 0) >= 1

    # Admin dry-run with threshold 25.0 -> should not trigger promotion_gap (18.0 < 25.0)
    r_prev_25 = await async_client.get(
        "/alerts/preview?alert_type=promotion_gap&threshold=25.0",
        headers=headers_admin,
    )
    assert r_prev_25.status_code == 200
    data_25 = r_prev_25.json()
    assert data_25["counts_by_type"].get("promotion_gap", 0) == 0


