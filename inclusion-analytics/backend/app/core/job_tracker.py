"""
Background Job Lifecycle Tracker and Stale-Job Watchdog.

Provides centralized job status tracking:
- States: QUEUED -> RUNNING -> SUCCEEDED | FAILED
- Detailed human-readable error logging (with PII scrubbing)
- Watchdog background task preventing any job from remaining stuck in "processing"
- Prometheus metrics tracking execution duration and failure rates
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from enum import Enum
import logging
import time
from typing import Any, Dict, List, Optional
import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.log_scrubber import scrub_sensitive_data
from app.core.metrics import (
    record_background_job,
    set_queue_depth,
)
from app.database import async_session

logger = logging.getLogger(__name__)


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


# In-memory fast status cache and registry
_active_jobs: Dict[str, Dict[str, Any]] = {}
_jobs_lock = asyncio.Lock()


async def register_job(
    job_type: str,
    tenant_id: uuid.UUID,
    dataset_id: Optional[uuid.UUID] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> str:
    """Register a new job in QUEUED status."""
    job_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)

    job_record = {
        "job_id": job_id,
        "job_type": job_type,
        "tenant_id": str(tenant_id),
        "dataset_id": str(dataset_id) if dataset_id else None,
        "status": JobStatus.QUEUED.value,
        "created_at": now,
        "started_at": None,
        "completed_at": None,
        "updated_at": now,
        "error_message": None,
        "start_perf_time": None,
        "metadata": metadata or {},
    }

    async with _jobs_lock:
        _active_jobs[job_id] = job_record
        # Update queue depth
        queued_count = sum(
            1 for j in _active_jobs.values()
            if j["job_type"] == job_type and j["status"] in (JobStatus.QUEUED.value, JobStatus.RUNNING.value)
        )
        set_queue_depth(job_type, queued_count)

    logger.info("Background job [%s] registered (type=%s, tenant=%s).", job_id, job_type, tenant_id)
    return job_id


async def start_job(job_id: str) -> None:
    """Transition job to RUNNING status."""
    async with _jobs_lock:
        if job_id in _active_jobs:
            now = datetime.now(timezone.utc)
            _active_jobs[job_id]["status"] = JobStatus.RUNNING.value
            _active_jobs[job_id]["started_at"] = now
            _active_jobs[job_id]["updated_at"] = now
            _active_jobs[job_id]["start_perf_time"] = time.perf_counter()
            logger.info("Background job [%s] started execution.", job_id)


async def complete_job(job_id: str, success: bool, error: Optional[str] = None) -> None:
    """Mark job as SUCCEEDED or FAILED and record Prometheus metrics."""
    duration = 0.0
    job_type = "generic_task"

    async with _jobs_lock:
        if job_id in _active_jobs:
            job = _active_jobs[job_id]
            job_type = job["job_type"]
            start_time = job.get("start_perf_time")
            if start_time:
                duration = time.perf_counter() - start_time

            now = datetime.now(timezone.utc)
            job["completed_at"] = now
            job["updated_at"] = now

            if success:
                job["status"] = JobStatus.SUCCEEDED.value
                logger.info("Background job [%s] completed successfully in %.2fs.", job_id, duration)
            else:
                job["status"] = JobStatus.FAILED.value
                sanitized_error = scrub_sensitive_data(error or "Unknown background job error")
                job["error_message"] = sanitized_error
                logger.error("Background job [%s] failed after %.2fs: %s", job_id, duration, sanitized_error)

            # Update queue depth gauge
            queued_count = sum(
                1 for j in _active_jobs.values()
                if j["job_type"] == job_type and j["status"] in (JobStatus.QUEUED.value, JobStatus.RUNNING.value)
            )
            set_queue_depth(job_type, queued_count)

    # Record Prometheus metrics histogram
    record_background_job(job_type, "succeeded" if success else "failed", duration)


async def get_job_status(job_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve current lifecycle status for a job."""
    async with _jobs_lock:
        if job_id in _active_jobs:
            job = _active_jobs[job_id].copy()
            # Do not expose internal perf time
            job.pop("start_perf_time", None)
            return job
    return None


async def run_stale_job_watchdog(stale_threshold_seconds: float = 600.0) -> List[str]:
    """
    Watchdog task: finds any job stuck in 'running' status exceeding stale_threshold_seconds.
    Marks them FAILED with a descriptive error message and updates underlying database models.
    """
    stale_job_ids: List[str] = []
    now = datetime.now(timezone.utc)

    async with _jobs_lock:
        for job_id, job in list(_active_jobs.items()):
            if job["status"] == JobStatus.RUNNING.value:
                updated_at = job.get("updated_at") or job.get("created_at")
                if updated_at:
                    elapsed = (now - updated_at).total_seconds()
                    if elapsed > stale_threshold_seconds:
                        stale_job_ids.append(job_id)
                        job["status"] = JobStatus.FAILED.value
                        job["completed_at"] = now
                        job["updated_at"] = now
                        job["error_message"] = (
                            f"WATCHDOG_STALE_JOB_TIMEOUT: Job processing exceeded {stale_threshold_seconds:.0f}s ceiling."
                        )
                        logger.warning(
                            "Watchdog terminated stale job [%s] (elapsed=%.1fs > threshold=%.1fs).",
                            job_id,
                            elapsed,
                            stale_threshold_seconds,
                        )
                        record_background_job(job["job_type"], "failed_stale", elapsed)

    # If any stale jobs were associated with datasets, mark dataset status failed in DB
    if stale_job_ids:
        try:
            async with async_session() as session:
                from app.models.dataset import Dataset
                for jid in stale_job_ids:
                    ds_id = _active_jobs.get(jid, {}).get("dataset_id")
                    if ds_id:
                        try:
                            ds_uuid = uuid.UUID(ds_id)
                            stmt = (
                                update(Dataset)
                                .where(Dataset.id == ds_uuid, Dataset.status.in_(["pending", "processing"]))
                                .values(
                                    status="failed",
                                    error_report={"error": "Background ingestion timed out; watchdog failed stale task."}
                                )
                            )
                            await session.execute(stmt)
                        except Exception as db_err:
                            logger.error("Failed to update database for stale dataset %s: %s", ds_id, db_err)
                await session.commit()
        except Exception as exc:
            logger.error("Watchdog database reconciliation encountered error: %s", exc)

    return stale_job_ids

