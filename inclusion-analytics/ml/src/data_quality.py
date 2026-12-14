"""
Data quality and schema validation module for Inclusion Analytics ML pipeline.
Enforces strict schema constraints, missing value thresholds, range checks,
and logical consistency validation to reject corrupted or invalid datasets before training.
"""
from __future__ import annotations

from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np


class DataQualityError(ValueError):
    """Raised when incoming dataset violates data quality or schema constraints."""
    pass


# Expected canonical schema definitions
EXPECTED_COLUMNS = [
    "Age", "Attrition", "BusinessTravel", "DailyRate", "Department",
    "DistanceFromHome", "Education", "EducationField", "EnvironmentSatisfaction",
    "Gender", "HourlyRate", "JobInvolvement", "JobLevel", "JobRole",
    "JobSatisfaction", "MaritalStatus", "MonthlyIncome", "MonthlyRate",
    "NumCompaniesWorked", "OverTime", "PercentSalaryHike", "PerformanceRating",
    "RelationshipSatisfaction", "StockOptionLevel", "TotalWorkingYears",
    "TrainingTimesLastYear", "WorkLifeBalance", "YearsAtCompany",
    "YearsInCurrentRole", "YearsSinceLastPromotion", "YearsWithCurrManager"
]

NUMERIC_RANGES = {
    "Age": (18, 100),
    "DailyRate": (100, 2000),
    "DistanceFromHome": (1, 60),
    "Education": (1, 5),
    "EnvironmentSatisfaction": (1, 4),
    "HourlyRate": (10, 150),
    "JobInvolvement": (1, 4),
    "JobLevel": (1, 5),
    "JobSatisfaction": (1, 4),
    "MonthlyIncome": (500, 50000),
    "MonthlyRate": (1000, 40000),
    "NumCompaniesWorked": (0, 20),
    "PercentSalaryHike": (0, 50),
    "PerformanceRating": (1, 4),
    "RelationshipSatisfaction": (1, 4),
    "StockOptionLevel": (0, 3),
    "TotalWorkingYears": (0, 60),
    "TrainingTimesLastYear": (0, 10),
    "WorkLifeBalance": (1, 4),
    "YearsAtCompany": (0, 50),
    "YearsInCurrentRole": (0, 30),
    "YearsSinceLastPromotion": (0, 30),
    "YearsWithCurrManager": (0, 30),
}


def validate_schema(
    df: pd.DataFrame,
    required_columns: Optional[List[str]] = None,
    allow_missing_cols: bool = False,
    max_null_pct: float = 0.05,
) -> Dict[str, Any]:
    """
    Validates that a DataFrame conforms to the expected schema and business invariants.
    
    Args:
        df: Input DataFrame to check.
        required_columns: Optional explicit list of required columns.
        allow_missing_cols: If True, only checks columns present.
        max_null_pct: Maximum allowed percentage of missing values per column.
        
    Returns:
        Dict summarizing validation results.
        
    Raises:
        DataQualityError: If schema, nulls, or logical invariants fail.
    """
    if df is None or df.empty:
        raise DataQualityError("Dataset is empty or None.")

    errors: List[str] = []
    cols_to_check = required_columns or EXPECTED_COLUMNS

    # 1. Missing columns check
    if not allow_missing_cols:
        missing_cols = [c for c in cols_to_check if c not in df.columns]
        if missing_cols:
            errors.append(f"Missing {len(missing_cols)} required columns: {missing_cols[:5]}")

    # 2. Duplicate rows check
    dup_count = int(df.duplicated().sum())
    if dup_count > 0:
        errors.append(f"Dataset contains {dup_count} duplicate rows.")

    # 3. Missing / Null values check
    null_summary = {}
    for col in df.columns:
        null_count = int(df[col].isnull().sum())
        null_pct = null_count / len(df)
        if null_pct > max_null_pct:
            errors.append(f"Column '{col}' has {null_pct:.1%} null values (exceeds threshold of {max_null_pct:.1%}).")
        if null_count > 0:
            null_summary[col] = null_count

    # 4. Numeric Range Invariants
    for col, (min_val, max_val) in NUMERIC_RANGES.items():
        if col in df.columns:
            non_null = df[col].dropna()
            if not np.issubdtype(non_null.dtype, np.number):
                errors.append(f"Column '{col}' must be numeric, got dtype {non_null.dtype}.")
                continue
            col_min = non_null.min()
            col_max = non_null.max()
            if col_min < min_val or col_max > max_val:
                errors.append(
                    f"Column '{col}' range violation: values range from {col_min} to {col_max}, "
                    f"expected [{min_val}, {max_val}]."
                )

    # 5. Relational consistency checks
    if "TotalWorkingYears" in df.columns and "YearsAtCompany" in df.columns:
        invalid_years = (df["YearsAtCompany"] > df["TotalWorkingYears"]).sum()
        if invalid_years > 0:
            errors.append(
                f"Logical inconsistency: {invalid_years} rows have YearsAtCompany > TotalWorkingYears."
            )

    if "YearsInCurrentRole" in df.columns and "YearsAtCompany" in df.columns:
        invalid_role_years = (df["YearsInCurrentRole"] > df["YearsAtCompany"]).sum()
        if invalid_role_years > 0:
            errors.append(
                f"Logical inconsistency: {invalid_role_years} rows have YearsInCurrentRole > YearsAtCompany."
            )

    if errors:
        error_msg = "\n  - " + "\n  - ".join(errors)
        raise DataQualityError(f"Data quality checks failed with {len(errors)} error(s):{error_msg}")

    return {
        "status": "PASSED",
        "row_count": len(df),
        "column_count": len(df.columns),
        "duplicate_rows": dup_count,
        "null_columns_count": len(null_summary),
    }

