"""
Dataset ingestion service.

Parses, validates, and persists HR datasets and employee records within a single transaction.
"""
from __future__ import annotations

import datetime
from typing import Any
import uuid

from fastapi import HTTPException, UploadFile, status
import pandas as pd
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dataset import Dataset
from app.models.employee import Employee
from app.utils.parsers import parse_csv_excel
from app.utils.validators import REQUIRED_COLUMNS, validate_upload_schema


def _parse_bool(val: Any) -> bool | None:
    if pd.isna(val) or val is None or str(val).strip() == "":
        return None
    if isinstance(val, bool):
        return val
    s = str(val).strip().lower()
    if s in {"1", "true", "yes", "y", "t"}:
        return True
    if s in {"0", "false", "no", "n", "f"}:
        return False
    return None


def _parse_date(val: Any) -> datetime.date | None:
    if pd.isna(val) or val is None or str(val).strip() == "":
        return None
    try:
        dt = pd.to_datetime(val)
        return dt.date()
    except Exception:
        return None


async def ingest_dataset(
    file_input: UploadFile | bytes,
    filename: str,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    db: AsyncSession,
) -> Dataset:
    """
    Ingest, validate, and store a dataset and its employee records.

    If validation fails:
    - Creates a Dataset record with status="failed" and row-level error_report.
    - Commits the failure record so it can be inspected via GET /datasets/{id}.
    - Raises HTTPException(422) with detailed error report.
    - No rows are inserted into the employees table.

    If validation succeeds:
    - Creates a Dataset record with status="completed".
    - Inserts all employee rows linked to this dataset and tenant.
    - Flushes to DB within the active transaction.
    """
    # 1. Initialize dataset record in 'processing' state with calculated retention
    from app.models.tenant import Tenant
    t_res = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
    tenant_obj = t_res.scalar_one_or_none()
    t_settings = tenant_obj.settings or {} if tenant_obj else {}
    retention_months = t_settings.get("data_retention_months", 12)
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    retention_until = now_utc + datetime.timedelta(days=retention_months * 30)

    dataset = Dataset(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        filename=filename,
        uploaded_by=user_id,
        status="processing",
        row_count=0,
        error_report=None,
        retention_until=retention_until,
    )
    db.add(dataset)
    await db.flush()

    # 2. Parse file content
    try:
        df = parse_csv_excel(file_input, filename=filename)
    except ValueError as parse_err:
        dataset.status = "failed"
        dataset.error_report = {
            "errors": [{"row": 0, "column": "file", "message": str(parse_err)}]
        }
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(parse_err),
        ) from parse_err

    # 3. Validate schema and business rules
    errors = validate_upload_schema(df)
    if errors:
        dataset.status = "failed"
        dataset.row_count = len(df)
        dataset.error_report = {"errors": errors}
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "message": "Dataset validation failed",
                "dataset_id": str(dataset.id),
                "error_count": len(errors),
                "errors": errors,
            },
        )

    # 4. Map columns for bulk insert
    col_map = {str(c).strip().lower(): c for c in df.columns}

    employees: list[Employee] = []
    for _, row in df.iterrows():
        emp = Employee(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            dataset_id=dataset.id,
            employee_id=str(row[col_map["employee_id"]]).strip(),
            department=str(row[col_map["department"]]).strip(),
            gender=str(row[col_map["gender"]]).strip(),
            ethnicity=str(row[col_map["ethnicity"]]).strip(),
            tenure=float(row[col_map["tenure"]]),
            job_level=str(row[col_map["job_level"]]).strip(),
            salary=(
                float(row[col_map["salary"]])
                if "salary" in col_map and pd.notna(row[col_map["salary"]])
                else None
            ),
            promoted_flag=(
                _parse_bool(row[col_map["promoted_flag"]])
                if "promoted_flag" in col_map
                else None
            ),
            attrited_flag=(
                _parse_bool(row[col_map["attrited_flag"]])
                if "attrited_flag" in col_map
                else None
            ),
            hire_date=(
                _parse_date(row[col_map["hire_date"]])
                if "hire_date" in col_map
                else None
            ),
        )
        employees.append(emp)

    db.add_all(employees)

    # 5. Mark dataset as completed
    dataset.status = "completed"
    dataset.row_count = len(employees)
    dataset.error_report = None
    await db.flush()

    return dataset

