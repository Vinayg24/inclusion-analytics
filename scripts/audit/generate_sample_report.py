"""
Generate a Real Sample Inclusion Report (PDF & DOCX) from the Demo University Dataset.

Reads from inclusion-analytics/backend/inclusion.db (Tenant: Demo University),
executes the server-side Inclusion Report builder, writes sample artifacts to
inclusion-analytics/backend/storage/reports/sample_demo/, and prints verification
metrics + extracted privacy & accessibility verification results.

Clearly labelled as SYNTHETIC DEMO DATA.
"""
from __future__ import annotations

import asyncio
from pathlib import Path
import sys
import uuid

import docx
from docx.oxml.ns import qn
import pymupdf
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = REPO_ROOT / "inclusion-analytics" / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.schemas.report import ALL_REPORT_SECTIONS
from app.services.report_chart_service import generate_report_charts
from app.services.report_data_service import gather_report_data
from app.services.report_renderer_service import render_docx_report, render_pdf_report


async def main() -> None:
    db_path = BACKEND_DIR / "inclusion.db"
    if not db_path.exists():
        print(f"ERROR: Database file not found at {db_path}")
        sys.exit(1)

    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", echo=False)
    session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

    demo_tenant_id = uuid.UUID("b1fd9fc1b7944469a63401442ce95042")  # Demo University
    demo_dataset_id = uuid.UUID("cb25c63e4a2c47f8bb9077e68d16bf93")

    async with session_factory() as session:
        bundle = await gather_report_data(
            db=session,
            tenant_id=demo_tenant_id,
            dataset_id=demo_dataset_id,
            period_label="FY 2026 Demo Showcase (SYNTHETIC DEMO DATA)",
            sections=list(ALL_REPORT_SECTIONS),
        )
        generate_report_charts(bundle)
        pdf_bytes = render_pdf_report(bundle)
        docx_bytes = render_docx_report(bundle)

    out_dir = BACKEND_DIR / "storage" / "reports" / "sample_demo"
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_out = out_dir / "demo_university_inclusion_report.pdf"
    docx_out = out_dir / "demo_university_inclusion_report.docx"
    pdf_out.write_bytes(pdf_bytes)
    docx_out.write_bytes(docx_bytes)

    # Inspect outputs empirically
    pdf_doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    pdf_text = "\n".join(p.get_text() for p in pdf_doc)
    pdf_pages = len(pdf_doc)
    pdf_lang = pdf_doc.xref_get_key(pdf_doc.pdf_catalog(), "Lang")
    pdf_toc = pdf_doc.get_toc()
    pdf_images = sum(len(p.get_images()) for p in pdf_doc)
    pdf_title = pdf_doc.metadata.get("title")
    pdf_doc.close()

    word_doc = docx.Document(str(docx_out))
    word_alt = []
    for inline in word_doc.inline_shapes:
        dp = inline._inline.find(qn("wp:docPr"))
        if dp is not None and dp.get("descr"):
            word_alt.append(dp.get("descr"))

    print("\n" + "=" * 80)
    print("INCLUSION REPORT SAMPLE GENERATION COMPLETE (SYNTHETIC DEMO DATA)")
    print("=" * 80)
    print(f"Institution          : {bundle.institution_name}")
    print(f"Data Provenance      : {bundle.data_provenance} (DEMO DATA ONLY)")
    print(f"Total Headcount      : {bundle.total_headcount}")
    print(f"Hidden Groups Count  : {bundle.suppressed_groups_count} (k < {bundle.privacy_threshold})")
    print(f"PDF Output           : {pdf_out} ({len(pdf_bytes):,} bytes, {pdf_pages} pages)")
    print(f"  - PDF Title        : {pdf_title}")
    print(f"  - PDF Catalog Lang : {pdf_lang}")
    print(f"  - PDF Bookmarks    : {len(pdf_toc)} entries")
    print(f"  - Embedded Charts  : {pdf_images}")
    print(f"DOCX Output          : {docx_out} ({len(docx_bytes):,} bytes)")
    print(f"  - DOCX Title       : {word_doc.core_properties.title}")
    print(f"  - DOCX Language    : {word_doc.core_properties.language}")
    print(f"  - Chart Alt Texts  : {len(word_alt)}")
    print("-" * 80)
    print("KPI SNAPSHOT WITH UNCERTAINTY:")
    for k in bundle.kpis:
        print(f"  - {k.title}: {k.value} ({k.status_label}) -> {k.distinction_statement}")
    print("-" * 80)
    print("SAMPLE EXTRACTED EXECUTIVE TEXT:")
    for p in bundle.executive_summary_paragraphs:
        print(f"  * {p}")
    print("=" * 80 + "\n")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
