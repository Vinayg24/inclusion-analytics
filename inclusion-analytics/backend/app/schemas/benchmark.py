"""
Pydantic Schemas for UK Government Gender Pay Gap Reference Benchmarking.
"""
from __future__ import annotations

from typing import List, Optional
import uuid

from pydantic import BaseModel, Field


class BenchmarkPercentiles(BaseModel):
    """Distribution percentiles for reporting employers."""
    p10: float = Field(..., description="10th percentile")
    p25: float = Field(..., description="25th percentile (lower quartile)")
    p50: float = Field(..., description="50th percentile (median)")
    p75: float = Field(..., description="75th percentile (upper quartile)")
    p90: float = Field(..., description="90th percentile")


class BenchmarkQuartilesAvg(BaseModel):
    """Average proportion of female employees across pay quartiles."""
    lower_female: Optional[float] = Field(None, description="Average % female in lower quartile")
    lower_middle_female: Optional[float] = Field(None, description="Average % female in lower-middle quartile")
    upper_middle_female: Optional[float] = Field(None, description="Average % female in upper-middle quartile")
    top_female: Optional[float] = Field(None, description="Average % female in top quartile")


class BenchmarkSource(BaseModel):
    """Legal source attribution metadata."""
    name: str = "UK Government Gender Pay Gap Service"
    licence: str = "Open Government Licence v3.0 (OGL v3.0)"
    attribution: str = "Contains public sector information licensed under the Open Government Licence v3.0."
    url: str = "https://gender-pay-gap.service.gov.uk"


class BenchmarkDistributionResponse(BaseModel):
    """Response schema for GET /benchmarks/gender-pay-gap."""
    status: str = Field(..., description="'ok' or 'insufficient_data'")
    year: int = Field(..., description="Reporting year")
    measure: str = Field(..., description="'median' or 'mean'")
    sector: Optional[str] = Field(None, description="SIC Sector name or null for all")
    size_band: Optional[str] = Field(None, description="Employer size band or null for all")
    n_employers: int = Field(..., description="Number of reporting employers in cohort")
    percentiles: Optional[BenchmarkPercentiles] = Field(
        None, description="Percentile breakdown (null if n_employers < 30)"
    )
    quartiles_avg: Optional[BenchmarkQuartilesAvg] = Field(
        None, description="Average quartile proportions (null if n_employers < 30)"
    )
    message: Optional[str] = Field(
        None, description="Explanatory message if insufficient data (< 30 employers)"
    )
    source: BenchmarkSource = Field(default_factory=BenchmarkSource)


class BenchmarkCompareResponse(BaseModel):
    """Response schema for GET /benchmarks/compare."""
    tenant_status: str = Field(
        ..., description="'available', 'suppressed', or 'unavailable'"
    )
    tenant_pay_gap: Optional[float] = Field(
        None, description="Tenant's own pay gap % (null if suppressed or unavailable)"
    )
    measure: str = Field("median", description="'median' or 'mean'")
    benchmark_status: str = Field(
        ..., description="'ok' or 'insufficient_data'"
    )
    benchmark_percentiles: Optional[BenchmarkPercentiles] = Field(
        None, description="Benchmark distribution percentiles"
    )
    benchmark_n_employers: int = Field(
        ..., description="Number of employers in benchmark reference group"
    )
    percentile_band: str = Field(
        ...,
        description="Categorical position: 'below_p10', 'p10_to_p25', 'p25_to_p50', 'p50_to_p75', 'p75_to_p90', 'above_p90', 'suppressed', or 'insufficient_data'",
    )
    comparability: List[str] = Field(
        ..., description="List of methodological and unit differences"
    )
    tenant_provenance: str = Field(
        "tenant_internal", description="'tenant_internal' or 'public_survey'"
    )
    source: BenchmarkSource = Field(default_factory=BenchmarkSource)


class BenchmarkMetaResponse(BaseModel):
    """Response schema for GET /benchmarks/meta."""
    years: List[int] = Field(..., description="List of reporting years loaded")
    default_year: int = Field(..., description="Default selected reporting year")
    sectors: List[str] = Field(..., description="List of available SIC sectors")
    size_bands: List[str] = Field(..., description="List of employer size bands")
    total_records: int = Field(..., description="Total reference records in global table")
    licence: str = "Open Government Licence v3.0 (OGL v3.0)"
    attribution: str = "Contains public sector information licensed under the Open Government Licence v3.0."

