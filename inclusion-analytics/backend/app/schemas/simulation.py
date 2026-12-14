"""
Pydantic schemas for Workforce Representation Scenario Simulation.
"""
from __future__ import annotations

import uuid
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class SimulationRequest(BaseModel):
    dataset_id: Optional[uuid.UUID] = Field(None, description="Optional specific dataset UUID")
    dimension: str = Field("gender", description="Demographic dimension: 'gender' or 'ethnicity'")
    focal_group: str = Field(..., min_length=1, description="Underrepresented or focal group to project (e.g. 'Female')")
    reference_group: Optional[str] = Field(None, description="Dominant or comparison reference group (e.g. 'Male')")
    years: int = Field(5, ge=1, le=10, description="Projection horizon (1 to 10 years)")
    n_simulations: int = Field(500, ge=100, le=2000, description="Monte Carlo simulation iterations")
    seed: Optional[int] = Field(42, description="Random seed for reproducible stochastic paths")
    promotion_gap_reduction_pct: float = Field(
        0.0, ge=0.0, le=100.0, description="Percentage of promotion gap to close (0 to 100%)"
    )
    attrition_delta_pct: float = Field(
        0.0, ge=-10.0, le=10.0, description="Percentage point shift in focal attrition (-10.0 to +10.0 pts)"
    )
    target_hiring_pct: Optional[float] = Field(
        None, ge=0.0, le=100.0, description="Target focal group share of new hires (0.0 to 100.0%)"
    )


class LevelProjectionItem(BaseModel):
    level: str = Field(..., description="Job level name")
    focal_headcount_median: Optional[int] = Field(None, description="Median projected focal headcount")
    total_headcount_median: Optional[int] = Field(None, description="Median projected total headcount")
    representation_median: Optional[float] = Field(None, description="Median projected focal proportion (0.0 to 1.0)")
    suppressed: bool = Field(False, description="True if cell was suppressed for privacy (count < 5)")


class YearlyProjection(BaseModel):
    year: int = Field(..., description="Simulation year (0 = current snapshot, 1..T = future years)")
    representation_median: Optional[float] = Field(None, description="Median overall focal representation (0.0 to 1.0)")
    representation_p10: Optional[float] = Field(None, description="10th percentile bound (80% CI lower)")
    representation_p90: Optional[float] = Field(None, description="90th percentile bound (80% CI upper)")
    focal_headcount_median: Optional[int] = Field(None, description="Median total focal headcount")
    total_headcount_median: Optional[int] = Field(None, description="Median total organization headcount")
    suppressed: bool = Field(False, description="True if overall cell was suppressed (< 5 individuals)")
    levels: List[LevelProjectionItem] = Field(default_factory=list, description="Per-job-level projections")


class ModelAssumptions(BaseModel):
    baseline_promotion_rates: Dict[str, float] = Field(default_factory=dict)
    scenario_promotion_rates: Dict[str, float] = Field(default_factory=dict)
    baseline_attrition_rates: Dict[str, float] = Field(default_factory=dict)
    scenario_attrition_rates: Dict[str, float] = Field(default_factory=dict)
    baseline_hiring_mix: Dict[str, float] = Field(default_factory=dict)
    scenario_hiring_mix: Dict[str, float] = Field(default_factory=dict)
    job_levels: List[str] = Field(default_factory=list)
    sample_sizes: Dict[str, int] = Field(default_factory=dict)


class NotModelledGroup(BaseModel):
    group: str = Field(..., description="Demographic group name")
    reason: str = Field(..., description="Reason for exclusion from Markov rate estimation")


class SimulationResponse(BaseModel):
    status: str = Field("ok", description="Status code: 'ok', 'gated', or 'insufficient_data'")
    dimension: str = Field(..., description="Demographic dimension")
    focal_group: str = Field(..., description="Focal demographic group")
    reference_group: str = Field(..., description="Reference demographic group")
    years: int = Field(..., description="Projection horizon")
    n_simulations: int = Field(..., description="Monte Carlo path iterations")
    seed: int = Field(..., description="Random seed used")
    disclaimer: str = Field(
        "Illustrative scenario, not a forecast.",
        description="Mandatory transparency notice",
    )
    baseline: List[YearlyProjection] = Field(..., description="Counterfactual baseline projections if nothing changes")
    scenario: List[YearlyProjection] = Field(..., description="Policy scenario projections under adjusted parameters")
    assumptions: ModelAssumptions = Field(..., description="Explicit model parameters and baseline estimates")
    not_modelled: List[NotModelledGroup] = Field(default_factory=list, description="Excluded small groups")
