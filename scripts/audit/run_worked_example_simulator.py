"""
Worked Example: Workforce Representation Scenario Simulator on Demo University Dataset.

Executes real Markov cohort Monte Carlo simulation on the 1,500-employee synthetic demo dataset,
prints real numerical findings, and enforces all privacy, uncertainty, and methodological boundary declarations.
"""
from __future__ import annotations

import asyncio
import os
import sys
import uuid
from pathlib import Path

# Paths
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = REPO_ROOT / "inclusion-analytics" / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.config import get_settings
from app.schemas.simulation import SimulationRequest
from app.services.simulation_service import run_scenario_simulation


async def run_example():
    settings = get_settings()
    db_path = BACKEND_DIR / "inclusion.db"
    database_url = f"sqlite+aiosqlite:///{db_path}"

    engine = create_async_engine(database_url, echo=False)
    session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

    tenant_id = uuid.UUID("b1fd9fc1b7944469a63401442ce95042")  # Demo University
    dataset_id = uuid.UUID("cb25c63e4a2c47f8bb9077e68d16bf93")

    request = SimulationRequest(
        dataset_id=dataset_id,
        dimension="gender",
        focal_group="Female",
        reference_group="Male",
        years=5,
        n_simulations=1000,
        seed=42,
        promotion_gap_reduction_pct=50.0,
        attrition_delta_pct=-2.0,
        target_hiring_pct=45.0,
    )

    async with session_factory() as session:
        result = await run_scenario_simulation(session, tenant_id, request)

    print("\n" + "=" * 80)
    print("WORKFORCE REPRESENTATION SCENARIO SIMULATOR: WORKED DEMO EXAMPLE")
    print("=" * 80)
    print(f"Tenant: Demo University (Tenant ID: {tenant_id})")
    print(f"Dataset ID: {dataset_id}")
    print(f"Demographic Dimension: {result.dimension.upper()}")
    print(f"Focal Group: {result.focal_group}")
    print(f"Reference Group: {result.reference_group}")
    print(f"Simulation Horizon: {result.years} years")
    print(f"Monte Carlo Paths: {result.n_simulations} iterations (Seed: {result.seed})")
    print(f"Disclaimer: \"{result.disclaimer}\"")
    print("-" * 80)

    assump = result.assumptions
    print("MODEL ASSUMPTIONS & ESTIMATED TRANSITION RATES:")
    print(f"  Ordered Job Levels: {' -> '.join(assump.job_levels)}")
    print(f"  Sample Sizes: {assump.sample_sizes}")
    print(f"  Baseline Promotion Rates: Focal={assump.baseline_promotion_rates.get('Female'):.3f}, Ref={assump.baseline_promotion_rates.get('Male'):.3f}")
    print(f"  Policy Scenario Promotion: Focal={assump.scenario_promotion_rates.get('Female'):.3f} (50% gap closed)")
    print(f"  Baseline Attrition Rates: Focal={assump.baseline_attrition_rates.get('Female'):.3f}, Ref={assump.baseline_attrition_rates.get('Male'):.3f}")
    print(f"  Policy Scenario Attrition: Focal={assump.scenario_attrition_rates.get('Female'):.3f} (-2.0 pts shift)")
    print(f"  Hiring Mix: Baseline Focal={assump.baseline_hiring_mix.get('Female'):.3f} -> Scenario Target={assump.scenario_hiring_mix.get('Female'):.3f}")
    print("-" * 80)

    print("YEAR-BY-YEAR REPRESENTATION PROJECTIONS:")
    print(f"{'Year':<6} | {'Baseline Median':<17} | {'Scenario Median':<17} | {'Scenario 80% Band':<22} | {'Focal Headcount':<15} | {'Total Org':<10}")
    print("-" * 95)

    for idx, scen in enumerate(result.scenario):
        base = result.baseline[idx]
        b_str = f"{(base.representation_median * 100):.2f}%" if not base.suppressed else "Suppressed (< 5)"
        s_str = f"{(scen.representation_median * 100):.2f}%" if not scen.suppressed else "Suppressed (< 5)"
        band_str = f"[{(scen.representation_p10 * 100):.2f}%, {(scen.representation_p90 * 100):.2f}%]" if not scen.suppressed else "—"
        focal_cnt = str(scen.focal_headcount_median) if not scen.suppressed else "< 5"
        tot_cnt = str(scen.total_headcount_median)

        yr_label = "Current" if scen.year == 0 else f"Year {scen.year}"
        print(f"{yr_label:<6} | {b_str:<17} | {s_str:<17} | {band_str:<22} | {focal_cnt:<15} | {tot_cnt:<10}")

    print("-" * 80)
    print("JOB LEVEL BREAKDOWN AT YEAR 5:")
    y5_scen = result.scenario[5]
    for lvl in y5_scen.levels:
        if lvl.suppressed:
            print(f"  Level: {lvl.level:<12} | Suppressed (< 5 individuals)")
        else:
            rep_pct = f"{(lvl.representation_median * 100):.2f}%"
            print(f"  Level: {lvl.level:<12} | Focal: {lvl.focal_headcount_median:>3} / Total: {lvl.total_headcount_median:>4} ({rep_pct})")

    print("-" * 80)
    print("PRIVACY & SUPPRESSION INVARIANTS:")
    print("  Suppression Threshold: k < 5")
    print(f"  Small Demographic Groups Excluded (not_modelled): {len(result.not_modelled)}")
    for nm in result.not_modelled:
        print(f"    - Group '{nm.group}': {nm.reason}")

    print("\nSTATEMENT OF LIMITS (What This Simulator Is NOT):")
    print("  1. Not an Econometric Forecast: Does not account for macro shocks or external labor markets.")
    print("  2. Not Individual Predictor: Operates strictly over aggregate cohorts; zero individual outcomes predicted.")
    print("  3. Non-Optimizing: Does not search for optimal policy; purely projects 'what-if' arithmetic under input parameters.")
    print("=" * 80 + "\n")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(run_example())
