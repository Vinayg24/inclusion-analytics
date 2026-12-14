"""
Validation utilities for HR dataset uploads.
"""
from __future__ import annotations

import datetime
from typing import Any
import pandas as pd

# Canonical required and optional columns
REQUIRED_COLUMNS: list[str] = [
    "employee_id",
    "department",
    "gender",
    "ethnicity",
    "tenure",
    "job_level",
]

OPTIONAL_COLUMNS: list[str] = [
    "salary",
    "promoted_flag",
    "attrited_flag",
    "hire_date",
]

# Configurable allowed value sets (checked case-insensitively)
DEFAULT_ALLOWED_GENDERS: set[str] = {
    "female",
    "male",
    "non-binary",
    "gender non-conforming",
    "prefer not to say",
    "other",
    "unknown",
}

DEFAULT_ALLOWED_ETHNICITIES: set[str] = {
    "asian",
    "black or african american",
    "hispanic or latino",
    "white",
    "two or more races",
    "native hawaiian or other pacific islander",
    "american indian or alaska native",
    "not disclosed",
    "other",
    "unknown",
}

BOOLEAN_TRUE_VALUES = {True, 1, "1", "true", "yes", "y", "t"}
BOOLEAN_FALSE_VALUES = {False, 0, "0", "false", "no", "n", "f"}


def validate_upload_schema(
    df: pd.DataFrame,
    allowed_genders: set[str] | None = None,
    allowed_ethnicities: set[str] | None = None,
) -> list[dict[str, Any]]:
    """
    Validate dataset structure, schema, types, and values.

    Returns:
        List of row-level error dicts: [{"row": int, "column": str, "message": str}].
        If list is empty, the dataset passed validation.
    """
    errors: list[dict[str, Any]] = []

    # Normalise column names (strip whitespace and lower case for matching)
    col_mapping = {str(col).strip().lower(): col for col in df.columns}

    # 1. Check for missing required columns
    for req_col in REQUIRED_COLUMNS:
        if req_col not in col_mapping:
            errors.append(
                {
                    "row": 0,
                    "column": req_col,
                    "message": f"Missing required column: '{req_col}'",
                }
            )

    # If critical columns are missing, return early since row-level checks will fail
    if errors:
        return errors

    # Map matched columns to standard names
    active_cols = {col_name: col_mapping[col_name] for col_name in REQUIRED_COLUMNS}
    for opt_col in OPTIONAL_COLUMNS:
        if opt_col in col_mapping:
            active_cols[opt_col] = col_mapping[opt_col]

    genders_check = (
        {g.lower() for g in allowed_genders}
        if allowed_genders is not None
        else DEFAULT_ALLOWED_GENDERS
    )
    ethnicities_check = (
        {e.lower() for e in allowed_ethnicities}
        if allowed_ethnicities is not None
        else DEFAULT_ALLOWED_ETHNICITIES
    )

    # 2. Check duplicate employee_ids
    emp_col = active_cols["employee_id"]
    emp_series = df[emp_col].astype(str).str.strip()
    duplicates = df[emp_series.duplicated(keep=False)]
    if not duplicates.empty:
        for idx, val in duplicates[emp_col].items():
            errors.append(
                {
                    "row": int(idx) + 1,
                    "column": "employee_id",
                    "message": f"Duplicate employee_id '{val}' found.",
                }
            )

    # 3. Row-level validations
    for idx, row in df.iterrows():
        row_num = int(idx) + 1  # 1-indexed data row

        # Check required fields for nulls / empty strings
        for req_col in REQUIRED_COLUMNS:
            actual_col = active_cols[req_col]
            val = row[actual_col]
            if pd.isna(val) or str(val).strip() == "" or str(val).strip().lower() == "nan":
                errors.append(
                    {
                        "row": row_num,
                        "column": req_col,
                        "message": f"Required field '{req_col}' cannot be null or empty.",
                    }
                )

        # Tenure check (must be numeric >= 0)
        tenure_val = row[active_cols["tenure"]]
        if not pd.isna(tenure_val) and str(tenure_val).strip() != "":
            try:
                t_float = float(tenure_val)
                if t_float < 0:
                    errors.append(
                        {
                            "row": row_num,
                            "column": "tenure",
                            "message": f"Tenure cannot be negative ({t_float}).",
                        }
                    )
            except (ValueError, TypeError):
                errors.append(
                    {
                        "row": row_num,
                        "column": "tenure",
                        "message": f"Tenure must be a valid number, got '{tenure_val}'.",
                    }
                )

        # Gender validation
        gender_val = row[active_cols["gender"]]
        if not pd.isna(gender_val) and str(gender_val).strip() != "":
            g_str = str(gender_val).strip().lower()
            if g_str not in genders_check:
                errors.append(
                    {
                        "row": row_num,
                        "column": "gender",
                        "message": f"Invalid gender '{gender_val}'. Allowed values: {sorted(genders_check)}.",
                    }
                )

        # Ethnicity validation
        ethnicity_val = row[active_cols["ethnicity"]]
        if not pd.isna(ethnicity_val) and str(ethnicity_val).strip() != "":
            e_str = str(ethnicity_val).strip().lower()
            if e_str not in ethnicities_check:
                errors.append(
                    {
                        "row": row_num,
                        "column": "ethnicity",
                        "message": f"Invalid ethnicity '{ethnicity_val}'.",
                    }
                )

        # Salary check (optional, but if present must be numeric >= 0)
        if "salary" in active_cols:
            salary_val = row[active_cols["salary"]]
            if not pd.isna(salary_val) and str(salary_val).strip() != "":
                try:
                    s_float = float(salary_val)
                    if s_float < 0:
                        errors.append(
                            {
                                "row": row_num,
                                "column": "salary",
                                "message": f"Salary cannot be negative ({s_float}).",
                            }
                        )
                except (ValueError, TypeError):
                    errors.append(
                        {
                            "row": row_num,
                            "column": "salary",
                            "message": f"Salary must be numeric, got '{salary_val}'.",
                        }
                    )

        # Promoted flag check (optional, boolean-like)
        if "promoted_flag" in active_cols:
            p_val = row[active_cols["promoted_flag"]]
            if not pd.isna(p_val) and str(p_val).strip() != "":
                clean_p = p_val if isinstance(p_val, (bool, int)) else str(p_val).strip().lower()
                if clean_p not in BOOLEAN_TRUE_VALUES and clean_p not in BOOLEAN_FALSE_VALUES:
                    errors.append(
                        {
                            "row": row_num,
                            "column": "promoted_flag",
                            "message": f"Promoted flag must be a boolean (True/False/1/0), got '{p_val}'.",
                        }
                    )

        # Attrited flag check (optional, boolean-like)
        if "attrited_flag" in active_cols:
            a_val = row[active_cols["attrited_flag"]]
            if not pd.isna(a_val) and str(a_val).strip() != "":
                clean_a = a_val if isinstance(a_val, (bool, int)) else str(a_val).strip().lower()
                if clean_a not in BOOLEAN_TRUE_VALUES and clean_a not in BOOLEAN_FALSE_VALUES:
                    errors.append(
                        {
                            "row": row_num,
                            "column": "attrited_flag",
                            "message": f"Attrited flag must be a boolean (True/False/1/0), got '{a_val}'.",
                        }
                    )

        # Hire date check (optional, valid date)
        if "hire_date" in active_cols:
            h_val = row[active_cols["hire_date"]]
            if not pd.isna(h_val) and str(h_val).strip() != "":
                try:
                    pd.to_datetime(h_val)
                except Exception:
                    errors.append(
                        {
                            "row": row_num,
                            "column": "hire_date",
                            "message": f"Hire date must be a valid date format, got '{h_val}'.",
                        }
                    )

    return errors

