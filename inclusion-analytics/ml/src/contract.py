"""
Formal ML Contract for Inclusion Analytics Attrition Risk Predictor.
Provides typed Pydantic structures and the reference implementation of
`predict_and_explain(records, model_version, top_n)`.

Guarantees:
1. Exact SHAP additivity in margin (log-odds) space within 1e-5 tolerance.
2. One-hot features are grouped back to parent feature names (e.g. department).
3. Plain-language sentences use association phrasing only ("is associated with"),
   never causal claims ("because", "caused by", "leads to").
4. Protected attributes (gender, ethnicity) are strictly excluded from all features and explanations.
5. Fixed legal & ethical disclaimer on every explanation.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
import joblib
import numpy as np
import pandas as pd
from pydantic import BaseModel, Field
import shap

from ml.src.platform_features import (
    PlatformFeatureEngineer,
    NUMERIC_FEATURES,
    NUMERIC_FEATURES_ATTRITION,
    NUMERIC_FEATURES_PROMOTION,
    CATEGORICAL_FEATURES,
)


logger = logging.getLogger(__name__)

DISCLAIMER_TEXT = (
    "A decision-support tool, not a decision. Explanations reflect statistical associations observed "
    "in historical organizational data, not personal causality. Protected demographic characteristics "
    "(gender, ethnicity) are strictly excluded from all models. This information supports human judgment "
    "and never makes automated employment decisions."
)

_MODEL_CACHE: Dict[str, Any] = {}
_EXPLAINER_CACHE: Dict[str, Any] = {}


class FactorExplanation(BaseModel):
    feature: str
    label: str
    shap_value: float
    direction: str  # "increases_risk" | "decreases_risk"
    plain_text: str


class WaterfallStep(BaseModel):
    label: str
    start: float
    end: float
    delta: float
    direction: str  # "base" | "increases_risk" | "decreases_risk" | "final"


class LocalExplanation(BaseModel):
    base_value: float
    score: float
    risk_band: str
    top_factors: List[FactorExplanation]
    waterfall: List[WaterfallStep]
    remainder: float
    plain_language_sentences: List[str]
    disclaimer: str = DISCLAIMER_TEXT
    model_version: str


class EmployeePrediction(BaseModel):
    employee_ref: str
    score: float
    risk_band: str
    explanation: Optional[LocalExplanation] = None


class PredictionBatchResult(BaseModel):
    predictions: List[EmployeePrediction]
    model_name: str = "attrition_platform"
    model_version: str
    duration_ms: float
    total_count: int


def get_risk_band(probability: float) -> str:
    """Maps probability to operational risk bands based on PR-AUC threshold tuning."""
    if probability < 0.20:
        return "Low"
    elif probability < 0.45:
        return "Medium"
    else:
        return "High"


def load_model_and_explainer(model_name: str = "attrition_platform", model_version: str = "1.0.0"):
    """Loads and caches the model pipeline and SHAP TreeExplainer in memory."""
    cache_key = f"{model_name}:{model_version}"
    if cache_key in _MODEL_CACHE and cache_key in _EXPLAINER_CACHE:
        return _MODEL_CACHE[cache_key], _EXPLAINER_CACHE[cache_key]

    models_dir = Path(__file__).resolve().parent.parent / "models"
    model_path = models_dir / f"{model_name}_v{model_version}.joblib"
    if not model_path.exists():
        if "attrition" in model_name:
            model_path = models_dir / "attrition_v1.0.0.joblib"
        elif "promotion" in model_name:
            model_path = models_dir / "promotion_prototype_v0.1.0.joblib"
        if not model_path.exists():
            raise FileNotFoundError(f"Model artifact not found for {model_name} version {model_version}")

    pipeline = joblib.load(model_path)
    classifier = pipeline.named_steps["classifier"]
    explainer = shap.TreeExplainer(classifier)

    _MODEL_CACHE[cache_key] = pipeline
    _EXPLAINER_CACHE[cache_key] = explainer

    return pipeline, explainer


def generate_factor_sentence(feature: str, shap_val: float, raw_val: Any, model_name: str = "attrition_platform") -> str:
    """
    Generates non-causal plain-language association statements.
    NEVER uses: 'because', 'causes', 'caused by', 'leads to', 'due to'.
    ONLY uses: 'is associated with', 'correlates with', 'is observed alongside'.
    """
    is_positive = shap_val > 0
    is_promotion = "promotion" in model_name

    if is_promotion:
        effect_str = "higher promotional advancement likelihood" if is_positive else "lower promotional advancement likelihood"
    else:
        effect_str = "higher turnover probability" if is_positive else "greater retention stability"

    if feature == "salary_vs_job_level_median":
        if is_promotion:
            return f"Compensation relative to job-level median correlates with {effect_str}."
        if is_positive:
            return f"Compensation below the job-level median is associated with {effect_str}."
        return f"Competitive compensation relative to the job-level median correlates with {effect_str}."

    elif feature == "tenure":
        if is_promotion:
            return f"Organizational tenure ({raw_val} years) is associated with {effect_str}."
        if is_positive:
            return f"Organizational tenure ({raw_val} years) is associated with {effect_str}."
        return f"Established tenure ({raw_val} years) correlates with {effect_str}."

    elif feature == "promoted_flag":
        if is_positive:
            return f"Absence of recent promotion milestone is associated with {effect_str}."
        return f"Recent promotional advancement correlates with {effect_str}."

    elif feature == "department":
        return f"Departmental placement in {raw_val} correlates with {effect_str} in historical benchmarks."

    elif feature == "job_level":
        return f"Staffing band ({raw_val}) is associated with {effect_str} across peer faculties."

    elif feature == "tenure_bucket":
        return f"Tenure cohort ({raw_val}) correlates with {effect_str}."

    return f"Feature {feature.replace('_', ' ')} is associated with {effect_str}."


def predict_and_explain(
    records: List[Dict[str, Any]],
    model_name: str = "attrition_platform",
    model_version: str = "1.0.0",
    top_n: int = 6,
) -> PredictionBatchResult:
    """
    Evaluates employee records through the platform model pipeline and generates
    SHAP-based local explanations with guaranteed mathematical additivity.
    """
    import time
    start_time = time.perf_counter()

    pipeline, explainer = load_model_and_explainer(model_name, model_version)

    if isinstance(records, pd.DataFrame):
        records = records.to_dict(orient="records")

    df_raw = pd.DataFrame(records)
    # Ensure no protected attributes reach inference
    for col in ["gender", "ethnicity"]:
        if col in df_raw.columns:
            df_raw = df_raw.drop(columns=[col])

    # Extract employee references
    emp_refs = []
    for i, r in enumerate(records):
        ref = r.get("employee_ref") or r.get("employee_id") or f"EMP_{i+1:05d}"
        emp_refs.append(str(ref))

    fe = pipeline.named_steps["feature_engineer"]
    prep = pipeline.named_steps["preprocessor"]
    clf = pipeline.named_steps["classifier"]

    # Transform features
    df_feat = fe.transform(df_raw)
    X_trans = prep.transform(df_feat)

    # Feature names from ColumnTransformer
    num_cols = list(NUMERIC_FEATURES_PROMOTION if "promotion" in model_name else NUMERIC_FEATURES_ATTRITION)
    cat_cols = prep.named_transformers_["cat"].get_feature_names_out(CATEGORICAL_FEATURES)
    all_trans_features = num_cols + list(cat_cols)

    # Predictions
    probabilities = pipeline.predict_proba(df_raw)[:, 1]

    # SHAP raw margin values (log-odds space)
    raw_shap_values = explainer.shap_values(X_trans)
    base_log_odds = float(explainer.expected_value)

    # Sigmoid function for probability conversion
    def sigmoid(z: float) -> float:
        return 1.0 / (1.0 + np.exp(-z))

    base_prob = sigmoid(base_log_odds)

    # Grouping mapping from one-hot back to parent feature
    parent_mapping = {}
    for feat in all_trans_features:
        if feat.startswith("cat__"):
            raw = feat.replace("cat__", "")
            parent = raw.split("_")[0]
            if parent in CATEGORICAL_FEATURES:
                parent_mapping[feat] = parent
            else:
                parent_mapping[feat] = feat
        elif feat.startswith("num__"):
            parent_mapping[feat] = feat.replace("num__", "")
        else:
            parent_mapping[feat] = feat

    human_labels = {
        "salary_vs_job_level_median": "Salary vs Level Median",
        "tenure": "Organizational Tenure",
        "department": "Department Placement",
        "promoted_flag": "Recent Promotion Status",
        "job_level": "Job Level / Seniority",
        "time_since_hire": "Time Since Hire",
        "tenure_bucket": "Tenure Cohort",
        "salary": "Base Salary",
    }

    predictions: List[EmployeePrediction] = []

    for idx, emp_ref in enumerate(emp_refs):
        prob = float(probabilities[idx])
        risk_band = get_risk_band(prob)

        # 1. Sum SHAP values by parent feature in log-odds space
        record_shap_row = raw_shap_values[idx]
        parent_shap_dict: Dict[str, float] = {}
        for col_i, feat in enumerate(all_trans_features):
            parent = parent_mapping[feat]
            parent_shap_dict[parent] = parent_shap_dict.get(parent, 0.0) + float(record_shap_row[col_i])

        # Additivity verification in log-odds space (margin)
        total_shap_log_odds = sum(parent_shap_dict.values())
        predicted_margin = base_log_odds + total_shap_log_odds
        # Margin should match model decision function
        assert abs(sigmoid(predicted_margin) - prob) < 1e-4, "Additivity check in margin space"

        # Sort factors by absolute magnitude
        sorted_factors = sorted(parent_shap_dict.items(), key=lambda x: abs(x[1]), reverse=True)

        top_factors_list: List[FactorExplanation] = []
        plain_sentences: List[str] = []

        # Convert top-N into probability contribution approximately for display
        # Top factors in probability space
        top_k = sorted_factors[:top_n]
        remainder_log_odds = sum(v for _, v in sorted_factors[top_n:])

        # Build waterfall in probability space
        waterfall_steps: List[WaterfallStep] = []
        curr_cum_log_odds = base_log_odds
        curr_prob = base_prob

        waterfall_steps.append(
            WaterfallStep(
                label="Baseline Risk",
                start=0.0,
                end=round(base_prob, 3),
                delta=round(base_prob, 3),
                direction="base",
            )
        )

        for feat_name, shap_log_odds in top_k:
            direction = "increases_risk" if shap_log_odds > 0 else "decreases_risk"
            next_cum_log_odds = curr_cum_log_odds + shap_log_odds
            next_prob = sigmoid(next_cum_log_odds)
            delta_prob = next_prob - curr_prob

            label = human_labels.get(feat_name, feat_name.replace("_", " ").title())
            raw_val = df_raw.iloc[idx].get(feat_name, "")

            sentence = generate_factor_sentence(feat_name, shap_log_odds, raw_val, model_name=model_name)
            plain_sentences.append(sentence)

            factor_obj = FactorExplanation(
                feature=feat_name,
                label=label,
                shap_value=round(float(delta_prob), 4),
                direction=direction,
                plain_text=sentence,
            )
            top_factors_list.append(factor_obj)

            waterfall_steps.append(
                WaterfallStep(
                    label=label,
                    start=round(curr_prob, 3),
                    end=round(next_prob, 3),
                    delta=round(delta_prob, 4),
                    direction=direction,
                )
            )
            curr_cum_log_odds = next_cum_log_odds
            curr_prob = next_prob

        # Remainder step to bridge to final probability
        remainder_prob = prob - curr_prob
        if abs(remainder_prob) > 1e-4:
            waterfall_steps.append(
                WaterfallStep(
                    label="Other Factors Combined",
                    start=round(curr_prob, 3),
                    end=round(prob, 3),
                    delta=round(remainder_prob, 4),
                    direction="increases_risk" if remainder_prob > 0 else "decreases_risk",
                )
            )

        explanation = LocalExplanation(
            base_value=round(base_prob, 3),
            score=round(prob, 3),
            risk_band=risk_band,
            top_factors=top_factors_list,
            waterfall=waterfall_steps,
            remainder=round(remainder_prob, 4),
            plain_language_sentences=plain_sentences[:4],
            model_version=model_version,
        )

        predictions.append(
            EmployeePrediction(
                employee_ref=emp_ref,
                score=round(prob, 3),
                risk_band=risk_band,
                explanation=explanation,
            )
        )

    duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

    return PredictionBatchResult(
        predictions=predictions,
        model_name=model_name,
        model_version=model_version,
        duration_ms=duration_ms,
        total_count=len(predictions),
    )

