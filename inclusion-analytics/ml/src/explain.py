"""
Explainability, feature importance, and proxy detection module for Inclusion Analytics ML package.
Provides permutation feature importance, built-in model importances, and sanity checks against
HR domain logic while auditing potential proxies for protected attributes.
"""
from __future__ import annotations

from typing import Dict, Any, List, Tuple, Optional
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.pipeline import Pipeline


def get_feature_names_from_preprocessor(preprocessor) -> List[str]:
    """
    Extracts transformed feature names from a fitted ColumnTransformer.
    """
    output_features = []
    for name, transformer, columns in preprocessor.transformers_:
        if name == "remainder" and transformer == "drop":
            continue
        if hasattr(transformer, "named_steps"):
            # Check for OneHotEncoder in pipeline
            if "onehot" in transformer.named_steps:
                ohe = transformer.named_steps["onehot"]
                cats = ohe.get_feature_names_out(columns)
                output_features.extend(cats)
            else:
                output_features.extend(columns)
        elif hasattr(transformer, "get_feature_names_out"):
            output_features.extend(transformer.get_feature_names_out(columns))
        else:
            output_features.extend(columns)
    return output_features


def compute_permutation_importance(
    pipeline: Pipeline,
    X_val: pd.DataFrame,
    y_val: np.ndarray,
    n_repeats: int = 5,
    random_state: int = 42,
    scoring: str = "average_precision",
) -> pd.DataFrame:
    """
    Computes permutation feature importance on raw validation features.
    
    Permutation importance measures how much performance drops when a feature's
    values are randomly shuffled, capturing true predictive reliance without model bias.
    """
    result = permutation_importance(
        pipeline,
        X_val,
        y_val,
        n_repeats=n_repeats,
        random_state=random_state,
        scoring=scoring,
        n_jobs=-1,
    )

    df_importance = pd.DataFrame(
        {
            "feature": X_val.columns,
            "importance_mean": result.importances_mean,
            "importance_std": result.importances_std,
        }
    ).sort_values(by="importance_mean", ascending=False).reset_index(drop=True)

    return df_importance


def inspect_model_importances(
    pipeline: Pipeline,
    top_n: int = 15,
) -> pd.DataFrame:
    """
    Extracts built-in feature importances (Gini/Gain for XGBoost or coefficients for LogisticRegression).
    """
    classifier = pipeline.named_steps["classifier"]
    preprocessor = pipeline.named_steps["preprocessor"]

    feature_names = get_feature_names_from_preprocessor(preprocessor)

    # 1. XGBoost
    if hasattr(classifier, "feature_importances_"):
        importances = classifier.feature_importances_
        df = pd.DataFrame({"feature": feature_names, "importance": importances})
        return df.sort_values(by="importance", ascending=False).head(top_n).reset_index(drop=True)

    # 2. Logistic Regression
    elif hasattr(classifier, "coef_"):
        coefs = classifier.coef_[0]
        df = pd.DataFrame(
            {
                "feature": feature_names,
                "coefficient": coefs,
                "abs_importance": np.abs(coefs),
            }
        )
        return df.sort_values(by="abs_importance", ascending=False).head(top_n).reset_index(drop=True)

    return pd.DataFrame()


def audit_proxy_correlations(
    df: pd.DataFrame,
    protected_df: pd.DataFrame,
    correlation_threshold: float = 0.40,
) -> List[Dict[str, Any]]:
    """
    Audits feature correlations against isolated protected attributes (Gender, Age)
    to detect unintentional proxy variables before deployment.
    """
    flagged_proxies = []

    # Prepare numeric protected frames
    prot_clean = pd.DataFrame()
    for col in protected_df.columns:
        if protected_df[col].dtype == object:
            # Binary encode string categoricals (e.g. Female=1, Male=0)
            prot_clean[col] = (protected_df[col].astype(str).str.lower() == "female").astype(int)
        else:
            prot_clean[col] = protected_df[col]

    # Evaluate numeric features
    numeric_features = df.select_dtypes(include=[np.number]).columns
    for feat in numeric_features:
        for prot_col in prot_clean.columns:
            try:
                corr = float(df[feat].corr(prot_clean[prot_col]))
                if abs(corr) >= correlation_threshold:
                    flagged_proxies.append(
                        {
                            "feature": feat,
                            "protected_attribute": prot_col,
                            "correlation": corr,
                            "severity": "HIGH" if abs(corr) >= 0.60 else "MEDIUM",
                            "recommendation": (
                                f"Feature '{feat}' has |r| = {abs(corr):.2f} with '{prot_col}'. "
                                "Review whether this feature acts as an unfair proxy."
                            ),
                        }
                    )
            except Exception:
                continue

    return flagged_proxies

