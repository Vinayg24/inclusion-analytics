"""
FastAPI application factory.

Configures OpenAPI documentation, structured logging, CORS, rate limiting,
centralized exception handlers, and API routers.
"""
from __future__ import annotations

import os
import sys

# Ensure repository root is on sys.path so 'ml' module is discoverable
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html
from slowapi.middleware import SlowAPIMiddleware

from app.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.job_tracker import run_stale_job_watchdog
from app.core.limiter import limiter
from app.core.logging_config import setup_logging
from app.core.metrics import PrometheusMetricsMiddleware
from app.core.sentry import init_sentry
from app.database import Base, engine
from app.middleware.request_id import RequestIDMiddleware
from app.middleware.security import (
    RequestSizeLimitMiddleware,
    RequestTimeoutMiddleware,
    SecurityHeadersMiddleware,
)
import app.models  # noqa: F401
from app.routers import auth as auth_router
from app.routers import datasets as datasets_router
from app.routers import health
from app.routers import metrics as metrics_router
from app.routers import ml as ml_router
from app.routers import alerts as alerts_router
from app.routers import audit_log as audit_log_router
from app.routers import exports as exports_router
from app.routers import privacy as privacy_router
from app.routers import tenants as tenants_router
from app.routers import benchmarks as benchmarks_router
from app.routers import assistant as assistant_router
from app.routers import simulation as simulation_router
from app.routers import reports as reports_router

settings = get_settings()
logger = logging.getLogger(__name__)

TAGS_METADATA = [
    {
        "name": "health",
        "description": "System health checks for PostgreSQL and Redis connectivity.",
    },
    {
        "name": "tenants",
        "description": "Tenant onboarding and institutional boundary setup.",
    },
    {
        "name": "auth",
        "description": "Authentication, session rotation, profile inspection, and user invitation.",
    },
    {
        "name": "datasets",
        "description": "HR dataset ingestion, validation reporting, and dataset inspection.",
    },
    {
        "name": "metrics",
        "description": "Core inclusion metric calculation and recomputation pipeline.",
    },
]

DESCRIPTION = """
### Explainable Inclusion Analytics Platform API

Multi-tenant SaaS where institutions upload HR data, explore diversity/equity metrics,
and obtain explainable ML predictions with statistical privacy protection.

#### Key Features:
- **Tenant Isolation**: Row-level tenant partitioning on all domain models.
- **Privacy Suppression**: Groups with headcount < 5 are suppressed with complementary protection.
- **Auditing**: Every critical event (logins, uploads, invites) is immutably logged.
- **Security**: Strict JWT rotation, bcrypt password hashing, and rate limiting.
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle events and graceful shutdown."""
    setup_logging()
    init_sentry()
    logger.info("Inclusion Analytics Platform initializing...")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database schemas verified/initialized.")
    except Exception as exc:
        logger.warning("Could not auto-initialize DB schemas on startup: %s", exc)

    # Initialize ML client once at startup
    try:
        from app.services.ml_client import ml_client
        ml_client.initialize()
    except Exception as exc:
        logger.warning("Could not initialize ML client at startup: %s", exc)

    # Start APScheduler for optional monthly Inclusion Report cron execution
    scheduler = None
    if not settings.is_test:
        try:
            from apscheduler.schedulers.asyncio import AsyncIOScheduler
            from apscheduler.triggers.cron import CronTrigger
            from app.database import async_session
            from app.services.report_service import run_scheduled_monthly_reports

            async def _scheduled_reports_tick():
                async with async_session() as db:
                    await run_scheduled_monthly_reports(db, async_session)

            scheduler = AsyncIOScheduler(timezone="UTC")
            scheduler.add_job(
                _scheduled_reports_tick,
                CronTrigger(minute=5),  # Hourly evaluation of tenant day/hour schedule (idempotent per month)
                id="monthly_inclusion_reports",
                replace_existing=True,
            )
            scheduler.start()
            logger.info("APScheduler initialized for idempotent monthly report schedules.")
        except Exception as sched_exc:
            logger.warning("Failed to start APScheduler for monthly reports: %s", sched_exc)

    yield

    # ── Graceful Shutdown ──────────────────────────────────────────────────
    logger.info("Inclusion Analytics Platform graceful shutdown initiated...")
    if scheduler is not None:
        try:
            scheduler.shutdown(wait=False)
        except Exception as sched_err:
            logger.debug("Scheduler shutdown error: %s", sched_err)
    try:
        # Check and fail any stale background jobs before terminating
        await run_stale_job_watchdog(stale_threshold_seconds=60.0)
    except Exception as w_exc:
        logger.error("Watchdog shutdown check error: %s", w_exc)

    try:
        await engine.dispose()
        logger.info("Database connection pools cleanly disposed.")
    except Exception as db_exc:
        logger.error("Error disposing database engine: %s", db_exc)

    logger.info("Inclusion Analytics Platform shutdown complete.")


def create_app() -> FastAPI:
    """Build and configure the FastAPI application instance."""
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=DESCRIPTION,
        openapi_tags=TAGS_METADATA,
        docs_url=None,
        redoc_url=None,
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # ── Interactive Documentation Routes (Resilient Cloudflare CDN) ───────
    @app.get("/docs", include_in_schema=False)
    async def custom_swagger_ui_html():
        return get_swagger_ui_html(
            openapi_url=app.openapi_url or "/openapi.json",
            title=f"{app.title} - Swagger UI",
            oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
            swagger_js_url="https://cdnjs.cloudflare.com/ajax/libs/swagger-ui/5.11.0/swagger-ui-bundle.min.js",
            swagger_css_url="https://cdnjs.cloudflare.com/ajax/libs/swagger-ui/5.11.0/swagger-ui.min.css",
            swagger_favicon_url="https://fastapi.tiangolo.com/img/favicon.png",
        )

    @app.get("/redoc", include_in_schema=False)
    async def redoc_html():
        return get_redoc_html(
            openapi_url=app.openapi_url or "/openapi.json",
            title=f"{app.title} - ReDoc",
            redoc_js_url="https://cdnjs.cloudflare.com/ajax/libs/redoc/2.1.3/redoc.standalone.min.js",
        )

    # ── Observability & Telemetry Middlewares ──────────────────────────────
    app.add_middleware(PrometheusMetricsMiddleware)
    app.add_middleware(RequestIDMiddleware)

    # ── Security Middlewares ───────────────────────────────────────────────
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestSizeLimitMiddleware, max_size_bytes=settings.max_request_size_bytes)
    app.add_middleware(RequestTimeoutMiddleware, timeout_seconds=settings.request_timeout_seconds)

    # ── Rate limiting ─────────────────────────────────────────────────────
    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)

    # ── CORS ─────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        allow_headers=["*"],
    )

    # ── Exception handlers ────────────────────────────────────────────────
    register_exception_handlers(app)

    # ── Routers ───────────────────────────────────────────────────────────
    app.include_router(health.router)
    app.include_router(tenants_router.router)
    app.include_router(auth_router.router)
    app.include_router(datasets_router.router)
    app.include_router(metrics_router.router)
    app.include_router(ml_router.router)
    app.include_router(alerts_router.router)
    app.include_router(audit_log_router.router)
    app.include_router(exports_router.router)
    app.include_router(privacy_router.router)
    app.include_router(benchmarks_router.router)
    app.include_router(assistant_router.router)
    app.include_router(simulation_router.router)
    app.include_router(reports_router.router)

    return app


app = create_app()
