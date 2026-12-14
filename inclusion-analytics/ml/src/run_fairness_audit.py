"""
Master fairness audit runner for Inclusion Analytics platform models.
Audits both:
  1. Attrition Risk Predictor (attrition_platform v1.0.0)
  2. Promotion Velocity Predictor (promotion_platform v1.0.0)

Generates:
  - ml/models/fairness_report.json (machine-readable audit & mitigation artifact)
  - ml/models/fairness_report_attrition_v1.0.0.json
  - ml/models/fairness_report_promotion_v1.0.0.json
"""
from __future__ import annotations

import datetime
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from ml.src.platform_data import load_platform_dataset
from ml.src.fairness import (
    audit_model_fairness,
    MIN_SAMPLES_THRESHOLD,
    DEMOGRAPHIC_PARITY_RATIO_THRESHOLD,
    FOUR_FIFTHS_RULE_DISCLAIMER,
    FAIRNESS_LIMITATIONS_DISCLAIMER,
)
from ml.src.mitigation import run_mitigation_experiments


def run_full_audit():
    models_dir = Path(__file__).resolve().parent.parent / "models"
    models_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 80)
    print("  INCLUSION ANALYTICS — COMPREHENSIVE FAIRNESS AUDIT & MITIGATION SUITE")
    print("=" * 80)

    # ─────────────────────────────────────────────────────────────────────────
    # 1. AUDIT ATTRITION PLATFORM MODEL (v1.0.0)
    # ─────────────────────────────────────────────────────────────────────────
    print("\n>>> AUDITING MODEL 1: ATTRITION RISK PREDICTOR (v1.0.0)")
    attr_path = models_dir / "attrition_platform_v1.0.0.joblib"
    if not attr_path.exists():
        raise FileNotFoundError(f"Attrition model artifact not found at {attr_path}")
    attr_pipeline = joblib.load(attr_path)

    X_attr, y_attr, sensitive_attr = load_platform_dataset(target_col="attrited_flag")

    # Split train/test (80/20) for consistent test set evaluation
    X_tr_a, X_te_a, y_tr_a, y_te_a, s_tr_a, s_te_a = train_test_split(
        X_attr, y_attr, sensitive_attr, test_size=0.20, stratify=y_attr, random_state=42
    )

    print("Evaluating test set fairness metrics (Fairlearn)...")
    attr_audit = audit_model_fairness(
        model=attr_pipeline,
        X=X_te_a,
        y=y_te_a,
        sensitive_df=s_te_a,
        decision_threshold=0.25,
        n_bootstraps=500,
        min_samples=MIN_SAMPLES_THRESHOLD,
        random_state=42,
    )

    print("Running mitigation experiments on Attrition model...")
    attr_mitigation = run_mitigation_experiments(
        baseline_pipeline=attr_pipeline,
        X_train=X_tr_a,
        y_train=y_tr_a,
        sensitive_train=s_tr_a,
        X_test=X_te_a,
        y_test=y_te_a,
        sensitive_test=s_te_a,
        is_promotion_model=False,
        flagged_proxy_col="salary",
        primary_sensitive_attr="gender",
        random_state=42,
    )

    attr_report = {
        "model_name": "attrition_platform",
        "model_version": "1.0.0",
        "audited_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "task": "binary_classification",
        "target": "attrited_flag",
        "decision_threshold": 0.25,
        "audit_metrics": attr_audit,
        "mitigation_experiments": attr_mitigation,
    }

    # Save individual report
    attr_report_path = models_dir / "fairness_report_attrition_v1.0.0.json"
    with open(attr_report_path, "w", encoding="utf-8") as f:
        json.dump(attr_report, f, indent=2)
    print(f"Attrition fairness report saved to {attr_report_path}")

    # ─────────────────────────────────────────────────────────────────────────
    # 2. AUDIT PROMOTION PLATFORM MODEL (v1.0.0)
    # ─────────────────────────────────────────────────────────────────────────
    print("\n>>> AUDITING MODEL 2: PROMOTION VELOCITY PREDICTOR (v1.0.0)")
    prom_path = models_dir / "promotion_platform_v1.0.0.joblib"
    if not prom_path.exists():
        raise FileNotFoundError(f"Promotion model artifact not found at {prom_path}")
    prom_pipeline = joblib.load(prom_path)

    X_prom, y_prom, sensitive_prom = load_platform_dataset(target_col="promoted_flag")

    X_tr_p, X_te_p, y_tr_p, y_te_p, s_tr_p, s_te_p = train_test_split(
        X_prom, y_prom, sensitive_prom, test_size=0.20, stratify=y_prom, random_state=42
    )

    print("Evaluating test set fairness metrics (Fairlearn)...")
    prom_audit = audit_model_fairness(
        model=prom_pipeline,
        X=X_te_p,
        y=y_te_p,
        sensitive_df=s_te_p,
        decision_threshold=0.30,
        n_bootstraps=500,
        min_samples=MIN_SAMPLES_THRESHOLD,
        random_state=42,
    )

    print("Running mitigation experiments on Promotion model...")
    prom_mitigation = run_mitigation_experiments(
        baseline_pipeline=prom_pipeline,
        X_train=X_tr_p,
        y_train=y_tr_p,
        sensitive_train=s_tr_p,
        X_test=X_te_p,
        y_test=y_te_p,
        sensitive_test=s_te_p,
        is_promotion_model=True,
        flagged_proxy_col="salary",
        primary_sensitive_attr="gender",
        random_state=42,
    )

    prom_report = {
        "model_name": "promotion_platform",
        "model_version": "1.0.0",
        "audited_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "task": "binary_classification",
        "target": "promoted_flag",
        "decision_threshold": 0.30,
        "audit_metrics": prom_audit,
        "mitigation_experiments": prom_mitigation,
    }

    prom_report_path = models_dir / "fairness_report_promotion_v1.0.0.json"
    with open(prom_report_path, "w", encoding="utf-8") as f:
        json.dump(prom_report, f, indent=2)
    print(f"Promotion fairness report saved to {prom_report_path}")

    # ─────────────────────────────────────────────────────────────────────────
    # 3. MASTER FAIRNESS REPORT (Combined for Backend Engine)
    # ─────────────────────────────────────────────────────────────────────────
    master_report = {
        "report_version": "1.0.0",
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "framework": "Fairlearn 0.15.0 / Scikit-Learn 1.7.0 / XGBoost 3.4.1",
        "data_honesty_statement": (
            "NOTICE ON SYNTHETIC AND BENCHMARK DATA: These audit findings and mitigation experiments "
            "were conducted on synthetic platform benchmark data aligned with university HR parameters. "
            "They validate the mathematical correctness and operational efficacy of the auditing pipeline. "
            "They do NOT constitute proof that any real institution's model or workforce is fair or equitable. "
            "A real institutional deployment requires longitudinal workforce validation, comprehensive sample "
            "sizes across all intersectional protected groups, and review by qualified labor/employment legal counsel."
        ),
        "disclaimers": {
            "four_fifths_rule": FOUR_FIFTHS_RULE_DISCLAIMER,
            "fairness_limitations": FAIRNESS_LIMITATIONS_DISCLAIMER,
        },
        "models": {
            "attrition_platform_v1.0.0": attr_report,
            "promotion_platform_v1.0.0": prom_report,
        },
    }

    master_path = models_dir / "fairness_report.json"
    with open(master_path, "w", encoding="utf-8") as f:
        json.dump(master_report, f, indent=2)
    print(f"\n[+] Master fairness report saved to {master_path}")

    # Print summary tables to console
    print("\n" + "=" * 80)
    print("  SUMMARY: ATTRITION MODEL MITIGATION TRADE-OFF TABLE")
    print("=" * 80)
    df_attr_comp = pd.DataFrame(attr_mitigation["comparison_table"])
    cols_to_print = ["candidate", "accuracy", "roc_auc", "pr_auc", "gender_dp_ratio", "gender_dp_diff", "gender_eq_odds_diff"]
    print(df_attr_comp[cols_to_print].to_string(index=False))

    print("\n" + "=" * 80)
    print("  SUMMARY: PROMOTION MODEL MITIGATION TRADE-OFF TABLE")
    print("=" * 80)
    df_prom_comp = pd.DataFrame(prom_mitigation["comparison_table"])
    print(df_prom_comp[cols_to_print].to_string(index=False))

    print("\n" + "=" * 80)
    print("  AUDIT COMPLETE")
    print("=" * 80)

    return master_report


if __name__ == "__main__":
    run_full_audit()

