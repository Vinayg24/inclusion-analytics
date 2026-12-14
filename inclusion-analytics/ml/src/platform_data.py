"""
Platform HR Dataset generator and ingestion module.
Defines the official tenant upload schema and generates synthetic platform data
aligned with the institutional seed distributions while ensuring protected attributes
(gender, ethnicity) are strictly separated into an audit-only dataframe.
"""
from __future__ import annotations

import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd


PLATFORM_FEATURE_COLUMNS = [
    "department",
    "job_level",
    "tenure",
    "salary",
    "promoted_flag",
    "hire_date",
]

PROTECTED_ATTRIBUTE_COLUMNS = [
    "gender",
    "ethnicity",
]

TARGET_COLUMN = "attrited_flag"
ID_COLUMN = "employee_id"


def generate_synthetic_platform_data(
    n_samples: int = 2000,
    random_state: int = 42,
) -> pd.DataFrame:
    """
    Generates synthetic employee records adhering strictly to the tenant upload schema.
    Distributions match realistic enterprise HR benchmarks:
      - 6 departments: Engineering, Sales, Marketing, Human Resources, Finance, Legal & Compliance
      - 6 job levels: Entry, Associate, Senior, Lead, Director, Executive
      - Base salaries and tenure correlated with job level
      - Attrition target derived from salary ratio, tenure, department, and promotion status
      - Protected attributes (gender, ethnicity) carry ZERO direct weight in attrition generation
    """
    rng = np.random.RandomState(random_state)

    departments = [
        "Engineering",
        "Sales",
        "Marketing",
        "Human Resources",
        "Finance",
        "Legal & Compliance",
    ]
    dept_weights = [0.30, 0.20, 0.17, 0.13, 0.13, 0.07]

    job_levels = ["Entry", "Associate", "Senior", "Lead", "Director", "Executive"]
    level_weights = [0.30, 0.30, 0.22, 0.10, 0.06, 0.02]

    base_salaries = {
        "Entry": 65000.0,
        "Associate": 88000.0,
        "Senior": 125000.0,
        "Lead": 160000.0,
        "Director": 210000.0,
        "Executive": 310000.0,
    }

    genders = ["Female", "Male", "Non-Binary"]
    gender_weights = [0.46, 0.50, 0.04]

    ethnicities = [
        "White",
        "Asian",
        "Black or African American",
        "Hispanic or Latino",
        "Two or More Races",
    ]
    ethnicity_weights = [0.55, 0.20, 0.12, 0.10, 0.03]

    dept_choices = rng.choice(departments, size=n_samples, p=dept_weights)
    level_choices = rng.choice(job_levels, size=n_samples, p=level_weights)
    gender_choices = rng.choice(genders, size=n_samples, p=gender_weights)
    ethnicity_choices = rng.choice(ethnicities, size=n_samples, p=ethnicity_weights)

    salaries = []
    tenures = []
    hire_dates = []
    promoted_flags = []
    attrited_flags = []
    employee_ids = []

    ref_date = datetime.date(2024, 6, 1)

    for i in range(n_samples):
        emp_id = f"EMP{i+1:05d}"
        lvl = level_choices[i]
        dept = dept_choices[i]
        lvl_idx = job_levels.index(lvl)

        # Tenure: higher job levels require higher baseline tenure
        t = round(float(np.clip(rng.normal(loc=lvl_idx * 1.8 + 1.2, scale=1.4), 0.3, 25.0)), 1)
        tenures.append(t)

        # Hire date from tenure
        days_ago = int(t * 365.25) + int(rng.randint(0, 30))
        h_date = ref_date - datetime.timedelta(days=days_ago)
        hire_dates.append(h_date.isoformat())

        # Salary with variance
        base = base_salaries[lvl]
        noise = rng.normal(0, base * 0.08)
        tenure_bonus = t * 1800.0
        sal = round(float(max(42000.0, base + noise + tenure_bonus)), 2)
        salaries.append(sal)

        # Promoted flag: higher for tenure > 2 years
        p_prob = 0.08 if t < 1.5 else 0.22 if t < 5.0 else 0.15
        is_promoted = int(rng.rand() < p_prob)
        promoted_flags.append(is_promoted)

        # Attrition probability (logistic formulation)
        # Factors:
        # - Salary below level base increases attrition
        sal_ratio = sal / base
        # - Short tenure (< 1.5 yr) or long tenure without promotion increases attrition
        early_risk = 0.5 if t < 1.2 else 0.0
        stagnation_risk = 0.4 if (t > 5.0 and not is_promoted) else 0.0
        promo_protection = -0.6 if is_promoted else 0.0
        dept_risk = 0.3 if dept in ("Sales", "Marketing") else -0.2 if dept in ("Finance", "Legal & Compliance") else 0.0
        level_protection = -0.15 * lvl_idx

        # Log-odds of attrition
        log_odds = (
            -2.1
            - 1.8 * (sal_ratio - 1.0)
            + early_risk
            + stagnation_risk
            + promo_protection
            + dept_risk
            + level_protection
        )
        prob = 1.0 / (1.0 + np.exp(-log_odds))
        is_attrited = int(rng.rand() < prob)
        attrited_flags.append(is_attrited)
        employee_ids.append(emp_id)

    df = pd.DataFrame({
        "employee_id": employee_ids,
        "department": dept_choices,
        "job_level": level_choices,
        "tenure": tenures,
        "salary": salaries,
        "promoted_flag": promoted_flags,
        "hire_date": hire_dates,
        "gender": gender_choices,
        "ethnicity": ethnicity_choices,
        "attrited_flag": attrited_flags,
    })

    return df


def load_platform_dataset(
    csv_path: Optional[str] = None,
    target_col: str = TARGET_COLUMN,
    save_if_missing: bool = True,
) -> Tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    """
    Loads or generates the platform HR dataset for attrition or promotion prediction.
    Returns:
      (X, y, protected_df)
      where:
        - X: Features strictly accessible to the platform model (no protected attributes)
        - y: Target series (attrited_flag or promoted_flag)
        - protected_df: Protected attributes (gender, ethnicity) strictly for fairness auditing
    """
    if csv_path is None:
        csv_path = str(Path(__file__).resolve().parent.parent / "data" / "platform_attrition_dataset.csv")

    path = Path(csv_path)
    if path.exists():
        df = pd.read_csv(path)
    else:
        df = generate_synthetic_platform_data(n_samples=2000, random_state=42)
        if save_if_missing:
            path.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(path, index=False)

    # Separate components
    y = df[target_col].astype(int)
    protected_df = df[PROTECTED_ATTRIBUTE_COLUMNS].copy()

    if target_col == "promoted_flag":
        feature_cols = [c for c in PLATFORM_FEATURE_COLUMNS if c != "promoted_flag"] + [ID_COLUMN]
    else:
        feature_cols = PLATFORM_FEATURE_COLUMNS + [ID_COLUMN]

    X = df[feature_cols].copy()

    return X, y, protected_df

