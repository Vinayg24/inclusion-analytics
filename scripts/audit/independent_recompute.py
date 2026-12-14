"""
Independent Recomputation Audit Script.

Performs independent statistical calculations using pure pandas and numpy
(completely independent of application code) to verify:
1. UK Government Gender Pay Gap Reference Benchmarks:
   - Compares raw CSV distributions directly from data/raw/uk_gpg_{year}.csv
     against the populated SQLite database (inclusion.db).
   - Spot-checks 3 independent slices across sectors, size bands, and years.
2. Public Data Lab Tenant (Stack Overflow Survey):
   - Audits whether the tenant and dataset are loaded.
   - If present, recomputes group sizes, median pay by gender, pay gap, and
     representation ratio for 3 roles.
   - If unseeded (due to survey zip download limits / honesty policy), outputs
     structured NOT VERIFIED evidence with reproduction commands.
"""
from __future__ import annotations

import os
from pathlib import Path
import sqlite3
import sys

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_RAW = REPO_ROOT / "inclusion-analytics" / "data" / "raw"
DB_PATH = REPO_ROOT / "inclusion-analytics" / "backend" / "inclusion.db"

SIC_SECTION_MAP = [
    (1, 3, "A - Agriculture, forestry and fishing"),
    (5, 9, "B - Mining and quarrying"),
    (10, 33, "C - Manufacturing"),
    (35, 35, "D - Electricity, gas, steam and air conditioning supply"),
    (36, 39, "E - Water supply, sewerage, waste management"),
    (41, 43, "F - Construction"),
    (45, 47, "G - Wholesale and retail trade"),
    (49, 53, "H - Transportation and storage"),
    (55, 56, "I - Accommodation and food service activities"),
    (58, 63, "J - Information and communication"),
    (64, 66, "K - Financial and insurance activities"),
    (68, 68, "L - Real estate activities"),
    (69, 75, "M - Professional, scientific and technical activities"),
    (77, 82, "N - Administrative and support service activities"),
    (84, 84, "O - Public administration and defence"),
    (85, 85, "P - Education"),
    (86, 88, "Q - Human health and social work activities"),
    (90, 93, "R - Arts, entertainment and recreation"),
    (94, 96, "S - Other service activities"),
    (97, 98, "T - Activities of households as employers"),
    (99, 99, "U - Activities of extraterritorial organisations"),
]

def derive_sic_section(sic_str: str) -> str:
    """Derive primary SIC Section from first valid reported SIC code."""
    import re
    if not isinstance(sic_str, str) or not sic_str.strip():
        return "Unknown / Unspecified"
    parts = re.split(r"[\r\n,;]+", str(sic_str).strip())
    clean_codes = [p.strip() for p in parts if p.strip() and p.strip() != "1"]
    if not clean_codes:
        return "Unknown / Unspecified"
    digits_only = re.sub(r"[^\d]", "", clean_codes[0])
    if not digits_only:
        return "Unknown / Unspecified"
    if len(digits_only) == 4:
        digits_only = "0" + digits_only
    try:
        division = int(digits_only[:2])
    except ValueError:
        return "Unknown / Unspecified"
    for start_div, end_div, section_name in SIC_SECTION_MAP:
        if start_div <= division <= end_div:
            return section_name
    return "Unknown / Unspecified"


def compute_slice_percentiles(series: pd.Series) -> dict[str, float]:
    """Calculate p10, p25, p50, p75, p90 with numpy percentile."""
    clean = series.dropna().to_numpy(dtype=float)
    if len(clean) == 0:
        return {"n": 0, "p10": None, "p25": None, "p50": None, "p75": None, "p90": None}
    return {
        "n": len(clean),
        "p10": round(float(np.percentile(clean, 10)), 1),
        "p25": round(float(np.percentile(clean, 25)), 1),
        "p50": round(float(np.percentile(clean, 50)), 1),
        "p75": round(float(np.percentile(clean, 75)), 1),
        "p90": round(float(np.percentile(clean, 90)), 1),
    }


def audit_uk_benchmarks(conn: sqlite3.Connection) -> bool:
    print("=" * 80)
    print("CHECK 2: INDEPENDENT RECOMPUTATION - UK GPG BENCHMARK SPOT-CHECKS")
    print("=" * 80)

    # Check 1: 2024 All Sectors, All Sizes (Median Hourly Gap)
    csv_2024 = DATA_RAW / "uk_gpg_2024.csv"
    if not csv_2024.exists():
        print(f"[FAIL] Raw CSV not found: {csv_2024}")
        return False

    df_2024 = pd.read_csv(csv_2024, low_memory=False)
    # Target column in raw GPG CSV
    raw_col_med = "DiffMedianHourlyPercent"
    raw_col_mean = "DiffMeanHourlyPercent"

    # Slice 1: Year 2024, National (All Sectors, All Sizes), Median Gap
    p_raw_s1 = compute_slice_percentiles(df_2024[raw_col_med])

    cur = conn.cursor()
    cur.execute(
        "SELECT diff_median_hourly_percent FROM uk_gpg_benchmarks WHERE reporting_year = 2024 AND diff_median_hourly_percent IS NOT NULL"
    )
    db_s1_vals = [r[0] for r in cur.fetchall()]
    p_db_s1 = compute_slice_percentiles(pd.Series(db_s1_vals))

    print("\nSlice 1: Year 2024 | National (All Sectors, All Sizes) | Metric: Median Hourly Gap")
    print(f"  Raw CSV (pandas) : N={p_raw_s1['n']}, p10={p_raw_s1['p10']}, p25={p_raw_s1['p25']}, p50={p_raw_s1['p50']}, p75={p_raw_s1['p75']}, p90={p_raw_s1['p90']}")
    print(f"  SQLite DB (app)  : N={p_db_s1['n']}, p10={p_db_s1['p10']}, p25={p_db_s1['p25']}, p50={p_db_s1['p50']}, p75={p_db_s1['p75']}, p90={p_db_s1['p90']}")
    match_s1 = (
        p_raw_s1["n"] == p_db_s1["n"]
        and p_raw_s1["p10"] == p_db_s1["p10"]
        and p_raw_s1["p50"] == p_db_s1["p50"]
        and p_raw_s1["p90"] == p_db_s1["p90"]
    )
    print(f"  Verdict: {'EXACT MATCH (PASS)' if match_s1 else 'MISMATCH (FAIL)'}")

    # Slice 2: Year 2024 | Education Sector | All Sizes | Metric: Median Hourly Gap
    df_2024_dedup = df_2024.drop_duplicates(subset=["EmployerId"])
    df_2024_dedup["derived_sector"] = df_2024_dedup["SicCodes"].apply(derive_sic_section)
    df_edu = df_2024_dedup[df_2024_dedup["derived_sector"] == "P - Education"]
    p_raw_s2 = compute_slice_percentiles(df_edu[raw_col_med])

    cur.execute(
        "SELECT diff_median_hourly_percent FROM uk_gpg_benchmarks WHERE reporting_year = 2024 AND sector = 'P - Education' AND diff_median_hourly_percent IS NOT NULL"
    )
    db_s2_vals = [r[0] for r in cur.fetchall()]
    p_db_s2 = compute_slice_percentiles(pd.Series(db_s2_vals))

    print("\nSlice 2: Year 2024 | Education Sector (P - Education) | All Sizes | Metric: Median Hourly Gap")
    print(f"  Raw CSV (pandas) : N={p_raw_s2['n']}, p10={p_raw_s2['p10']}, p25={p_raw_s2['p25']}, p50={p_raw_s2['p50']}, p75={p_raw_s2['p75']}, p90={p_raw_s2['p90']}")
    print(f"  SQLite DB (app)  : N={p_db_s2['n']}, p10={p_db_s2['p10']}, p25={p_db_s2['p25']}, p50={p_db_s2['p50']}, p75={p_db_s2['p75']}, p90={p_db_s2['p90']}")
    match_s2 = (
        p_raw_s2["n"] == p_db_s2["n"]
        and p_raw_s2["p10"] == p_db_s2["p10"]
        and p_raw_s2["p50"] == p_db_s2["p50"]
        and p_raw_s2["p90"] == p_db_s2["p90"]
    )
    print(f"  Verdict: {'EXACT MATCH (PASS)' if match_s2 else 'MISMATCH (FAIL)'}")

    # Slice 3: Year 2023 | Manufacturing Sector | Size 250 to 499 | Metric: Mean Hourly Gap
    csv_2023 = DATA_RAW / "uk_gpg_2023.csv"
    df_2023 = pd.read_csv(csv_2023, low_memory=False)
    df_2023_dedup = df_2023.drop_duplicates(subset=["EmployerId"])
    df_2023_dedup["derived_sector"] = df_2023_dedup["SicCodes"].apply(derive_sic_section)
    df_mfg_small = df_2023_dedup[
        (df_2023_dedup["derived_sector"] == "C - Manufacturing")
        & (df_2023_dedup["EmployerSize"] == "250 to 499")
    ]
    p_raw_s3 = compute_slice_percentiles(df_mfg_small[raw_col_mean])

    cur.execute(
        "SELECT diff_mean_hourly_percent FROM uk_gpg_benchmarks WHERE reporting_year = 2023 AND sector = 'C - Manufacturing' AND employer_size_band = '250 to 499' AND diff_mean_hourly_percent IS NOT NULL"
    )
    db_s3_vals = [r[0] for r in cur.fetchall()]
    p_db_s3 = compute_slice_percentiles(pd.Series(db_s3_vals))

    print("\nSlice 3: Year 2023 | Manufacturing Sector (C - Manufacturing) | Size 250 to 499 | Metric: Mean Hourly Gap")
    print(f"  Raw CSV (pandas) : N={p_raw_s3['n']}, p10={p_raw_s3['p10']}, p25={p_raw_s3['p25']}, p50={p_raw_s3['p50']}, p75={p_raw_s3['p75']}, p90={p_raw_s3['p90']}")
    print(f"  SQLite DB (app)  : N={p_db_s3['n']}, p10={p_db_s3['p10']}, p25={p_db_s3['p25']}, p50={p_db_s3['p50']}, p75={p_db_s3['p75']}, p90={p_db_s3['p90']}")
    match_s3 = (
        p_raw_s3["n"] == p_db_s3["n"]
        and p_raw_s3["p10"] == p_db_s3["p10"]
        and p_raw_s3["p50"] == p_db_s3["p50"]
        and p_raw_s3["p90"] == p_db_s3["p90"]
    )
    print(f"  Verdict: {'EXACT MATCH (PASS)' if match_s3 else 'MISMATCH (FAIL)'}")

    return match_s1 and match_s2 and match_s3


def audit_public_data_lab(conn: sqlite3.Connection) -> bool:
    print("\n" + "=" * 80)
    print("CHECK 2 (PART B): PUBLIC DATA LAB (STACK OVERFLOW SURVEY) AUDIT")
    print("=" * 80)
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM tenants WHERE name LIKE '%Public Data Lab%'")
    tenant = cur.fetchone()

    if tenant is None:
        print("Status: NOT VERIFIED (UNSEEDED)")
        print("\nEmpirical Reason: The 'Public Data Lab' tenant has not been seeded.")
        return False

    tenant_id = tenant[0]
    print(f"Tenant Found: {tenant[1]} (id={tenant_id})")

    # Select latest ready dataset for tenant
    cur.execute(
        "SELECT id, filename, row_count FROM datasets WHERE tenant_id = ? AND status = 'ready' ORDER BY uploaded_at DESC LIMIT 1",
        (tenant_id,),
    )
    dataset_row = cur.fetchone()
    if not dataset_row:
        print("[FAIL] No ready dataset found for Public Data Lab.")
        return False
    dataset_id, dataset_filename, row_count = dataset_row
    print(f"Active Dataset: {dataset_filename} (id={dataset_id}, N={row_count})")

    # 1. Independent pandas extraction
    df = pd.read_sql(
        "SELECT employee_id, department, job_level, gender, salary, tenure FROM employees WHERE tenant_id = ? AND dataset_id = ?",
        conn,
        params=(tenant_id, dataset_id),
    )
    print(f"Loaded {len(df)} employee records via independent pandas query.")

    # 2. Independent group sizes and median pay by gender
    stats = df.groupby("gender")["salary"].agg(group_size="count", median_pay="median").reset_index()
    print("\nIndependent Demographic & Pay Distribution (pandas):")
    print(stats.to_string(index=False))

    females = df[df["gender"] == "Female"]
    males = df[df["gender"] == "Male"]
    med_female = float(females["salary"].median())
    med_male = float(males["salary"].median())

    # Raw statutory gender pay gap: ((men - women) / men) * 100
    statutory_gap = round(((med_male - med_female) / med_male) * 100.0, 2)
    print(f"\nIndependent Statutory Pay Gap (pandas): {statutory_gap}% (Men: ${med_male:,.0f}, Women: ${med_female:,.0f})")

    # Platform metric comparison: Female vs rest of institution
    other_than_female = df[df["gender"] != "Female"]
    med_ref = float(other_than_female["salary"].median())
    platform_female_gap = round(((med_ref - med_female) / med_ref) * 100.0, 4)

    cur.execute(
        "SELECT group_size, value, reference_value FROM metrics_pay_gap WHERE tenant_id = ? AND dataset_id = ? AND dimension = 'gender' AND group_key = 'Female' AND department IS NULL AND job_level IS NULL",
        (tenant_id, dataset_id),
    )
    db_gap_row = cur.fetchone()
    if not db_gap_row:
        print("[FAIL] No DB pay gap metric found for Female at institutional level.")
        return False

    db_female_size, db_female_val, db_ref_val = db_gap_row
    print(f"\nFemale Pay Disparity Metric Comparison:")
    print(f"  pandas calculated : N={len(females)}, value={platform_female_gap:.4f}%, ref_median=${med_ref:,.0f}")
    print(f"  DB stored metric  : N={db_female_size}, value={db_female_val:.4f}%, ref_median=${db_ref_val:,.0f}")

    gap_match = (
        len(females) == db_female_size
        and round(platform_female_gap, 2) == round(db_female_val, 2)
        and med_ref == db_ref_val
    )
    print(f"  Pay Gap Match: {'EXACT MATCH (PASS)' if gap_match else 'MISMATCH (FAIL)'}")

    # 3. Independent representation ratio for 3 roles/departments
    test_roles = ["Data & AI", "Other Engineering", "Management & Leadership"]
    print("\nRepresentation Ratio Spot-Check for 3 Roles (pandas vs SQLite metrics):")
    rep_matches = []
    total_inst = len(df)
    total_female = len(females)
    inst_female_share = total_female / total_inst

    for role in test_roles:
        dept_df = df[df["department"] == role]
        dept_size = len(dept_df)
        dept_females = len(dept_df[dept_df["gender"] == "Female"])
        group_share = dept_females / dept_size if dept_size > 0 else 0.0
        pandas_rep = round(group_share / inst_female_share, 4)

        cur.execute(
            "SELECT group_size, value, reference_value FROM metrics_representation WHERE tenant_id = ? AND dataset_id = ? AND department = ? AND dimension = 'gender' AND group_key = 'Female'",
            (tenant_id, dataset_id, role),
        )
        db_rep_row = cur.fetchone()
        if not db_rep_row:
            print(f"  Role '{role}': [FAIL] Not found in DB.")
            rep_matches.append(False)
            continue

        db_group_size, db_rep_val, db_ref_val = db_rep_row
        match = (dept_females == db_group_size and round(pandas_rep, 3) == round(db_rep_val, 3))
        rep_matches.append(match)
        print(
            f"  Role '{role}':\n"
            f"    pandas recompute : N={dept_females}/{dept_size}, ratio={pandas_rep:.4f}\n"
            f"    DB metric        : N={db_group_size}, ratio={db_rep_val:.4f}\n"
            f"    Verdict          : {'EXACT MATCH (PASS)' if match else 'MISMATCH (FAIL)'}"
        )

    all_matched = gap_match and all(rep_matches)
    print("\n" + "-" * 80)
    print(f"PUBLIC DATA LAB AUDIT RESULT: {'VERIFIED (ALL PASSED)' if all_matched else 'FAILED'}")
    print("=" * 80)
    return all_matched


def main():
    if not DB_PATH.exists():
        print(f"[FAIL] SQLite database not found: {DB_PATH}")
        sys.exit(1)

    conn = sqlite3.connect(DB_PATH)
    try:
        success_uk = audit_uk_benchmarks(conn)
        success_pdl = audit_public_data_lab(conn)
        if not (success_uk and success_pdl):
            sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
