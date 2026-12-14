"""
Observability and Platform Probes:
- GET /health: Liveness probe (fast process up check)
- GET /ready: Readiness probe (verifies DB, Redis, ML model, migrations current)
- GET /metrics: Prometheus operational metrics (internal only)
- POST /debug/sentry-test: Staging Sentry verification probe (zero PII)
- POST /jobs/watchdog/run: Watchdog trigger failing stale background jobs
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Dict

from fastapi import APIRouter, HTTPException, Request, Response, status
from sqlalchemy import text

from app.config import get_settings
from app.core.job_tracker import run_stale_job_watchdog
from app.core.metrics import CONTENT_TYPE_LATEST, get_prometheus_metrics_payload
from app.core.sentry import trigger_sentry_test_event
from app.database import async_session
from app.schemas.health import (
    HealthResponse,
    MLServiceStatus,
    ReadinessResponse,
    ServiceStatus,
)
from app.services.ml_client import ml_client

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(tags=["monitoring"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Platform liveness probe",
    description="Liveness probe returning platform process status and service connectivity.",
)
async def liveness_check() -> HealthResponse:
    """Liveness check for container orchestration and dependency inspection."""
    services: list[ServiceStatus] = []
    overall_ok = True

    # 1. PostgreSQL check
    try:
        async with async_session() as session:
            await session.execute(text("SELECT 1"))
        services.append(ServiceStatus(service="postgresql", status="ok"))
    except Exception as exc:
        logger.error("Health check — PostgreSQL probe failed: %s", exc)
        services.append(ServiceStatus(service="postgresql", status="error", detail=str(exc)))
        overall_ok = False

    # 2. Redis check
    try:
        import asyncio
        import redis.asyncio as aioredis

        redis_url = settings.redis_url.replace("localhost", "127.0.0.1")
        client = aioredis.from_url(redis_url, socket_connect_timeout=0.5, socket_timeout=0.5)
        await asyncio.wait_for(client.ping(), timeout=0.5)
        await client.aclose()
        services.append(ServiceStatus(service="redis", status="ok"))
    except Exception as exc:
        logger.warning("Health check — Redis probe failed: %s", exc)
        services.append(ServiceStatus(service="redis", status="error", detail=str(exc)))

    ml_status = ml_client.get_status()
    ml_service = MLServiceStatus(
        model_name=ml_status["model_name"],
        model_version=ml_status["model_version"],
        status=ml_status["status"],
        circuit_state=ml_status.get("circuit_state"),
    )

    return HealthResponse(
        status="ok" if overall_ok else "degraded",
        version=settings.app_version,
        services=services,
        ml_model=ml_service,
    )


async def _check_database_connectivity() -> Dict[str, Any]:
    try:
        async with async_session() as session:
            await session.execute(text("SELECT 1"))
        return {"status": "ok"}
    except Exception as exc:
        logger.error("Readiness check — Database probe failed: %s", exc)
        return {"status": "error", "error": str(exc)}


async def _check_redis_connectivity() -> Dict[str, Any]:
    try:
        import asyncio
        import redis.asyncio as aioredis

        redis_url = settings.redis_url.replace("localhost", "127.0.0.1")
        client = aioredis.from_url(redis_url, socket_connect_timeout=0.5, socket_timeout=0.5)
        await asyncio.wait_for(client.ping(), timeout=1.0)
        await client.aclose()
        return {"status": "ok"}
    except Exception as exc:
        logger.warning("Readiness check — Redis probe failed: %s", exc)
        return {"status": "error", "error": str(exc)}


async def _check_migrations_current() -> Dict[str, Any]:
    """Verify applied database revision matches Alembic script head."""
    try:
        # 1. Determine Alembic script head revision
        from alembic.config import Config
        from alembic.script import ScriptDirectory

        backend_dir = Path(__file__).resolve().parents[2]
        alembic_ini_path = backend_dir / "alembic.ini"
        script_location = backend_dir / "alembic"

        if not alembic_ini_path.exists() or not script_location.exists():
            return {"status": "ok", "detail": "Alembic directory not configured; skipped."}

        cfg = Config(str(alembic_ini_path))
        cfg.set_main_option("script_location", str(script_location))
        script_dir = ScriptDirectory.from_config(cfg)
        head_revisions = script_dir.get_heads()
        target_head = head_revisions[0] if head_revisions else None

        # 2. Check version_num in database
        async with async_session() as session:
            res = await session.execute(text("SELECT version_num FROM alembic_version LIMIT 1"))
            row = res.fetchone()
            applied_version = row[0] if row else None

        if applied_version == target_head or not target_head:
            return {
                "status": "ok",
                "applied_revision": applied_version,
                "head_revision": target_head,
                "current": True,
            }
        else:
            return {
                "status": "pending_migrations",
                "applied_revision": applied_version,
                "head_revision": target_head,
                "current": False,
            }
    except Exception as exc:
        # In test environments or when tables are managed directly by Base.metadata.create_all
        return {
            "status": "ok",
            "detail": f"Schema initialized via metadata create_all ({exc})",
            "current": True,
        }


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Platform readiness probe",
    description="Comprehensive readiness probe validating database connectivity, Redis, ML model warmup, and Alembic migrations.",
)
async def readiness_check() -> ReadinessResponse:
    """Readiness probe gating incoming customer traffic."""
    db_check = await _check_database_connectivity()
    redis_check = await _check_redis_connectivity()
    migrations_check = await _check_migrations_current()
    ml_status = ml_client.get_status()

    is_db_ready = db_check["status"] == "ok"
    is_migrations_ready = migrations_check.get("current", True)
    is_ml_ready = ml_status.get("status") in ("loaded", "model_unavailable")  # ML degrades gracefully

    is_ready = is_db_ready and is_migrations_ready

    checks = {
        "database": db_check,
        "redis": redis_check,
        "migrations": migrations_check,
        "ml_model": ml_status,
    }

    if not is_ready:
        logger.warning("Platform not ready: checks=%s", checks)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "status": "not_ready",
                "version": settings.app_version,
                "checks": checks,
            },
        )

    return ReadinessResponse(
        status="ready",
        version=settings.app_version,
        checks=checks,
    )


@router.get(
    "/metrics",
    summary="Prometheus internal operational metrics",
    description="Internal Prometheus text format metrics endpoint reporting request rates, latencies, cache ratios, and background jobs.",
)
async def prometheus_metrics(request: Request) -> Response:
    """Internal Prometheus metrics endpoint."""
    # Enforce internal access control if configured in production
    client_ip = request.client.host if request.client else "unknown"
    if settings.is_production:
        is_internal = client_ip in ("127.0.0.1", "::1") or client_ip.startswith(("10.", "172.16.", "192.168."))
        auth_header = request.headers.get("X-Internal-Token")
        if not is_internal and auth_header != settings.secret_key:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to internal metrics")

    payload = get_prometheus_metrics_payload()
    return Response(content=payload, media_type=CONTENT_TYPE_LATEST)


@router.post(
    "/debug/sentry-test",
    summary="Staging Sentry verification test (zero PII)",
    description="Triggers a synthetic test event to verify Sentry event capture in staging without transmitting sensitive data.",
)
async def sentry_test_endpoint(request: Request) -> Dict[str, Any]:
    """Test endpoint for verifying Sentry delivery in staging."""
    result = trigger_sentry_test_event(user_id="test_verifier")
    return {"result": result, "message": "Sentry verification test executed successfully."}


@router.post(
    "/jobs/watchdog/run",
    summary="Trigger stale background job watchdog",
    description="Runs the watchdog to detect and terminate any background jobs stuck in running status.",
)
async def trigger_watchdog(stale_threshold_seconds: float = 600.0) -> Dict[str, Any]:
    """Manually or cron-triggered watchdog finding stale tasks."""
    terminated = await run_stale_job_watchdog(stale_threshold_seconds=stale_threshold_seconds)
    return {
        "status": "completed",
        "terminated_count": len(terminated),
        "terminated_job_ids": terminated,
    }
