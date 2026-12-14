"""
Preprocessing pipeline module for Inclusion Analytics ML package.
Constructs leak-free scikit-learn ColumnTransformers and Pipelines.
"""
from __future__ import annotations

from typing import List, Tuple, Optional, Any
from sklearn.base import BaseEstimator
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.src.features import FeatureEngineer


# Canonical feature definitions after feature engineering
NUMERIC_FEATURES: List[str] = [
    "DailyRate",
    "DistanceFromHome",
    "Education",
    "EnvironmentSatisfaction",
    "HourlyRate",
    "JobInvolvement",
    "JobLevel",
    "JobSatisfaction",
    "MonthlyIncome",
    "MonthlyRate",
    "NumCompaniesWorked",
    "PercentSalaryHike",
    "PerformanceRating",
    "RelationshipSatisfaction",
    "StockOptionLevel",
    "TotalWorkingYears",
    "TrainingTimesLastYear",
    "WorkLifeBalance",
    "YearsAtCompany",
    "YearsInCurrentRole",
    "YearsSinceLastPromotion",
    "YearsWithCurrManager",
    "OverTimeFlag",
    "PromotionStagnationRatio",
    "IncomeVsJobLevelMedian",
    "RoleStabilityRatio",
    "ManagerStabilityRatio",
    "CompositeSatisfaction",
]

CATEGORICAL_FEATURES: List[str] = [
    "BusinessTravel",
    "Department",
    "EducationField",
    "JobRole",
    "OverTime",
    "TenureBucket",
]


def build_preprocessor(
    numeric_cols: Optional[List[str]] = None,
    categorical_cols: Optional[List[str]] = None,
) -> ColumnTransformer:
    """
    Constructs a ColumnTransformer that scales numeric features and one-hot encodes categoricals.
    """
    num_cols = numeric_cols or NUMERIC_FEATURES
    cat_cols = categorical_cols or CATEGORICAL_FEATURES

    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )

    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="constant", fill_value="Missing")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, num_cols),
            ("cat", categorical_transformer, cat_cols),
        ],
        remainder="drop",
    )

    return preprocessor


def build_pipeline(
    classifier: BaseEstimator,
    numeric_cols: Optional[List[str]] = None,
    categorical_cols: Optional[List[str]] = None,
) -> Pipeline:
    """
    Constructs an end-to-end scikit-learn Pipeline with feature engineering,
    column transformation, and the final classification estimator.
    
    Guarantees:
      - ZERO data leakage between train/val/test splits or CV folds
      - Pure scikit-learn serialization (joblib exportable)
      - Predicts directly on raw feature DataFrames at inference time
    """
    feature_engineer = FeatureEngineer()
    preprocessor = build_preprocessor(numeric_cols, categorical_cols)

    pipeline = Pipeline(
        steps=[
            ("features", feature_engineer),
            ("preprocessor", preprocessor),
            ("classifier", classifier),
        ]
    )

    return pipeline

