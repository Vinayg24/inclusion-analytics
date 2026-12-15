"""
Data loading and schema mapping module for the Inclusion Analytics ML package.
Loads the IBM HR Analytics Employee Attrition dataset (or equivalent),
extracts protected attributes into a separate frame to prevent disparate treatment,
and maps fields to the Inclusion Analytics platform schema.
"""
from __future__ import annotations

import os
import hashlib
from typing import Tuple, List, Dict, Any, Optional
import pandas as pd
import numpy as np

# Canonical protected attributes that MUST NOT be used in model training
PROTECTED_ATTRIBUTES: List[str] = ["Gender", "Age"]

# Additional demographic or non-job-performance sensitive features kept out of features
SENSITIVE_ATTRIBUTES: List[str] = ["MaritalStatus", "Over18"]

# Constant/identifier columns to drop
UNINFORMATIVE_COLUMNS: List[str] = ["EmployeeCount", "EmployeeNumber", "StandardHours"]

# Target column name
TARGET_COLUMN: str = "Attrition"

# Default local path to raw dataset
DEFAULT_DATA_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "raw", "ibm_hr_attrition.csv"
)

# Canonical remote URL for dataset retrieval
REMOTE_DATA_URL = "https://raw.githubusercontent.com/IBM/employee-attrition-aif360/master/data/emp_attrition.csv"


def compute_file_hash(filepath: str) -> str:
    """Compute SHA-256 hash of a file for reproducibility and tracking."""
    if not os.path.exists(filepath):
        return "file_not_found"
    sha256 = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            sha256.update(chunk)
    return sha256.hexdigest()


def load_raw_data(data_path: Optional[str] = None) -> pd.DataFrame:
    """
    Load raw IBM HR Attrition dataset from disk or download if absent.
    
    Returns:
        pd.DataFrame containing the raw dataset (1,470 rows x 35 columns).
    """
    path = data_path or DEFAULT_DATA_PATH
    if not os.path.exists(path):
        import urllib.request
        os.makedirs(os.path.dirname(path), exist_ok=True)
        req = urllib.request.Request(REMOTE_DATA_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = resp.read()
        with open(path, "wb") as f:
            f.write(data)

    df = pd.read_csv(path)
    return df


def prepare_dataset(
    df: pd.DataFrame,
    target_col: str = TARGET_COLUMN,
    include_promotion_proxy: bool = False,
) -> Tuple[pd.DataFrame, pd.Series, pd.DataFrame, Dict[str, Any]]:
    """
    Prepares dataset by strictly isolating protected attributes from model features.
    
    Returns:
        X (pd.DataFrame): Training features without any protected or uninformative attributes.
        y (pd.Series): Binary target (1 = Attrition Yes, 0 = Attrition No).
        protected_df (pd.DataFrame): Isolated protected attributes (Gender, Age, etc.) for fairness auditing.
        meta (dict): Metadata including data shape, class distribution, and column inventory.
    """
    df_copy = df.copy()

    # 1. Extract and encode target
    if target_col not in df_copy.columns:
        raise KeyError(f"Target column '{target_col}' not found in DataFrame.")

    if pd.api.types.is_string_dtype(df_copy[target_col]) or df_copy[target_col].dtype == object:
        y = (df_copy[target_col].str.strip().str.lower() == "yes").astype(int)
    else:
        y = df_copy[target_col].astype(int)

    # 2. Extract and isolate protected attributes into separate frame
    available_protected = [col for col in (PROTECTED_ATTRIBUTES + SENSITIVE_ATTRIBUTES) if col in df_copy.columns]
    protected_df = df_copy[available_protected].copy()

    # 3. Drop target, protected attributes, and uninformative constants
    cols_to_drop = [target_col] + available_protected + UNINFORMATIVE_COLUMNS
    cols_to_drop = [c for c in cols_to_drop if c in df_copy.columns]
    X = df_copy.drop(columns=cols_to_drop)

    # 4. Optional promotion proxy target: 1 if promoted in the last year, 0 otherwise
    if include_promotion_proxy and "YearsSinceLastPromotion" in df_copy.columns:
        protected_df["PromotionProxy"] = (df_copy["YearsSinceLastPromotion"] <= 1).astype(int)

    meta = {
        "total_records": len(df),
        "feature_count": X.shape[1],
        "feature_columns": list(X.columns),
        "protected_columns": available_protected,
        "positive_count": int(y.sum()),
        "negative_count": int((y == 0).sum()),
        "base_rate": float(y.mean()),
    }

    return X, y, protected_df, meta

