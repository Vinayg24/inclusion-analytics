"""
Unit tests for data quality and schema validation constraints.
"""
import pytest
import pandas as pd
import numpy as np
from ml.src.data_quality import validate_schema, DataQualityError


def create_valid_dummy_df():
    """Generates a minimal valid mock dataframe matching expected schema."""
    return pd.DataFrame({
        "Age": [25, 40, 55],
        "Attrition": ["No", "Yes", "No"],
        "BusinessTravel": ["Travel_Rarely", "Travel_Frequently", "Non-Travel"],
        "DailyRate": [800, 1100, 1400],
        "Department": ["Sales", "Research & Development", "Human Resources"],
        "DistanceFromHome": [5, 10, 2],
        "Education": [3, 4, 2],
        "EducationField": ["Life Sciences", "Medical", "Marketing"],
        "EnvironmentSatisfaction": [3, 2, 4],
        "Gender": ["Female", "Male", "Female"],
        "HourlyRate": [50, 75, 90],
        "JobInvolvement": [3, 2, 4],
        "JobLevel": [2, 3, 1],
        "JobRole": ["Sales Executive", "Research Scientist", "Human Resources"],
        "JobSatisfaction": [4, 2, 3],
        "MaritalStatus": ["Single", "Married", "Divorced"],
        "MonthlyIncome": [5000, 8500, 3200],
        "MonthlyRate": [12000, 18000, 9000],
        "NumCompaniesWorked": [1, 3, 2],
        "OverTime": ["Yes", "No", "No"],
        "PercentSalaryHike": [12, 15, 11],
        "PerformanceRating": [3, 3, 4],
        "RelationshipSatisfaction": [3, 2, 4],
        "StockOptionLevel": [0, 1, 2],
        "TotalWorkingYears": [5, 18, 30],
        "TrainingTimesLastYear": [2, 3, 2],
        "WorkLifeBalance": [3, 2, 4],
        "YearsAtCompany": [3, 10, 20],
        "YearsInCurrentRole": [2, 5, 8],
        "YearsSinceLastPromotion": [1, 2, 4],
        "YearsWithCurrManager": [2, 4, 7],
    })


def test_validate_schema_valid_data():
    """Verify clean dataset passes schema validation."""
    df = create_valid_dummy_df()
    res = validate_schema(df)
    assert res["status"] == "PASSED"
    assert res["row_count"] == 3


def test_validate_schema_rejects_empty():
    """Verify empty DataFrame raises DataQualityError."""
    with pytest.raises(DataQualityError, match="Dataset is empty or None"):
        validate_schema(pd.DataFrame())


def test_validate_schema_rejects_missing_columns():
    """Verify DataFrame missing critical columns raises DataQualityError."""
    df = create_valid_dummy_df().drop(columns=["MonthlyIncome", "Department"])
    with pytest.raises(DataQualityError, match="Missing 2 required columns"):
        validate_schema(df)


def test_validate_schema_rejects_out_of_range():
    """Verify invalid numeric ranges raise DataQualityError."""
    df = create_valid_dummy_df()
    df.loc[0, "Age"] = 150  # Out of range [18, 100]
    with pytest.raises(DataQualityError, match="range violation"):
        validate_schema(df)


def test_validate_schema_rejects_illogical_years():
    """Verify YearsAtCompany > TotalWorkingYears raises DataQualityError."""
    df = create_valid_dummy_df()
    df.loc[0, "YearsAtCompany"] = 10
    df.loc[0, "TotalWorkingYears"] = 2  # Impossible
    with pytest.raises(DataQualityError, match="Logical inconsistency"):
        validate_schema(df)


def test_validate_schema_rejects_duplicates():
    """Verify duplicate records are detected."""
    df = create_valid_dummy_df()
    df_dup = pd.concat([df, df.iloc[[0]]], ignore_index=True)
    with pytest.raises(DataQualityError, match="duplicate rows"):
        validate_schema(df_dup)

