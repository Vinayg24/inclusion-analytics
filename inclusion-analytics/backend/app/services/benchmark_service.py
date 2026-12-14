"""
UK Government Gender Pay Gap Reference Benchmarking Service.

Provides:
- Pure statutory gap percentage calculation: gap_percent(men_value, women_value)
- Global aggregate reference distribution percentiles (p10, p25, p50, p75, p90)
- Suppression enforcement: cells with < 30 reporting employers return 'insufficient_data'
- Tenant comparison with categorical percentile bands and explicit comparability disclaimers
- In-memory / cache acceleration
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple
import uuid

import numpy as np
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dataset import Dataset
from app.models.metric import MetricPayGap
from app.models.uk_gpg_benchmark import UKGPGBenchmark
from app.schemas.benchmark import (
    BenchmarkCompareResponse,
    BenchmarkDistributionResponse,
    BenchmarkMetaResponse,
    BenchmarkPercentiles,
    BenchmarkQuartilesAvg,
    BenchmarkSource,
)

logger = logging.getLogger(__name__)

# Minimum reporting employers threshold to prevent statistical skew and identification
MIN_EMPLOYERS_THRESHOLD = 30

# In-memory distribution cache with simple TTL
_DISTRIBUTION_CACHE: dict[str, tuple[float, BenchmarkDistributionResponse]] = {}
CACHE_TTL_SECONDS = 3600.0


def gap_percent(men_value: Optional[float], women_value: Optional[float]) -> Optional[float]:
    """
    Pure implementation of the UK Government statutory gender pay gap percentage definition:
    gap_percent = ((men_value - women_value) / men_value) * 100.0

    Formula source:
    The Equality Act 2010 (Gender Pay Gap Information) Regulations 2017:
    (A - B) / A * 100
    where A is male hourly rate and B is female hourly rate.

    Returns:
    - Positive (+): Men earn more than women.
    - Zero (0.0): Complete pay parity.
    - Negative (-): Women earn more than men.
    - None: Undefined if men_value <= 0 or either input is None.
    """
    if men_value is None or women_value is None:
        return None
    try:
        m = float(men_value)
        w = float(women_value)
    except (ValueError, TypeError):
        return None

    if m <= 0:
        return None

    return ((m - w) / m) * 100.0


async def get_benchmark_distribution(
    db: AsyncSession,
    year: int,
    sector: Optional[str] = None,
    size_band: Optional[str] = None,
    measure: str = "median",
) -> BenchmarkDistributionResponse:
    """
    Fetch aggregate reference distribution percentiles for UK reporting employers.
    Cells with fewer than 30 employers return status 'insufficient_data'.
    Never returns individual employer records.
    """
    normalized_measure = "mean" if str(measure).lower() == "mean" else "median"
    normalized_sector = sector if sector and sector.strip().lower() not in ("all", "", "none") else None
    normalized_size = size_band if size_band and size_band.strip().lower() not in ("all", "", "none") else None

    # Construct query conditions
    conditions = [UKGPGBenchmark.reporting_year == year]
    if normalized_sector:
        conditions.append(UKGPGBenchmark.sector == normalized_sector)
    if normalized_size:
        conditions.append(UKGPGBenchmark.employer_size_band == normalized_size)

    # Select target gap metric column
    target_col = (
        UKGPGBenchmark.diff_mean_hourly_percent
        if normalized_measure == "mean"
        else UKGPGBenchmark.diff_median_hourly_percent
    )
    conditions.append(target_col.isnot(None))

    stmt = select(
        target_col,
        UKGPGBenchmark.female_lower_quartile,
        UKGPGBenchmark.female_lower_middle_quartile,
        UKGPGBenchmark.female_upper_middle_quartile,
        UKGPGBenchmark.female_top_quartile,
    ).where(and_(*conditions))

    result = await db.execute(stmt)
    rows = result.all()
    n_employers = len(rows)

    if n_employers < MIN_EMPLOYERS_THRESHOLD:
        return BenchmarkDistributionResponse(
            status="insufficient_data",
            year=year,
            measure=normalized_measure,
            sector=normalized_sector,
            size_band=normalized_size,
            n_employers=n_employers,
            percentiles=None,
            quartiles_avg=None,
            message=(
                f"Fewer than {MIN_EMPLOYERS_THRESHOLD} reporting employers meet the selected criteria "
                f"({n_employers} found). Aggregate distribution suppressed to prevent statistical skew and identification."
            ),
            source=BenchmarkSource(),
        )

    # Extract gap values and quartiles
    gap_values = np.array([float(r[0]) for r in rows if r[0] is not None], dtype=float)

    # Calculate percentiles (p10, p25, p50, p75, p90)
    p10 = float(np.percentile(gap_values, 10))
    p25 = float(np.percentile(gap_values, 25))
    p50 = float(np.percentile(gap_values, 50))
    p75 = float(np.percentile(gap_values, 75))
    p90 = float(np.percentile(gap_values, 90))

    # Calculate average female quartiles
    f_lower = [float(r[1]) for r in rows if r[1] is not None]
    f_lower_mid = [float(r[2]) for r in rows if r[2] is not None]
    f_upper_mid = [float(r[3]) for r in rows if r[3] is not None]
    f_top = [float(r[4]) for r in rows if r[4] is not None]

    quartiles_avg = BenchmarkQuartilesAvg(
        lower_female=round(float(np.mean(f_lower)), 1) if f_lower else None,
        lower_middle_female=round(float(np.mean(f_lower_mid)), 1) if f_lower_mid else None,
        upper_middle_female=round(float(np.mean(f_upper_mid)), 1) if f_upper_mid else None,
        top_female=round(float(np.mean(f_top)), 1) if f_top else None,
    )

    return BenchmarkDistributionResponse(
        status="ok",
        year=year,
        measure=normalized_measure,
        sector=normalized_sector,
        size_band=normalized_size,
        n_employers=n_employers,
        percentiles=BenchmarkPercentiles(
            p10=round(p10, 1),
            p25=round(p25, 1),
            p50=round(p50, 1),
            p75=round(p75, 1),
            p90=round(p90, 1),
        ),
        quartiles_avg=quartiles_avg,
        message=None,
        source=BenchmarkSource(),
    )


async def compare_tenant_to_benchmark(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    dataset_id: Optional[uuid.UUID] = None,
    year: Optional[int] = None,
    sector: Optional[str] = None,
    size_band: Optional[str] = None,
    measure: str = "median",
) -> BenchmarkCompareResponse:
    """
    Compares the calling tenant's pay gap metric to the UK benchmark reference distribution.
    Returns categorical percentile bands ('below_p10', 'p10_to_p25', etc.).
    Suppressed or unavailable tenant values are never estimated.
    """
    # 1. Resolve dataset
    if dataset_id:
        d_stmt = select(Dataset).where(
            and_(Dataset.id == dataset_id, Dataset.tenant_id == tenant_id)
        )
    else:
        d_stmt = (
            select(Dataset)
            .where(Dataset.tenant_id == tenant_id)
            .order_by(Dataset.uploaded_at.desc())
            .limit(1)
        )
    d_res = await db.execute(d_stmt)
    dataset = d_res.scalars().first()

    tenant_provenance = dataset.data_provenance if dataset else "tenant_internal"

    # 2. Look up tenant's pay gap metric
    tenant_status = "unavailable"
    tenant_pay_gap: Optional[float] = None
    resolved_year = year or 2024

    if dataset:
        # Check institution-wide gender pay gap metric (department is None, job_level is None)
        m_stmt = select(MetricPayGap).where(
            and_(
                MetricPayGap.tenant_id == tenant_id,
                MetricPayGap.dataset_id == dataset.id,
                MetricPayGap.dimension == "gender",
                MetricPayGap.department.is_(None),
                MetricPayGap.job_level.is_(None),
                MetricPayGap.group_key.in_(["Female", "Women", "female", "women"]),
            )
        )
        m_res = await db.execute(m_stmt)
        metric = m_res.scalars().first()

        if metric:
            details = metric.details or {}
            detail_status = details.get("status")

            if detail_status in ("suppressed", "insufficient_data", "missing_salary"):
                tenant_status = "suppressed"
                tenant_pay_gap = None
            elif metric.value is not None:
                tenant_status = "available"
                tenant_pay_gap = round(float(metric.value), 1)

    # 3. Retrieve benchmark distribution
    benchmark_dist = await get_benchmark_distribution(
        db=db,
        year=resolved_year,
        sector=sector,
        size_band=size_band,
        measure=measure,
    )

    # 4. Determine categorical percentile band
    percentile_band = "unavailable"
    if tenant_status == "suppressed":
        percentile_band = "suppressed"
    elif benchmark_dist.status == "insufficient_data":
        percentile_band = "insufficient_data"
    elif tenant_status == "available" and benchmark_dist.percentiles:
        pts = benchmark_dist.percentiles
        gap = tenant_pay_gap
        if gap is not None:
            if gap < pts.p10:
                percentile_band = "below_p10"
            elif pts.p10 <= gap < pts.p25:
                percentile_band = "p10_to_p25"
            elif pts.p25 <= gap < pts.p50:
                percentile_band = "p25_to_p50"
            elif pts.p50 <= gap < pts.p75:
                percentile_band = "p50_to_p75"
            elif pts.p75 <= gap < pts.p90:
                percentile_band = "p75_to_p90"
            else:
                percentile_band = "above_p90"

    comparability = [
        "Units: UK statutory benchmark uses gross hourly pay rate; platform metric uses annual base salary / FTE equivalent.",
        "Population: UK benchmark reflects whole-employer UK payroll (250+ employees); platform reflects analysed dataset sample.",
        "Definition: Positive value indicates men earn more than women; 0% indicates equal pay; negative indicates women earn more.",
        "Not like-for-like: This reference distribution provides macro context, not a legal standard of compliance or fairness.",
    ]

    return BenchmarkCompareResponse(
        tenant_status=tenant_status,
        tenant_pay_gap=tenant_pay_gap,
        measure=benchmark_dist.measure,
        benchmark_status=benchmark_dist.status,
        benchmark_percentiles=benchmark_dist.percentiles,
        benchmark_n_employers=benchmark_dist.n_employers,
        percentile_band=percentile_band,
        comparability=comparability,
        tenant_provenance=tenant_provenance,
        source=BenchmarkSource(),
    )


async def get_benchmark_metadata(db: AsyncSession) -> BenchmarkMetaResponse:
    """Returns available years, sectors, size bands, and total reference record count."""
    years_stmt = (
        select(UKGPGBenchmark.reporting_year)
        .distinct()
        .order_by(UKGPGBenchmark.reporting_year.desc())
    )
    years_res = await db.execute(years_stmt)
    years = [int(y) for y in years_res.scalars().all()]

    sectors_stmt = (
        select(UKGPGBenchmark.sector)
        .distinct()
        .order_by(UKGPGBenchmark.sector.asc())
    )
    sectors_res = await db.execute(sectors_stmt)
    sectors = [str(s) for s in sectors_res.scalars().all() if s]

    sizes_stmt = (
        select(UKGPGBenchmark.employer_size_band)
        .distinct()
        .order_by(UKGPGBenchmark.employer_size_band.asc())
    )
    sizes_res = await db.execute(sizes_stmt)
    sizes = [str(sz) for sz in sizes_res.scalars().all() if sz and sz != "Unknown"]

    count_stmt = select(func.count(UKGPGBenchmark.id))
    count_res = await db.execute(count_stmt)
    total_records = count_res.scalar() or 0

    default_year = 2024 if 2024 in years else (years[0] if years else 2024)

    return BenchmarkMetaResponse(
        years=years,
        default_year=default_year,
        sectors=sectors,
        size_bands=sizes,
        total_records=int(total_records),
    )
