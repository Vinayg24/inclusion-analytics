"""
Tests for dataset ingestion pipeline and privacy suppression service.
"""
from __future__ import annotations

import io
from pathlib import Path
import uuid

from httpx import AsyncClient
import pandas as pd
import pytest

from app.services.suppression_service import apply_suppression_rule

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _make_domain() -> str:
    return f"ingest-{uuid.uuid4().hex[:8]}.edu"


def _make_email(prefix: str = "user") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}@example.com"


async def _onboard_and_login_admin(async_client: AsyncClient) -> tuple[str, str]:
    """Helper to onboard a tenant and return (access_token, tenant_id)."""
    email = _make_email("admin")
    password = "AdminPassword123!"
    domain = _make_domain()

    onboard_res = await async_client.post(
        "/tenants",
        json={
            "name": "Ingestion University",
            "domain": domain,
            "admin_email": email,
            "admin_password": password,
        },
    )
    assert onboard_res.status_code == 201
    tenant_id = onboard_res.json()["tenant"]["id"]

    login_res = await async_client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # Provide compliance consent so upload is permitted
    await async_client.post(
        "/privacy/consent",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "version": "1.0.0",
            "authority_confirmed": True,
            "deidentification_confirmed": True,
        },
    )
    return token, tenant_id


# ─── INGESTION TESTS ───────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_valid_csv_upload(async_client: AsyncClient) -> None:
    """Valid CSV file is parsed, validated, and stored with status='completed'."""
    token, _ = await _onboard_and_login_admin(async_client)
    csv_bytes = (FIXTURES_DIR / "valid_employees.csv").read_bytes()

    response = await async_client.post(
        "/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("valid_employees.csv", csv_bytes, "text/csv")},
    )
    assert response.status_code == 201, response.text
    data = response.json()

    assert data["status"] == "completed"
    assert data["row_count"] == 8
    assert data["error_report"] is None
    dataset_id = data["id"]

    # Verify GET /datasets/{id}
    get_res = await async_client.get(
        f"/datasets/{dataset_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_res.status_code == 200
    assert get_res.json()["status"] == "completed"
    assert get_res.json()["row_count"] == 8


@pytest.mark.asyncio
async def test_valid_xlsx_upload(async_client: AsyncClient) -> None:
    """Valid Excel (.xlsx) file is parsed and stored."""
    token, _ = await _onboard_and_login_admin(async_client)

    # Generate in-memory Excel file using pandas
    df = pd.DataFrame(
        [
            {
                "employee_id": "XLS01",
                "department": "Engineering",
                "gender": "Female",
                "ethnicity": "Asian",
                "tenure": 3.0,
                "job_level": "L3",
                "salary": 90000,
            },
            {
                "employee_id": "XLS02",
                "department": "Marketing",
                "gender": "Male",
                "ethnicity": "White",
                "tenure": 5.0,
                "job_level": "L4",
                "salary": 110000,
            },
        ]
    )
    buffer = io.BytesIO()
    df.to_excel(buffer, index=False, engine="openpyxl")
    xlsx_bytes = buffer.getvalue()

    response = await async_client.post(
        "/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "employees.xlsx",
                xlsx_bytes,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["status"] == "completed"
    assert data["row_count"] == 2


@pytest.mark.asyncio
async def test_invalid_missing_columns_rejected(async_client: AsyncClient) -> None:
    """CSV with missing required columns is rejected with 422 and row-level error report."""
    token, _ = await _onboard_and_login_admin(async_client)
    csv_bytes = (FIXTURES_DIR / "invalid_missing_columns.csv").read_bytes()

    response = await async_client.post(
        "/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("invalid_missing_columns.csv", csv_bytes, "text/csv")},
    )
    assert response.status_code == 422
    err_body = response.json()["detail"]
    assert "errors" in err_body
    dataset_id = err_body["dataset_id"]

    # Verify failure record was saved and can be inspected
    get_res = await async_client.get(
        f"/datasets/{dataset_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_res.status_code == 200
    assert get_res.json()["status"] == "failed"
    assert "Missing required column" in str(get_res.json()["error_report"])


@pytest.mark.asyncio
async def test_invalid_negative_values_rejected(async_client: AsyncClient) -> None:
    """CSV with negative tenure and salary is rejected with 422 error report."""
    token, _ = await _onboard_and_login_admin(async_client)
    csv_bytes = (FIXTURES_DIR / "invalid_negative_values.csv").read_bytes()

    response = await async_client.post(
        "/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("invalid_negative_values.csv", csv_bytes, "text/csv")},
    )
    assert response.status_code == 422
    err_body = response.json()["detail"]
    error_messages = [e["message"] for e in err_body["errors"]]
    assert any("Tenure cannot be negative" in msg for msg in error_messages)
    assert any("Salary cannot be negative" in msg for msg in error_messages)


@pytest.mark.asyncio
async def test_invalid_duplicate_ids_rejected(async_client: AsyncClient) -> None:
    """CSV with duplicate employee_id values is rejected with 422."""
    token, _ = await _onboard_and_login_admin(async_client)
    csv_bytes = (FIXTURES_DIR / "invalid_duplicate_ids.csv").read_bytes()

    response = await async_client.post(
        "/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("invalid_duplicate_ids.csv", csv_bytes, "text/csv")},
    )
    assert response.status_code == 422
    err_body = response.json()["detail"]
    assert any("Duplicate employee_id" in e["message"] for e in err_body["errors"])


@pytest.mark.asyncio
async def test_empty_file_rejected(async_client: AsyncClient) -> None:
    """Empty 0-byte file upload returns 400 Bad Request."""
    token, _ = await _onboard_and_login_admin(async_client)
    csv_bytes = (FIXTURES_DIR / "invalid_empty.csv").read_bytes()

    response = await async_client.post(
        "/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("invalid_empty.csv", csv_bytes, "text/csv")},
    )
    assert response.status_code == 400
    res_data = response.json()
    msg = res_data.get("detail") or res_data.get("error", {}).get("message", "")
    assert any(w in msg.lower() for w in ("empty", "no columns", "failed to parse"))


@pytest.mark.asyncio
async def test_oversize_file_rejected(async_client: AsyncClient) -> None:
    """Files exceeding 10 MB are rejected with 400 Bad Request."""
    token, _ = await _onboard_and_login_admin(async_client)
    # Generate 10.5 MB of dummy data
    oversize_bytes = b"employee_id,department,gender,ethnicity,tenure,job_level\n" + (
        b"E1,Eng,Female,Asian,1.0,L1\n" * 400_000
    )
    assert len(oversize_bytes) > 10 * 1024 * 1024

    response = await async_client.post(
        "/datasets/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("large_file.csv", oversize_bytes, "text/csv")},
    )
    assert response.status_code == 400
    res_data = response.json()
    msg = res_data.get("detail") or res_data.get("error", {}).get("message", "")
    assert "exceeds maximum allowed limit" in msg.lower()


@pytest.mark.asyncio
async def test_viewer_forbidden_on_upload(async_client: AsyncClient) -> None:
    """Users with 'viewer' role are forbidden (403) from uploading datasets."""
    admin_token, _ = await _onboard_and_login_admin(async_client)

    viewer_email = _make_email("viewer")
    viewer_pw = "ViewerPassword123!"

    # Admin invites viewer
    await async_client.post(
        "/auth/invite",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"email": viewer_email, "role": "viewer", "password": viewer_pw},
    )

    # Viewer logs in
    v_login = await async_client.post(
        "/auth/login",
        json={"email": viewer_email, "password": viewer_pw},
    )
    viewer_token = v_login.json()["access_token"]

    # Viewer tries to upload
    csv_bytes = (FIXTURES_DIR / "valid_employees.csv").read_bytes()
    response = await async_client.post(
        "/datasets/upload",
        headers={"Authorization": f"Bearer {viewer_token}"},
        files={"file": ("valid_employees.csv", csv_bytes, "text/csv")},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_dataset_tenant_isolation(async_client: AsyncClient) -> None:
    """Datasets belonging to Tenant A are never accessible or visible to Tenant B."""
    token_a, tenant_a_id = await _onboard_and_login_admin(async_client)
    token_b, tenant_b_id = await _onboard_and_login_admin(async_client)

    csv_bytes = (FIXTURES_DIR / "valid_employees.csv").read_bytes()

    # Tenant A uploads dataset
    res_a = await async_client.post(
        "/datasets/upload",
        headers={"Authorization": f"Bearer {token_a}"},
        files={"file": ("dataset_a.csv", csv_bytes, "text/csv")},
    )
    assert res_a.status_code == 201
    dataset_a_id = res_a.json()["id"]

    # Tenant B lists datasets -> must be empty
    list_b = await async_client.get(
        "/datasets",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert list_b.status_code == 200
    b_dataset_ids = [d["id"] for d in list_b.json()["items"]]
    assert dataset_a_id not in b_dataset_ids

    # Tenant B tries to fetch Tenant A's dataset -> 404 Not Found
    get_b = await async_client.get(
        f"/datasets/{dataset_a_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert get_b.status_code == 404


# ─── PRIVACY SUPPRESSION UNIT TESTS ────────────────────────────────────────


def test_suppression_rule_threshold_boundary() -> None:
    """Group size 4 is suppressed; sizes 5 and 6 remain unsuppressed."""
    groups = [
        {"department": "HR", "count": 4},
        {"department": "Engineering", "count": 5},
        {"department": "Sales", "count": 6},
    ]

    # With 3 groups, if 'HR' (count=4) is suppressed, complementary suppression
    # will also suppress 'Engineering' (count=5) to prevent reverse calculation!
    # Let's test individual evaluations without complementary trigger first:
    single_4 = apply_suppression_rule([{"department": "HR", "count": 4}], threshold=5)
    assert single_4[0]["count"] is None
    assert single_4[0]["suppressed"] is True

    single_5 = apply_suppression_rule([{"department": "HR", "count": 5}], threshold=5)
    assert single_5[0]["count"] == 5
    assert single_5[0]["suppressed"] is False

    single_6 = apply_suppression_rule([{"department": "HR", "count": 6}], threshold=5)
    assert single_6[0]["count"] == 6
    assert single_6[0]["suppressed"] is False


def test_complementary_suppression_protects_single_hidden_cell() -> None:
    """
    When exactly one group is suppressed in a distribution, complementary suppression
    suppresses the second smallest group so the secret cannot be deduced by Total - Others.
    """
    groups = [
        {"department": "Engineering", "count": 50},
        {"department": "Marketing", "count": 20},
        {"department": "Design", "count": 12},
        {"department": "Legal", "count": 3},  # < 5 -> primary suppression
    ]

    result = apply_suppression_rule(groups, threshold=5)

    # 1. Primary suppression: Legal (count=3)
    legal = next(g for g in result if g["department"] == "Legal")
    assert legal["count"] is None
    assert legal["suppressed"] is True

    # 2. Complementary suppression: Design (count=12, second smallest)
    design = next(g for g in result if g["department"] == "Design")
    assert design["count"] is None
    assert design["suppressed"] is True
    assert design.get("complementary_suppressed") is True

    # 3. Remaining groups: Marketing (20) and Engineering (50) remain visible
    marketing = next(g for g in result if g["department"] == "Marketing")
    assert marketing["count"] == 20
    assert marketing["suppressed"] is False

    engineering = next(g for g in result if g["department"] == "Engineering")
    assert engineering["count"] == 50
    assert engineering["suppressed"] is False


def test_no_complementary_suppression_needed_when_multiple_groups_suppressed() -> None:
    """When 2 or more groups are naturally suppressed, no complementary suppression is needed."""
    groups = [
        {"gender": "Female", "count": 40},
        {"gender": "Male", "count": 45},
        {"gender": "Non-Binary", "count": 3},  # < 5 -> suppressed
        {"gender": "Other", "count": 2},       # < 5 -> suppressed
    ]

    result = apply_suppression_rule(groups, threshold=5)

    # Both small groups are suppressed
    assert result[2]["suppressed"] is True
    assert result[2]["count"] is None

    assert result[3]["suppressed"] is True
    assert result[3]["count"] is None

    # Neither Female nor Male need complementary suppression
    assert result[0]["suppressed"] is False
    assert result[0]["count"] == 40
    assert result[1]["suppressed"] is False
    assert result[1]["count"] == 45

