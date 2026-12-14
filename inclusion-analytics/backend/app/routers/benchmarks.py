"""
UK Government Gender Pay Gap Reference Benchmarking Router.

Exposes:
- GET /benchmarks/meta: Available years, sectors, size bands, and total reference records
- GET /benchmarks/gender-pay-gap: Aggregate distribution percentiles (p10, p25, p50, p75, p90)
- GET /benchmarks/compare: Tenant comparison against national/sector reference distributions

Security & Privacy Guarantees:
- RBAC: Admin and Viewer roles supported; pay gap view permission enforced on /compare
- Differential Privacy & Suppression: Cohorts with < 30 employers return 'insufficient_data'
- Zero Individual Data: Employer names and identifying details are never stored or returned
- Audit Logging: All views are immutably logged with tenant and user attribution
- Caching: Responses are cached with cache keys incorporating the caller's role
"""
from __future__ import annotations

import hashlib
import json
import logging
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.cache import get_metrics_cache, set_metrics_cache
from app.dependencies import get_db
from app.middleware.jwt_auth import get_current_user
from app.models.user import User
from app.routers.metrics import _can_user_access_pay_gap
from app.schemas.benchmark import (
    BenchmarkCompareResponse,
    BenchmarkDistributionResponse,
    BenchmarkMetaResponse,
)
from app.services.audit_service import log_audit_event
from app.services.benchmark_service import (
    compare_tenant_to_benchmark,
    get_benchmark_distribution,
    get_benchmark_metadata,
)

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/benchmarks", tags=["benchmarks"])

ACTION_BENCHMARK_DISTRIBUTION_VIEWED: str = "BENCHMARK_DISTRIBUTION_VIEWED"
ACTION_BENCHMARK_COMPARE_VIEWED: str = "BENCHMARK_COMPARE_VIEWED"
BENCHMARK_CACHE_TTL = 3600  # 1 hour cache TTL for public reference distributions


@router.get(
    "/meta",
    response_model=BenchmarkMetaResponse,
    status_code=status.HTTP_200_OK,
    summary="Available benchmark reporting years, sectors, size bands, and counts",
)
async def get_benchmark_meta_endpoint(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BenchmarkMetaResponse:
    """
    Returns reference metadata: available reporting years, sectors, size bands,
    and total reference records loaded from the UK Government Gender Pay Gap Service.
    Accessible to all authenticated users.
    """
    cache_key = "benchmarks:meta"
    cached = await get_metrics_cache(cache_key)
    if cached:
        return BenchmarkMetaResponse(**cached)

    meta = await get_benchmark_metadata(db=db)
    await set_metrics_cache(cache_key, meta.model_dump(), ttl_seconds=BENCHMARK_CACHE_TTL)
    return meta


@router.get(
    "/gender-pay-gap",
    response_model=BenchmarkDistributionResponse,
    status_code=status.HTTP_200_OK,
    summary="Aggregate UK Gender Pay Gap distribution percentiles",
)
async def get_gender_pay_gap_benchmark(
    year: int = Query(2024, description="Reporting snapshot year (e.g. 2017..2025)"),
    sector: Optional[str] = Query(None, description="Standard Industrial Classification (SIC) Section"),
    size_band: Optional[str] = Query(None, description="Employer size band"),
    measure: str = Query("median", description="'median' or 'mean' hourly pay gap"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BenchmarkDistributionResponse:
    """
    Returns aggregate distribution percentiles (p10, p25, p50, p75, p90) for UK reporting employers.
    If fewer than 30 employers meet the criteria, the cell returns 'insufficient_data'.
    Never returns individual employer records.
    """
    role_name = current_user.role_obj.name if current_user.role_obj else "viewer"
    cache_key = (
        f"benchmarks:dist:{year}:{sector or 'all'}:{size_band or 'all'}:{measure}:{role_name}"
    )
    cached = await get_metrics_cache(cache_key)
    if cached:
        return BenchmarkDistributionResponse(**cached)

    distribution = await get_benchmark_distribution(
        db=db,
        year=year,
        sector=sector,
        size_band=size_band,
        measure=measure,
    )

    # Immutably log access
    await log_audit_event(
        action=ACTION_BENCHMARK_DISTRIBUTION_VIEWED,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource=f"benchmarks/gender-pay-gap?year={year}&sector={sector or 'all'}&measure={measure}",
        details={
            "year": year,
            "sector": sector,
            "size_band": size_band,
            "measure": measure,
            "status": distribution.status,
            "n_employers": distribution.n_employers,
        },
    )

    await set_metrics_cache(cache_key, distribution.model_dump(), ttl_seconds=BENCHMARK_CACHE_TTL)
    return distribution


@router.get(
    "/compare",
    response_model=BenchmarkCompareResponse,
    status_code=status.HTTP_200_OK,
    summary="Compare institution's pay gap against UK public reference distribution",
)
async def compare_to_benchmark(
    dataset_id: Optional[uuid.UUID] = Query(None, description="Tenant dataset UUID"),
    year: Optional[int] = Query(None, description="Reference benchmark year (defaults to 2024 or dataset year)"),
    sector: Optional[str] = Query(None, description="Benchmark sector filter"),
    size_band: Optional[str] = Query(None, description="Benchmark size band filter"),
    measure: str = Query("median", description="'median' or 'mean' hourly pay gap"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BenchmarkCompareResponse:
    """
    Compares the calling tenant's pay gap metric to the UK benchmark reference distribution.
    Returns categorical percentile bands ('below_p10', 'p10_to_p25', 'p25_to_p50', etc.).
    Suppressed or unavailable tenant values are never estimated.
    """
    # Enforce RBAC permission on pay gap inspection
    if not _can_user_access_pay_gap(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Viewing pay gap benchmarks is restricted for your role. Contact an administrator for access.",
        )

    role_name = current_user.role_obj.name if current_user.role_obj else "viewer"
    cache_key = (
        f"benchmarks:comp:{current_user.tenant_id}:{dataset_id or 'latest'}:"
        f"{year or 'default'}:{sector or 'all'}:{size_band or 'all'}:{measure}:{role_name}"
    )
    cached = await get_metrics_cache(cache_key)
    if cached:
        return BenchmarkCompareResponse(**cached)

    comparison = await compare_tenant_to_benchmark(
        db=db,
        tenant_id=current_user.tenant_id,
        dataset_id=dataset_id,
        year=year,
        sector=sector,
        size_band=size_band,
        measure=measure,
    )

    # Immutably log comparison audit event
    await log_audit_event(
        action=ACTION_BENCHMARK_COMPARE_VIEWED,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource=f"benchmarks/compare?dataset={dataset_id or 'latest'}&year={year or 'default'}&measure={measure}",
        details={
            "tenant_status": comparison.tenant_status,
            "benchmark_status": comparison.benchmark_status,
            "percentile_band": comparison.percentile_band,
            "measure": measure,
        },
    )

    await set_metrics_cache(cache_key, comparison.model_dump(), ttl_seconds=BENCHMARK_CACHE_TTL)
    return comparison

