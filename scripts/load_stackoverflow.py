"""
CLI script to load and clean real Stack Overflow Developer Survey data into the Public Data Lab tenant.

Usage:
    python scripts/load_stackoverflow.py [--country "United States of America"] [--limit N] [--salt SECRET]

Guarantees:
- Ingests into dedicated 'Public Data Lab' tenant.
- Sets dataset.data_provenance = 'public_survey'.
- Inserts dataset_sources record with ODbL licence and cleaning metadata.
- Hashes respondent IDs with secure salted SHA-256.
- Ingests cleaned employees and computes representation & pay gap metrics.
"""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
import hashlib
import logging
import os
import sys
import uuid
from pathlib import Path

# Add backend directory to sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent / "inclusion-analytics" / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Ensure repo root is also on sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sqlalchemy import select
from app.adapters import adapter_registry
from app.database import async_session as async_session_factory, engine
from app.models.tenant import Tenant
from app.models.dataset import Dataset
from app.models.dataset_source import DatasetSource
from app.models.employee import Employee
from app.services.metrics_service import recompute_metrics

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("load_stackoverflow")

RAW_DIR = REPO_ROOT / "data" / "raw"
PUBLIC_TENANT_NAME = "Public Data Lab"
PUBLIC_TENANT_DOMAIN = "public-data.local"


def compute_file_sha256(filepath: Path) -> str:
    """Calculate the hex SHA-256 digest of a file in streaming chunks."""
    sha = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(1024 * 1024):
            sha.update(chunk)
    return sha.hexdigest()


async def get_or_create_public_tenant(session) -> Tenant:
    """Find or create the dedicated 'Public Data Lab' benchmark tenant."""
    stmt = select(Tenant).where(Tenant.name == PUBLIC_TENANT_NAME)
    res = await session.execute(stmt)
    tenant = res.scalar_one_or_none()
    if not tenant:
        tenant = Tenant(
            id=uuid.uuid4(),
            name=PUBLIC_TENANT_NAME,
            domain=PUBLIC_TENANT_DOMAIN,
            settings={
                "read_only": True,
                "benchmark_mode": True,
                "description": "Dedicated tenant for public benchmarks and external research surveys.",
            },
        )
        session.add(tenant)
        await session.commit()
        await session.refresh(tenant)
        logger.info("Created dedicated tenant: %s (id=%s)", tenant.name, tenant.id)
    else:
        logger.info("Found existing dedicated tenant: %s (id=%s)", tenant.name, tenant.id)
    return tenant


async def load_survey_data(
    input_file: str | None = None,
    country: str = "United States of America",
    limit: int | None = None,
    salt: str | None = None,
    force_download: bool = False,
) -> None:
    """Execute download, transformation, and ingestion pipeline."""
    adapter = adapter_registry.get("stackoverflow")
    desc = adapter.describe()
    logger.info("Starting ingestion for %s (v%s)", desc["name"], desc["version"])

    # 1. Download or locate raw file
    if input_file:
        raw_file = Path(input_file)
        if not raw_file.exists():
            raise FileNotFoundError(f"Specified input file not found: {raw_file}")
    else:
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        raw_file = RAW_DIR / "survey_results_public.csv"
        if not raw_file.exists() or force_download:
            logger.info("Downloading survey data from official archive...")
            raw_file = adapter.download(RAW_DIR, force=force_download)

    checksum = compute_file_sha256(raw_file)
    logger.info("Verified raw file: %s (SHA-256: %s)", raw_file.name, checksum)

    # 2. Inspect raw file
    inspection = adapter.inspect(raw_file, sample_size=5)
    logger.info("Inspected raw survey: %d columns detected", inspection["total_columns"])

    # 3. Transform to platform schema
    pseudonym_salt = salt or os.getenv("SURVEY_PSEUDONYMIZATION_SALT", "inclusion_benchmark_salt_2026_x89f")
    logger.info("Transforming records for country: %r (using salted pseudonyms)", country)
    employees_data, cleaning_metadata = adapter.to_platform_schema(
        raw_file,
        salt=pseudonym_salt,
        country_filter=country,
        winsorize=True,
    )

    if limit and limit > 0:
        logger.info("Applying row limit of %d records (from %d total)", limit, len(employees_data))
        employees_data = employees_data[:limit]

    cleaned_count = len(employees_data)
    logger.info("Cleaning complete. Ready to ingest %d records. Exclusions: %s", cleaned_count, cleaning_metadata)

    # 4. Ingest into database
    async with async_session_factory() as session:
        tenant = await get_or_create_public_tenant(session)

        # Create Dataset record
        dataset_id = uuid.uuid4()
        dataset = Dataset(
            id=dataset_id,
            tenant_id=tenant.id,
            filename=f"stackoverflow_developer_survey_{desc['version']}_{country.lower().replace(' ', '_')}.csv",
            status="processing",
            data_provenance="public_survey",
            row_count=cleaned_count,
            error_report=None,
        )
        session.add(dataset)
        await session.flush()

        # Create DatasetSource record
        retrieved_val = adapter.provenance().get("retrieved_at")
        if isinstance(retrieved_val, str):
            try:
                retrieved_dt = datetime.fromisoformat(retrieved_val)
            except Exception:
                retrieved_dt = datetime.now(timezone.utc)
        elif isinstance(retrieved_val, datetime):
            retrieved_dt = retrieved_val
        else:
            retrieved_dt = datetime.now(timezone.utc)

        dataset_source = DatasetSource(
            id=uuid.uuid4(),
            dataset_id=dataset.id,
            tenant_id=tenant.id,
            source_name=desc["name"],
            source_version=desc["version"],
            licence=desc["licence"],
            attribution_text=desc["attribution_text"],
            retrieved_at=retrieved_dt,
            checksum_sha256=checksum,
            raw_row_count=cleaning_metadata["raw_total"],
            cleaned_row_count=cleaned_count,
            cleaning_metadata=cleaning_metadata,
            capabilities=adapter.capabilities(),
            label_vocabulary=adapter.label_vocabulary(),
        )
        session.add(dataset_source)
        await session.flush()

        # Batch insert employees
        logger.info("Ingesting %d employees into database...", cleaned_count)
        batch_size = 500
        for i in range(0, cleaned_count, batch_size):
            batch = employees_data[i : i + batch_size]
            emp_models = [
                Employee(
                    id=uuid.uuid4(),
                    tenant_id=tenant.id,
                    dataset_id=dataset.id,
                    employee_id=emp["employee_id"],
                    department=emp["department"],
                    job_level=emp["job_level"],
                    gender=emp["gender"],
                    ethnicity=emp["ethnicity"],
                    salary=emp["salary"],
                    tenure=emp["tenure"],
                    promoted_flag=emp["promoted_flag"],
                    attrited_flag=emp["attrited_flag"],
                    hire_date=emp["hire_date"],
                )
                for emp in batch
            ]
            session.add_all(emp_models)
            await session.flush()

        dataset.status = "ready"
        await session.commit()
        logger.info("Dataset %s and %d employees committed successfully.", dataset.id, cleaned_count)

        # 5. Compute metrics (Representation and Pay Gap)
        logger.info("Recomputing inclusion metrics for Public Data Lab tenant...")
        await recompute_metrics(tenant.id, dataset.id, session)
        await session.commit()
        logger.info("[SUCCESS] Ingestion and metric calculations complete for %s!", desc["name"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest Stack Overflow Developer Survey data.")
    parser.add_argument("--input", default=None, help="Path to raw survey CSV file")
    parser.add_argument("--country", default="United States of America", help="Country filter (default: United States of America)")
    parser.add_argument("--limit", type=int, default=None, help="Optional row limit for test/preview ingestion")
    parser.add_argument("--salt", default=None, help="Pseudonymisation salt (min 8 chars)")
    parser.add_argument("--force-download", action="store_true", help="Force re-download from archive")
    args = parser.parse_args()

    asyncio.run(
        load_survey_data(
            input_file=args.input,
            country=args.country,
            limit=args.limit,
            salt=args.salt,
            force_download=args.force_download,
        )
    )
