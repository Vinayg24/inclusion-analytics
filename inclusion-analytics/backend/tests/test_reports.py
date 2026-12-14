"""
Comprehensive tests for Inclusion Reports (PDF & DOCX):
1. Zero hidden-group / small-size / individual PII leakage across extracted PDF & DOCX text.
2. Output accessibility validation (PDF catalog /Lang, title, TOC bookmarks, images; DOCX language, headings, tblHeader, image descr alt text).
3. Section toggles respected in generated documents.
4. Admin-only RBAC enforcement (viewer blocked with 403).
5. Tenant isolation on GET /reports/{id} and GET /reports/{id}/download.
6. Expiring signed URL security (expired timestamp & tampered signature rejected with 403).
7. Background job failure handling when dataset is missing.
8. Retention pruning & idempotent monthly cron scheduler.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import io
import time
from urllib.parse import parse_qs, urlparse
import uuid

import docx
from docx.oxml.ns import qn
from httpx import AsyncClient
import pymupdf
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.models.dataset import Dataset
from app.models.employee import Employee
from app.models.report import InclusionReport
from app.models.role import Role
from app.models.user import User
from app.services.auth_service import hash_password
from app.services.metrics_service import recompute_metrics
from app.services.report_service import run_scheduled_monthly_reports


def _make_email(prefix: str = "adm") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}@test.edu"


def _make_domain() -> str:
    return f"rep-{uuid.uuid4().hex[:8]}.edu"


def _extract_docx_all_text_and_meta(raw_bytes: bytes) -> dict:
    doc = docx.Document(io.BytesIO(raw_bytes))
    chunks = [p.text for p in doc.paragraphs if p.text]
    headings = [p.text for p in doc.paragraphs if p.style and p.style.name.startswith("Heading")]
    tbl_headers = 0
    for tbl in doc.tables:
        for idx, row in enumerate(tbl.rows):
            if idx == 0 and row._tr.find(f".//{qn('w:tblHeader')}") is not None:
                tbl_headers += 1
            for cell in row.cells:
                chunks.append(cell.text)

    alt_texts = []
    for inline in doc.inline_shapes:
        docPr = inline._inline.find(qn("wp:docPr"))
        if docPr is not None and docPr.get("descr"):
            alt_texts.append(docPr.get("descr"))

    return {
        "text": "\n".join(chunks + alt_texts),
        "title": doc.core_properties.title,
        "language": doc.core_properties.language,
        "headings": headings,
        "tbl_headers": tbl_headers,
        "alt_texts": alt_texts,
    }


def _extract_pdf_all_text_and_meta(raw_bytes: bytes) -> dict:
    doc = pymupdf.open(stream=raw_bytes, filetype="pdf")
    pages_text = [page.get_text() for page in doc]
    image_count = sum(len(page.get_images()) for page in doc)
    toc = doc.get_toc()
    title = doc.metadata.get("title")
    lang = doc.xref_get_key(doc.pdf_catalog(), "Lang")
    doc.close()
    return {
        "text": "\n".join(pages_text),
        "title": title,
        "lang": lang,
        "toc": toc,
        "image_count": image_count,
    }


async def _wait_for_report(async_client: AsyncClient, token: str, report_id: str) -> dict:
    for _ in range(30):
        resp = await async_client.get(
            f"/reports/{report_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        body = resp.json()
        if body["status"] in ("succeeded", "failed"):
            return body
        await asyncio.sleep(0.15)
    raise AssertionError("Timed out waiting for report job completion")


async def _seed_tenant_with_small_group_and_pii(async_client: AsyncClient, db_session: AsyncSession) -> tuple[uuid.UUID, str, uuid.UUID]:
    email_admin = _make_email("adm")
    pw = "StrongPassword123!"
    res = await async_client.post(
        "/tenants",
        json={"name": "Privacy Check Univ", "domain": _make_domain(), "admin_email": email_admin, "admin_password": pw},
    )
    assert res.status_code == 201
    tenant_id = uuid.UUID(res.json()["tenant"]["id"])
    token = (await async_client.post("/auth/login", json={"email": email_admin, "password": pw})).json()["access_token"]

    ds = Dataset(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        filename="hr_with_secret_small_group.csv",
        row_count=85,
        status="completed",
        data_provenance="tenant_internal",
    )
    db_session.add(ds)

    emps = []
    # 40 Female, 40 Male (visible cohorts)
    for i in range(40):
        emps.append(Employee(
            id=uuid.uuid4(), tenant_id=tenant_id, dataset_id=ds.id, employee_id=f"EMP-F-{i}",
            department="Engineering", job_level="Senior", gender="Female", ethnicity="Asian",
            tenure=3.0 + (i % 4), salary=82000.0 + i * 250, promoted_flag=(i % 8 == 0), attrited_flag=(i % 10 == 0),
        ))
    for i in range(42):
        emps.append(Employee(
            id=uuid.uuid4(), tenant_id=tenant_id, dataset_id=ds.id, employee_id=f"EMP-M-{i}",
            department="Engineering", job_level="Senior", gender="Male", ethnicity="White",
            tenure=3.5 + (i % 4), salary=91000.0 + i * 300, promoted_flag=(i % 5 == 0), attrited_flag=(i % 12 == 0),
        ))

    # 3 Non-binary employees (< 5 threshold!) including secret individual PII markers
    for i in range(3):
        emps.append(Employee(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            dataset_id=ds.id,
            employee_id=f"EMP-SECRET-99{i}",
            department="LegalPrivacyDept",
            job_level="Director",
            gender="Non-binary",
            ethnicity="IndigenousSecret",
            tenure=4.0,
            salary=198765.43,
            promoted_flag=False,
            attrited_flag=False,
        ))

    db_session.add_all(emps)
    await db_session.commit()

    await recompute_metrics(tenant_id=tenant_id, dataset_id=ds.id, db=db_session)
    await db_session.commit()
    return tenant_id, token, ds.id


@pytest.mark.asyncio
async def test_generated_pdf_and_docx_leak_zero_hidden_groups_and_pass_accessibility(
    async_client: AsyncClient, db_session: AsyncSession
) -> None:
    """
    Open generated PDF and DOCX and scan extracted text for hidden-group labels,
    small group sizes, and individual employee IDs/salaries (must find none).
    Verify document accessibility metadata, headings, tables, and chart alt text.
    """
    tenant_id, token, ds_id = await _seed_tenant_with_small_group_and_pii(async_client, db_session)

    create_resp = await async_client.post(
        "/reports",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "dataset_id": str(ds_id),
            "period_label": "FY 2026 Audit",
            "formats": ["pdf", "docx"],
            "confirm_aggregate_only": True,
        },
    )
    assert create_resp.status_code == 202, create_resp.text
    report_id = create_resp.json()["id"]

    job = await _wait_for_report(async_client, token, report_id)
    assert job["status"] == "succeeded", job
    assert job["suppressed_groups_count"] is not None and job["suppressed_groups_count"] > 0
    assert job["download_links"]["pdf"] is not None
    assert job["download_links"]["docx"] is not None

    # Download PDF & DOCX via expiring signed links
    pdf_dl = await async_client.get(job["download_links"]["pdf"], headers={"Authorization": f"Bearer {token}"})
    assert pdf_dl.status_code == 200
    assert pdf_dl.headers["content-type"] == "application/pdf"

    docx_dl = await async_client.get(job["download_links"]["docx"], headers={"Authorization": f"Bearer {token}"})
    assert docx_dl.status_code == 200
    assert "wordprocessingml.document" in docx_dl.headers["content-type"]

    pdf_info = _extract_pdf_all_text_and_meta(pdf_dl.content)
    docx_info = _extract_docx_all_text_and_meta(docx_dl.content)

    # Privacy scan: hidden groups (< 5), tiny dept, and secret employee IDs/salaries MUST NOT appear
    forbidden_terms = [
        "non-binary",
        "indigenoussecret",
        "legalprivacydept",
        "emp-secret",
        "emp-f-0",
        "emp-m-0",
        "198765",
    ]
    for label, extracted in (("PDF", pdf_info["text"]), ("DOCX", docx_info["text"])):
        low = extracted.lower()
        for term in forbidden_terms:
            assert term not in low, f"Privacy leak in {label}: found forbidden term '{term}'"
        # Mandatory content present
        assert "executive summary" in low
        assert "data protection" in low
        assert "a decision-support tool, not a decision" in low
        assert str(job["suppressed_groups_count"]) in low

    # Accessibility verification on PDF
    assert pdf_info["title"] and "Privacy Check Univ" in pdf_info["title"]
    assert pdf_info["lang"] == ("string", "en-US")
    assert len(pdf_info["toc"]) >= 4
    assert pdf_info["image_count"] >= 1

    # Accessibility verification on DOCX
    assert docx_info["title"] and "Privacy Check Univ" in docx_info["title"]
    assert docx_info["language"] == "en-US"
    assert len(docx_info["headings"]) >= 4
    assert docx_info["tbl_headers"] >= 1
    assert len(docx_info["alt_texts"]) >= 1
    assert "horizontal bar chart" in docx_info["alt_texts"][0].lower()


@pytest.mark.asyncio
async def test_section_toggles_exclude_unselected_sections(
    async_client: AsyncClient, db_session: AsyncSession
) -> None:
    """Section toggles strictly control which sections are rendered in PDF and DOCX."""
    _, token, ds_id = await _seed_tenant_with_small_group_and_pii(async_client, db_session)

    resp = await async_client.post(
        "/reports",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "dataset_id": str(ds_id),
            "period_label": "Executive Snapshot Only",
            "sections": ["executive_summary", "data_protection"],
            "formats": ["pdf", "docx"],
            "confirm_aggregate_only": True,
        },
    )
    assert resp.status_code == 202
    job = await _wait_for_report(async_client, token, resp.json()["id"])
    assert job["status"] == "succeeded"

    pdf_dl = await async_client.get(job["download_links"]["pdf"], headers={"Authorization": f"Bearer {token}"})
    docx_dl = await async_client.get(job["download_links"]["docx"], headers={"Authorization": f"Bearer {token}"})

    for txt in (_extract_pdf_all_text_and_meta(pdf_dl.content)["text"], _extract_docx_all_text_and_meta(docx_dl.content)["text"]):
        assert "1. Executive Summary" in txt
        assert "7. Data Protection & Statistical Privacy" in txt
        assert "2. Core Inclusion & Equity KPIs" not in txt
        assert "3. Equity & Workforce Charts" not in txt
        assert "6. Disparity & Quality Alert Summary" not in txt
        assert "8. Methodology Appendix" not in txt


@pytest.mark.asyncio
async def test_tenant_isolation_expired_links_and_viewer_rbac(
    async_client: AsyncClient, db_session: AsyncSession
) -> None:
    """
    Verify:
    1. Viewer role gets 403 on all /reports endpoints.
    2. Tenant B admin cannot inspect or download Tenant A's report.
    3. Expired signed link and tampered signature are rejected with 403.
    """
    tenant_a_id, token_a, ds_id = await _seed_tenant_with_small_group_and_pii(async_client, db_session)

    # Create Viewer in Tenant A
    role_stmt = select(Role).where(Role.name == "viewer")
    viewer_role = (await db_session.execute(role_stmt)).scalar_one()
    pw = "StrongPassword123!"
    viewer_email = _make_email("viewer")
    db_session.add(User(
        id=uuid.uuid4(),
        tenant_id=tenant_a_id,
        email=viewer_email,
        password_hash=hash_password(pw),
        role_id=viewer_role.id,
    ))
    await db_session.commit()
    token_viewer = (await async_client.post("/auth/login", json={"email": viewer_email, "password": pw})).json()["access_token"]

    # Viewer blocked on POST, GET, schedule
    assert (await async_client.post("/reports", headers={"Authorization": f"Bearer {token_viewer}"}, json={"period_label": "V"})).status_code == 403
    assert (await async_client.get("/reports", headers={"Authorization": f"Bearer {token_viewer}"})).status_code == 403
    assert (await async_client.get("/reports/schedule", headers={"Authorization": f"Bearer {token_viewer}"})).status_code == 403

    # Admin A generates report
    create_resp = await async_client.post(
        "/reports",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"dataset_id": str(ds_id), "period_label": "Isolation Test", "formats": ["pdf"], "confirm_aggregate_only": True},
    )
    assert create_resp.status_code == 202
    job = await _wait_for_report(async_client, token_a, create_resp.json()["id"])
    signed_pdf_url = job["download_links"]["pdf"]

    # Tenant B Admin setup
    email_b = _make_email("admb")
    await async_client.post(
        "/tenants",
        json={"name": "Rival Institute", "domain": _make_domain(), "admin_email": email_b, "admin_password": pw},
    )
    token_b = (await async_client.post("/auth/login", json={"email": email_b, "password": pw})).json()["access_token"]

    # Cross-tenant detail and download blocked
    assert (await async_client.get(f"/reports/{job['id']}", headers={"Authorization": f"Bearer {token_b}"})).status_code == 404
    assert (await async_client.get(signed_pdf_url, headers={"Authorization": f"Bearer {token_b}"})).status_code == 403

    # Viewer download attempt blocked
    assert (await async_client.get(signed_pdf_url, headers={"Authorization": f"Bearer {token_viewer}"})).status_code == 403

    # Tampered signature rejected
    parsed = urlparse(signed_pdf_url)
    qs = parse_qs(parsed.query)
    tampered_url = f"{parsed.path}?format=pdf&expires={qs['expires'][0]}&signature=deadbeef0000"
    assert (await async_client.get(tampered_url, headers={"Authorization": f"Bearer {token_a}"})).status_code == 403

    # Expired link rejected
    expired_ts = int(time.time()) - 120
    expired_url = f"{parsed.path}?format=pdf&expires={expired_ts}&signature={qs['signature'][0]}"
    exp_resp = await async_client.get(expired_url, headers={"Authorization": f"Bearer {token_a}"})
    assert exp_resp.status_code == 403
    assert "expired" in exp_resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_job_failure_handling_and_monthly_schedule_idempotency(
    async_client: AsyncClient, db_session: AsyncSession
) -> None:
    """
    1. When a tenant has no completed dataset, background report job transitions to 'failed'.
    2. Retention pruning removes expired reports.
    3. Monthly schedule runner triggers at most ONE report per calendar month (idempotent).
    """
    pw = "StrongPassword123!"
    email = _make_email("sched")
    t_res = await async_client.post(
        "/tenants",
        json={"name": "Schedule Univ", "domain": _make_domain(), "admin_email": email, "admin_password": pw},
    )
    tenant_id = uuid.UUID(t_res.json()["tenant"]["id"])
    token = (await async_client.post("/auth/login", json={"email": email, "password": pw})).json()["access_token"]

    # 1. Trigger report when tenant has zero datasets -> job fails cleanly
    fail_resp = await async_client.post(
        "/reports",
        headers={"Authorization": f"Bearer {token}"},
        json={"period_label": "Empty Failure Check", "formats": ["pdf"], "confirm_aggregate_only": True},
    )
    assert fail_resp.status_code == 202
    failed_job = await _wait_for_report(async_client, token, fail_resp.json()["id"])
    assert failed_job["status"] == "failed"
    assert "no completed dataset snapshot" in (failed_job["error_message"] or "").lower()
    assert failed_job["download_links"] is None

    # 2. Seed completed dataset & configure monthly schedule
    ds = Dataset(
        id=uuid.uuid4(), tenant_id=tenant_id, filename="sched.csv", row_count=15, status="completed", data_provenance="tenant_internal"
    )
    db_session.add(ds)
    for i in range(15):
        db_session.add(Employee(
            id=uuid.uuid4(), tenant_id=tenant_id, dataset_id=ds.id, employee_id=f"EMP-S-{i}",
            department="Ops", job_level="Standard", gender="Female" if i < 7 else "Male",
            ethnicity="White", tenure=2.0, salary=65000.0, promoted_flag=(i % 4 == 0), attrited_flag=False,
        ))
    await db_session.commit()
    await recompute_metrics(tenant_id=tenant_id, dataset_id=ds.id, db=db_session)
    await db_session.commit()

    sched_put = await async_client.put(
        "/reports/schedule",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "enabled": True,
            "day_of_month": 1,
            "hour_utc": 6,
            "sections": ["executive_summary", "kpis", "data_protection"],
            "formats": ["pdf", "docx"],
        },
    )
    assert sched_put.status_code == 200
    assert sched_put.json()["enabled"] is True

    # Run monthly scheduler twice for same month -> idempotency allows only 1 creation
    raw_bind = db_session.get_bind()
    async_bind = raw_bind if isinstance(raw_bind, AsyncEngine) else AsyncEngine(raw_bind)
    session_factory = async_sessionmaker(bind=async_bind, class_=AsyncSession, expire_on_commit=False)
    fixed_now = datetime(2026, 12, 5, 10, 0, tzinfo=timezone.utc)
    first_run = await run_scheduled_monthly_reports(db_session, session_factory, now=fixed_now)
    second_run = await run_scheduled_monthly_reports(db_session, session_factory, now=fixed_now)
    assert len(first_run) == 1
    assert len(second_run) == 0

    # 3. Verify retention pruning deletes expired reports
    expired_report = InclusionReport(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        dataset_id=ds.id,
        title="Expired Report",
        period_label="Old 2023",
        status="succeeded",
        trigger_type="on_demand",
        sections=["executive_summary"],
        formats=["pdf"],
        expires_at=datetime.now(timezone.utc) - timedelta(days=5),
    )
    db_session.add(expired_report)
    await db_session.commit()

    list_resp = await async_client.get("/reports", headers={"Authorization": f"Bearer {token}"})
    assert list_resp.status_code == 200
    returned_ids = {item["id"] for item in list_resp.json()["items"]}
    assert str(expired_report.id) not in returned_ids
    assert str(first_run[0]) in returned_ids
