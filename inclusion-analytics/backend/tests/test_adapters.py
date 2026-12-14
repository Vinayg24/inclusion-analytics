"""
Unit and integration tests for DatasetAdapter framework and Stack Overflow survey ingestion.

Validates:
1. Adapter registry registration and metadata retrieval.
2. Pseudonymous salted hash determinism and privacy protection.
3. Country filtering, role family categorization, and experience band mapping.
4. Salary filtering and winsorization.
5. Multi-select demographic classification ('Multiple / self-described').
6. Strict capability enforcement (can_run_ml=False, can_calculate_promotion=False).
"""
from __future__ import annotations

import csv
import io
import uuid
import pytest
from pathlib import Path

from app.adapters import adapter_registry
from app.adapters.stackoverflow import StackOverflowAdapter


REAL_2026_HEADER = [
    "ResponseId", "Age", "CodeMain", "Education", "Employment", "EmploymentAddl",
    "ICorPM", "WorkSetting", "LearnCode", "LearnCodeHow", "LearnAI", "LearnAIHow",
    "YearsCode", "WorkExp", "Role", "RoleFunctions", "OrgSize", "TechBudget",
    "PurchasePower", "Industry", "JobSat", "JobSatComplacent", "JobEase",
    "Country", "Currency", "Compensation", "ConvertedCompYearly", "Gender"
]


@pytest.fixture
def sample_survey_csv(tmp_path: Path) -> Path:
    """Create a temporary CSV file populated with real-format survey records."""
    csv_file = tmp_path / "survey_test.csv"
    rows = [
        # Row 1: Valid US Full-Stack dev (Man, 8 yrs exp, $150k)
        {
            "ResponseId": "1001", "Country": "United States of America",
            "Role": "Developer, full-stack", "WorkExp": "8",
            "ConvertedCompYearly": "150000", "Gender": "Man",
        },
        # Row 2: Valid US Data Scientist (Woman, 4 yrs exp, $120k)
        {
            "ResponseId": "1002", "Country": "United States of America",
            "Role": "Data scientist or machine learning specialist", "WorkExp": "4",
            "ConvertedCompYearly": "120000", "Gender": "Woman",
        },
        # Row 3: Valid US Multi-select non-binary dev (15 yrs exp, $220k)
        {
            "ResponseId": "1003", "Country": "United States of America",
            "Role": "Developer, back-end", "WorkExp": "15",
            "ConvertedCompYearly": "220000", "Gender": "Non-binary, genderqueer, or gender non-conforming;Man",
        },
        # Row 4: Non-US respondent (Germany) -> Must be excluded by default country filter
        {
            "ResponseId": "1004", "Country": "Germany",
            "Role": "Developer, front-end", "WorkExp": "5",
            "ConvertedCompYearly": "90000", "Gender": "Man",
        },
        # Row 5: US respondent with missing compensation ("NA") -> Must be excluded
        {
            "ResponseId": "1005", "Country": "United States of America",
            "Role": "Student", "WorkExp": "1",
            "ConvertedCompYearly": "NA", "Gender": "Man",
        },
        # Row 6: US respondent with extreme low outlier ($200) -> Must be excluded
        {
            "ResponseId": "1006", "Country": "United States of America",
            "Role": "Developer, full-stack", "WorkExp": "2",
            "ConvertedCompYearly": "200", "Gender": "Man",
        },
        # Row 7: US DevOps Specialist (Senior, 12 yrs exp, $175k, Prefer not to say)
        {
            "ResponseId": "1007", "Country": "United States of America",
            "Role": "DevOps specialist", "WorkExp": "12",
            "ConvertedCompYearly": "175000", "Gender": "Prefer not to say",
        },
    ]

    with open(csv_file, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=REAL_2026_HEADER, extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            # Fill other header fields with dummy values
            full_row = {col: "NA" for col in REAL_2026_HEADER}
            full_row.update(r)
            writer.writerow(full_row)

    return csv_file


def test_adapter_registry_discovery():
    """Verify registry discovers and instantiates StackOverflowAdapter."""
    adapter = adapter_registry.get("stackoverflow")
    assert isinstance(adapter, StackOverflowAdapter)

    desc = adapter.describe()
    assert "Stack Overflow" in desc["name"]
    assert "ODbL" in desc["licence"]
    assert desc["licence_url"] == "https://opendatacommons.org/licenses/odbl/1-0/"

    caps = adapter.capabilities()
    assert caps["can_calculate_pay_gap"] is True
    assert caps["can_calculate_representation"] is True
    assert caps["can_calculate_promotion"] is False
    assert caps["can_calculate_attrition"] is False
    assert caps["can_run_ml"] is False

    labels = adapter.label_vocabulary()
    assert labels["department"] == "Role"
    assert labels["tenure"] == "Experience"


def test_pseudonymous_salted_hash_determinism(sample_survey_csv: Path):
    """Ensure salted pseudonyms are deterministic for the same salt, but distinct across salts."""
    adapter = StackOverflowAdapter()
    salt_a = "salt_alpha_987654321"
    salt_b = "salt_beta_123456789"

    records_a1, _ = adapter.to_platform_schema(sample_survey_csv, salt=salt_a)
    records_a2, _ = adapter.to_platform_schema(sample_survey_csv, salt=salt_a)
    records_b, _ = adapter.to_platform_schema(sample_survey_csv, salt=salt_b)

    assert len(records_a1) == 4
    # Determinism with same salt
    for r1, r2 in zip(records_a1, records_a2):
        assert r1["employee_id"] == r2["employee_id"]
        assert r1["employee_id"].startswith("SO-")
        # Ensure raw survey ID is never exposed bare
        assert "1001" not in r1["employee_id"]

    # Distinct with different salt
    assert records_a1[0]["employee_id"] != records_b[0]["employee_id"]


def test_transformation_filtering_and_clean_counts(sample_survey_csv: Path):
    """Verify cleaning counts, exclusions, and platform schema mapping."""
    adapter = StackOverflowAdapter()
    records, counts = adapter.to_platform_schema(
        sample_survey_csv,
        salt="test_salt_12345678",
        country_filter="United States of America",
        min_salary=15000.0,
        max_salary=1000000.0,
        winsorize=False,
    )

    # Total in file: 7. Germany: 1 excluded. NA comp: 1 excluded. $200 comp: 1 excluded. Cleaned: 4.
    assert counts["raw_total"] == 7
    assert counts["country_matched"] == 6
    assert counts["excluded_missing_salary"] == 1
    assert counts["excluded_salary_bounds"] == 1
    assert len(records) == 4

    # Verify record 1 (1001: Full-stack dev, 8 yrs, $150k, Man)
    rec1 = records[0]
    assert rec1["department"] == "Software Engineering"
    assert rec1["job_level"] == "Senior"
    assert rec1["tenure"] == 8.0
    assert rec1["salary"] == 150000.0
    assert rec1["gender"] == "Male"
    assert rec1["promoted_flag"] is None
    assert rec1["attrited_flag"] is None

    # Verify record 2 (1002: Data scientist, 4 yrs, $120k, Woman)
    rec2 = records[1]
    assert rec2["department"] == "Data & AI"
    assert rec2["job_level"] == "Mid-Level"
    assert rec2["tenure"] == 4.0
    assert rec2["salary"] == 120000.0
    assert rec2["gender"] == "Female"

    # Verify record 3 (1003: Multi-select demographic)
    rec3 = records[2]
    assert rec3["department"] == "Software Engineering"
    assert rec3["job_level"] == "Lead / Staff"
    assert rec3["gender"] == "Multiple / self-described"

    # Verify record 4 (1007: DevOps specialist, Prefer not to say)
    rec4 = records[3]
    assert rec4["department"] == "Platform & Infrastructure"
    assert rec4["job_level"] == "Lead / Staff"
    assert rec4["gender"] == "Prefer not to say"


def test_salt_validation():
    """Verify salt requirement rejects weak or empty salts."""
    adapter = StackOverflowAdapter()
    dummy_path = Path("dummy.csv")
    with pytest.raises(ValueError, match="salt of at least 8 characters"):
        adapter.to_platform_schema(dummy_path, salt="short")


@pytest.mark.asyncio
async def test_source_profile_and_ml_capability_gating(
    async_client,
    db_session,
):
    """Verify GET /datasets/{id}/source-profile and capability gating blocking ML rescore."""
    from datetime import datetime, timezone
    from httpx import AsyncClient
    from app.models.dataset import Dataset
    from app.models.dataset_source import DatasetSource

    # 1. Onboard tenant & login
    email = f"admin-{uuid.uuid4().hex[:6]}@example.com"
    pwd = "AdminPassword123!"
    domain = f"test-{uuid.uuid4().hex[:6]}.edu"
    onboard_res = await async_client.post(
        "/tenants",
        json={"name": "Test Univ", "domain": domain, "admin_email": email, "admin_password": pwd},
    )
    assert onboard_res.status_code == 201
    tenant_id = uuid.UUID(onboard_res.json()["tenant"]["id"])

    login_res = await async_client.post("/auth/login", json={"email": email, "password": pwd})
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Insert public survey dataset and dataset_source
    ds_id = uuid.uuid4()
    dataset = Dataset(
        id=ds_id,
        tenant_id=tenant_id,
        filename="stackoverflow_developer_survey_2026.csv",
        status="ready",
        data_provenance="public_survey",
        row_count=500,
    )
    db_session.add(dataset)
    await db_session.flush()

    source = DatasetSource(
        id=uuid.uuid4(),
        dataset_id=ds_id,
        tenant_id=tenant_id,
        source_name="Stack Overflow Annual Developer Survey",
        source_version="2026",
        licence="Open Database License (ODbL) 1.0",
        attribution_text="Data source: Stack Exchange Inc.",
        retrieved_at=datetime.now(timezone.utc),
        checksum_sha256="7f2c2dbf6989d00b80a7351de4bb3af4b52b21cc52d5c947891bbc4f4e5cbe49",
        raw_row_count=65000,
        cleaned_row_count=500,
        cleaning_metadata={"country": "United States of America"},
        capabilities={
            "can_calculate_pay_gap": True,
            "can_calculate_representation": True,
            "can_calculate_promotion": False,
            "can_calculate_attrition": False,
            "can_run_ml": False,
        },
        label_vocabulary={"department": "Role", "tenure": "Experience"},
    )
    db_session.add(source)
    await db_session.commit()

    # 3. Test GET /datasets/{id}/source-profile
    profile_res = await async_client.get(f"/datasets/{ds_id}/source-profile", headers=headers)
    assert profile_res.status_code == 200
    pdata = profile_res.json()
    assert pdata["data_provenance"] == "public_survey"
    assert pdata["source_name"] == "Stack Overflow Annual Developer Survey"
    assert pdata["capabilities"]["can_run_ml"] is False
    assert pdata["capabilities"]["can_calculate_pay_gap"] is True
    assert pdata["label_vocabulary"]["department"] == "Role"

    # 4. Test ML rescore blocked by capability gating
    rescore_res = await async_client.post(
        "/ml/rescore",
        json={"dataset_id": str(ds_id), "model_version": "1.0.0"},
        headers=headers,
    )
    assert rescore_res.status_code == 422
    assert "disabled for public survey benchmark datasets" in rescore_res.json()["detail"]

