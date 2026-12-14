"""
Feature engineering transformers for the platform attrition model.
Computes salary-to-median ratio per job level, tenure buckets, and ensures
protected demographic attributes (gender, ethnicity) are strictly excluded.
"""
from __future__ import annotations

from typing import Dict, List, Optional
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin


DEFAULT_JOB_LEVEL_MEDIANS: Dict[str, float] = {
    "Entry": 65000.0,
    "Associate": 88000.0,
    "Senior": 125000.0,
    "Lead": 160000.0,
    "Director": 210000.0,
    "Executive": 310000.0,
}

NUMERIC_FEATURES = [
    "tenure",
    "salary",
    "salary_vs_job_level_median",
    "time_since_hire",
    "promoted_flag",
]

NUMERIC_FEATURES_ATTRITION = [
    "tenure",
    "salary",
    "salary_vs_job_level_median",
    "time_since_hire",
    "promoted_flag",
]

NUMERIC_FEATURES_PROMOTION = [
    "tenure",
    "salary",
    "salary_vs_job_level_median",
    "time_since_hire",
]

CATEGORICAL_FEATURES = [
    "department",
    "job_level",
    "tenure_bucket",
]


def get_tenure_bucket(tenure_years: float) -> str:
    """Discretizes continuous tenure into HR-interpretable cohorts."""
    if tenure_years < 1.0:
        return "< 1 yr"
    elif tenure_years < 3.0:
        return "1-3 yrs"
    elif tenure_years < 5.0:
        return "3-5 yrs"
    elif tenure_years < 8.0:
        return "5-8 yrs"
    else:
        return "8+ yrs"


class PlatformFeatureEngineer(BaseEstimator, TransformerMixin):
    """
    Feature engineering step that calculates:
    1. salary_vs_job_level_median: Ratio of employee base salary to job-level median.
    2. tenure_bucket: Discrete cohort bucket.
    3. time_since_hire: Float tenure in years.
    
    Guarantees:
    - Never uses or retains protected demographic columns.
    - Fits job-level medians on training fold to prevent data leakage.
    - If is_promotion_model=True, strictly excludes promoted_flag to prevent target leakage.
    """

    def __init__(self, is_promotion_model: bool = False):
        self.is_promotion_model = is_promotion_model
        self.job_level_medians_: Dict[str, float] = {}

    def fit(self, X: pd.DataFrame, y=None):
        df = X.copy()
        # Strictly verify no protected attributes
        for col in ["gender", "ethnicity"]:
            if col in df.columns:
                df = df.drop(columns=[col])

        # Compute median salary per job_level on training data
        if "salary" in df.columns and "job_level" in df.columns:
            medians = df.groupby("job_level")["salary"].median().to_dict()
            # Fallback to default benchmark medians if any missing
            for lvl, default_val in DEFAULT_JOB_LEVEL_MEDIANS.items():
                if lvl not in medians or pd.isna(medians[lvl]):
                    medians[lvl] = default_val
            self.job_level_medians_ = medians
        else:
            self.job_level_medians_ = DEFAULT_JOB_LEVEL_MEDIANS.copy()

        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        df = X.copy()
        # Drop identifier and protected attributes if present
        cols_to_drop = [c for c in ["employee_id", "employee_ref", "gender", "ethnicity", "attrited_flag"] if c in df.columns]
        is_promo = getattr(self, "is_promotion_model", False)
        if is_promo and "promoted_flag" in df.columns:
            cols_to_drop.append("promoted_flag")
        if cols_to_drop:
            df = df.drop(columns=cols_to_drop)

        # 1. Salary vs Job-Level Median
        medians = self.job_level_medians_ or DEFAULT_JOB_LEVEL_MEDIANS
        if "salary" in df.columns and "job_level" in df.columns:
            level_median = df["job_level"].map(medians).fillna(88000.0)
            df["salary_vs_job_level_median"] = (df["salary"] / level_median).round(3)
        else:
            df["salary_vs_job_level_median"] = 1.0

        # 2. Tenure cohorts
        if "tenure" in df.columns:
            df["tenure_bucket"] = df["tenure"].apply(get_tenure_bucket)
            df["time_since_hire"] = df["tenure"].astype(float)
        else:
            df["tenure_bucket"] = "1-3 yrs"
            df["time_since_hire"] = 2.0

        # 3. Promoted flag (included only for attrition model, never for promotion model)
        if not getattr(self, "is_promotion_model", False):
            if "promoted_flag" in df.columns:
                df["promoted_flag"] = df["promoted_flag"].astype(int)
            else:
                df["promoted_flag"] = 0

        # Drop raw hire_date string if present as time_since_hire captures it
        if "hire_date" in df.columns:
            df = df.drop(columns=["hire_date"])

        return df
