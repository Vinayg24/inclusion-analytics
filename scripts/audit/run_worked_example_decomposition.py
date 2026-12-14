"""
Worked Example: Oaxaca-Blinder Pay-Gap Decomposition on Public Data Lab (Stack Overflow) Survey Data.

Executes real econometric decomposition on the actual survey results, prints real numerical findings,
and enforces all statistical, privacy, and methodological boundary declarations.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
import pandas as pd

# Paths
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = REPO_ROOT / "inclusion-analytics" / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.adapters.stackoverflow import StackOverflowAdapter
from app.services.decomposition_service import compute_decomposition

def main():
    csv_candidates = [
        REPO_ROOT / "inclusion-analytics" / "data" / "raw" / "survey_results_public.csv",
        REPO_ROOT / "data" / "raw" / "survey_results_public.csv",
    ]
    raw_csv = None
    for p in csv_candidates:
        if p.exists():
            raw_csv = p
            break

    if not raw_csv:
        print("ERROR: Raw survey CSV not found in data/raw/")
        sys.exit(1)

    print(f"Loading and transforming real Stack Overflow dataset from: {raw_csv}")
    adapter = StackOverflowAdapter()
    employees, counts = adapter.to_platform_schema(
        raw_csv,
        salt="survey_salt_12345678",
        country_filter="United States of America",
    )
    print(f"Transformed records: {len(employees)} employees (country_matched={counts.get('country_matched')})")

    df = pd.DataFrame(employees)
    print(f"Demographics available:\n{df['gender'].value_counts()}")

    # Perform decomposition: Female vs Male
    focal_filter = df["gender"] == "Female"
    ref_filter = df["gender"] == "Male"

    result = compute_decomposition(
        employees_df=df,
        focal_filter=focal_filter,
        ref_filter=ref_filter,
        covariates=["department", "job_level", "tenure"],
        n_boot=1000,
        seed=42,
    )

    print("\n" + "=" * 70)
    print("OAXACA-BLINDER PAY-GAP DECOMPOSITION WORKED EXAMPLE")
    print("=" * 70)
    print(f"Dataset: Stack Overflow Annual Developer Survey (Public Data Lab)")
    print(f"Status: {result.get('status')}")
    print(f"Focal Cohort (Female): n={result.get('sample_sizes', {}).get('focal_count')}")
    print(f"Reference Cohort (Male): n={result.get('sample_sizes', {}).get('reference_count')}")
    print(f"Total Observed Gap: {result.get('total_gap_percent')}% (log diff = {result.get('total_gap_log')})")
    print(f"95% Bootstrap CI for Total Gap: [{result.get('ci_low')}%, {result.get('ci_high')}%]")
    print("-" * 70)

    explained = result.get("explained", {})
    unexplained = result.get("unexplained", {})

    print(f"EXPLAINED COMPONENT (Endowments):")
    print(f"  Share of Gap: {explained.get('percent_of_gap')}% (log diff = {explained.get('log_diff')})")
    print(f"  95% Bootstrap CI: [{explained.get('ci_low')}%, {explained.get('ci_high')}%]")
    print(f"  Factor Breakdown:")
    for f in explained.get("factors", []):
        print(f"    - {f.get('factor_group')}: {f.get('percent_of_gap')}% (log diff = {f.get('log_diff')}, 95% CI: [{f.get('ci_low')}%, {f.get('ci_high')} %])")

    print("-" * 70)
    print(f"UNEXPLAINED COMPONENT (Residuals & Wage Structure):")
    print(f"  Share of Gap: {unexplained.get('percent_of_gap')}% (log diff = {unexplained.get('log_diff')})")
    print(f"  95% Bootstrap CI: [{unexplained.get('ci_low')}%, {unexplained.get('ci_high')}%]")

    print("-" * 70)
    print(f"SUMMARY TAKEAWAY:")
    print(f"  {result.get('summary_sentence')}")
    print(f"\nMANDATORY HONESTY DISCLAIMER:")
    print(f"  {result.get('limitation_disclaimer')}")
    print("=" * 70)

if __name__ == "__main__":
    main()
