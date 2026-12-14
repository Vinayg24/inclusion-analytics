# Model Versioning & Lifecycle Governance

**Platform**: Inclusion Analytics  
**Subsystem**: ML Pipeline & Artifact Registry  
**Document Version**: 1.0.0  
**Date**: November 14, 2026  

---

## 1. Versioning Scheme: Semantic Model Versioning (SemVer)

The Inclusion Analytics ML package adheres to Semantic Versioning (`MAJOR.MINOR.PATCH`) for all model artifacts, serializations, and metadata schemas:

$$\text{v}\langle\text{MAJOR}\rangle.\langle\text{MINOR}\rangle.\langle\text{PATCH}\rangle$$

### Version Increment Criteria

| Tier | Increment Trigger | Examples | Downstream Action |
|---|---|---|---|
| **MAJOR** (`X.0.0`) | **Breaking API or Schema Changes** | • Input feature schema changed (new required columns or removed features)<br>• Target definition altered (e.g., from binary attrition to 90-day survival time)<br>• Model input contract incompatible with existing backend callers | Requires backend adapter update and database schema migration |
| **MINOR** (`1.X.0`) | **Model Retraining & Algorithmic Overhauls** | • Switching core algorithm (e.g., Logistic Regression to tuned XGBoost)<br>• Introducing newly engineered non-breaking features<br>• Calibrator restructuring (Isotonic vs Sigmoid) | Backward-compatible; backend consumes updated artifact without code modification |
| **PATCH** (`1.0.X`) | **Maintenance & Calibration Updates** | • Operating threshold recalibration on new institutional baseline<br>• Retraining with identical hyperparameters on newly appended snapshot data<br>• Documentation, metadata, or dependency compatibility updates | Zero backend impact; drop-in replacement |

---

## 2. Artifact File Registry Structure

Every model release produces two companion files stored in `/models`:

```
ml/models/
├── attrition_v1.0.0.joblib            # Serialized fitted scikit-learn Pipeline
├── attrition_v1.0.0_metadata.json     # Machine-readable governance and audit envelope
├── promotion_prototype_v0.1.0.joblib
└── promotion_prototype_v0.1.0_metadata.json
```

---

## 3. Metadata Specification (`_metadata.json`)

To ensure provenance, auditability, and governance compliance, every serialized `.joblib` model must have an identical version-stamped JSON metadata envelope containing:

```json
{
  "model_name": "Inclusion Analytics Attrition Risk Predictor",
  "version": "1.0.0",
  "task": "binary_classification",
  "target": "Attrition",
  "target_mapping": { "No": 0, "Yes": 1 },
  "created_at": "2026-11-14T18:19:49.000000Z",
  "random_seed": 42,
  "frameworks": {
    "python": "3.12.4",
    "scikit_learn": "1.7.0",
    "xgboost": "3.4.1",
    "joblib": "1.5.1"
  },
  "data_provenance": {
    "source": "IBM HR Analytics Employee Attrition (Kaggle/Watson)",
    "sha256": "37f4153096057db378034d60c294157ceb10c538ec18fec00247b9d7a6e138ae",
    "total_records": 1470,
    "train_records": 1028,
    "val_records": 221,
    "test_records": 221,
    "base_rate": 0.1612
  },
  "operating_parameters": {
    "default_threshold": 0.50,
    "selected_threshold": 0.20,
    "calibration_method": "sigmoid",
    "risk_bands": {
      "low": "< 0.30",
      "medium": "0.30 - 0.55",
      "high": ">= 0.55"
    }
  },
  "features": {
    "count": 27,
    "raw_features": [...],
    "protected_attributes_excluded": ["Gender", "Age", "MaritalStatus", "Over18"]
  },
  "test_metrics_operating": {
    "accuracy": 0.787,
    "precision": 0.404,
    "recall": 0.639,
    "f1": 0.495,
    "roc_auc": 0.812,
    "pr_auc": 0.577,
    "brier_score": 0.1024
  }
}
```

---

## 4. Backend Deployment Lifecycle

1. **Artifact Verification**:
   - The backend service verifies SHA-256 integrity and checks that `features.raw_features` matches the tenant's HRIS schema.
2. **Inference Execution**:
   - The backend loads `attrition_v1.0.0.joblib` via `joblib.load()`.
   - Incoming employee rows pass directly to `pipeline.predict_proba(df)[:, 1]`.
3. **Risk Score & Band Discretization**:
   - Output probability $p \in [0.0, 1.0]$ is categorized into standardized bands:
     - **Low Risk**: $p < 0.30$
     - **Moderate Risk**: $0.30 \le p < 0.55$
     - **High Risk**: $p \ge 0.55$

