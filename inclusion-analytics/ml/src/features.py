"""
Feature engineering module for the Inclusion Analytics ML package.
Implements scikit-learn BaseEstimator / TransformerMixin to guarantee
ZERO data leakage (e.g. median references computed only during fit() on train data).
"""
from __future__ import annotations

from typing import Dict, Any, Optional, List
import pandas as pd
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin


class FeatureEngineer(BaseEstimator, TransformerMixin):
    """
    Custom scikit-learn transformer for domain-specific HR feature engineering.
    
    Engineers:
      - tenure_bucket: Discrete seniority category ('0-2 yrs', '3-5 yrs', '6-10 yrs', '11+ yrs')
      - promotion_stagnation_ratio: YearsSinceLastPromotion / (YearsAtCompany + 1)
      - income_vs_job_level_median: MonthlyIncome / Median(MonthlyIncome | JobLevel in training set)
      - overtime_flag: 1 if OverTime == 'Yes', 0 otherwise
      - role_stability_ratio: YearsInCurrentRole / (YearsAtCompany + 1)
      - manager_stability_ratio: YearsWithCurrManager / (YearsAtCompany + 1)
      - composite_satisfaction: Sum of four 1-4 satisfaction scores
    """

    def __init__(self, fallback_median_income: float = 6500.0):
        self.fallback_median_income = fallback_median_income
        self.job_level_medians_: Dict[int, float] = {}
        self.global_median_income_: float = fallback_median_income

    def fit(self, X: pd.DataFrame, y: Optional[pd.Series] = None) -> "FeatureEngineer":
        """
        Compute job-level median incomes strictly on the training fold to avoid data leakage.
        """
        if not isinstance(X, pd.DataFrame):
            X = pd.DataFrame(X)

        if "MonthlyIncome" in X.columns and "JobLevel" in X.columns:
            grouped = X.groupby("JobLevel")["MonthlyIncome"].median()
            self.job_level_medians_ = grouped.to_dict()
            self.global_median_income_ = float(X["MonthlyIncome"].median())
        else:
            self.job_level_medians_ = {}
            self.global_median_income_ = self.fallback_median_income

        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        """
        Transform raw feature columns into engineered feature representations.
        """
        if not isinstance(X, pd.DataFrame):
            X = pd.DataFrame(X)

        X_out = X.copy()

        # 1. Overtime binary indicator
        if "OverTime" in X_out.columns:
            X_out["OverTimeFlag"] = (X_out["OverTime"].astype(str).str.strip().str.lower() == "yes").astype(int)

        # 2. Tenure Buckets
        if "YearsAtCompany" in X_out.columns:
            years = X_out["YearsAtCompany"]
            buckets = pd.cut(
                years,
                bins=[-np.inf, 2, 5, 10, np.inf],
                labels=["0-2_yrs", "3-5_yrs", "6-10_yrs", "11+_yrs"]
            ).astype(str)
            X_out["TenureBucket"] = buckets

        # 3. Promotion Stagnation Ratio (YearsSinceLastPromotion / (YearsAtCompany + 1))
        if "YearsSinceLastPromotion" in X_out.columns and "YearsAtCompany" in X_out.columns:
            denom = X_out["YearsAtCompany"].clip(lower=0) + 1.0
            X_out["PromotionStagnationRatio"] = (X_out["YearsSinceLastPromotion"] / denom).clip(0.0, 1.0)

        # 4. Income vs Job-Level Median (Strictly using training fold medians)
        if "MonthlyIncome" in X_out.columns and "JobLevel" in X_out.columns:
            medians = X_out["JobLevel"].map(self.job_level_medians_).fillna(self.global_median_income_)
            medians = medians.replace(0, self.global_median_income_)
            X_out["IncomeVsJobLevelMedian"] = (X_out["MonthlyIncome"] / medians).clip(0.1, 5.0)

        # 5. Role and Manager Stability Ratios
        if "YearsInCurrentRole" in X_out.columns and "YearsAtCompany" in X_out.columns:
            denom = X_out["YearsAtCompany"].clip(lower=0) + 1.0
            X_out["RoleStabilityRatio"] = (X_out["YearsInCurrentRole"] / denom).clip(0.0, 1.0)

        if "YearsWithCurrManager" in X_out.columns and "YearsAtCompany" in X_out.columns:
            denom = X_out["YearsAtCompany"].clip(lower=0) + 1.0
            X_out["ManagerStabilityRatio"] = (X_out["YearsWithCurrManager"] / denom).clip(0.0, 1.0)

        # 6. Composite Satisfaction Score
        sat_cols = [
            "EnvironmentSatisfaction",
            "JobSatisfaction",
            "RelationshipSatisfaction",
            "WorkLifeBalance",
        ]
        available_sat = [c for c in sat_cols if c in X_out.columns]
        if len(available_sat) == 4:
            X_out["CompositeSatisfaction"] = X_out[available_sat].sum(axis=1)

        return X_out

