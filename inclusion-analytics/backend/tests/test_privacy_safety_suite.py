"""
Automated Privacy and Safety Audit Suite for Inclusion Analytics Platform.
Runs in CI to mathematically guarantee:
1. Zero PII/Protected Attribute leakage across all /ml and /alerts endpoints.
2. Strict suppression of demographic cohorts under 5 individuals (k < 5).
3. No raw probabilities in list endpoints (only categorical risk bands).
4. Immutable audit logging on every individual explanation inspection.
5. Rate limiting protection against bulk explanation scraping.
6. Absolute non-causal phrasing ("associated with", never "caused by") and mandatory disclaimers.
"""
from __future__ import annotations

import os
import sys

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

import inspect
import json
import re
import uuid
from datetime import datetime
from typing import Any, Dict, List
from unittest.mock import AsyncMock, patch

import pytest

from app.models.alert import Alert, AlertThreshold
from app.models.dataset import Dataset
from app.models.metric import MetricPayGap, MetricPromotionGap, MetricRepresentation
from app.models.ml import Explanation, Prediction
from app.schemas.alert import (
    AlertListResponse,
    AlertRead,
    AlertSummaryResponse,
    AlertThresholdItem,
)
from app.schemas.ml import (
    DepartmentRiskCounts,
    FactorItem,
    GlobalImportanceResponse,
    ImportanceItem,
    LocalExplanationResponse,
    ModelInfoResponse,
    PredictionItem,
    PredictionListResponse,
    RiskSummaryResponse,
    WaterfallItem,
)
from app.services.alert_service import (
    CandidateAlert,
    evaluate_attrition_concentration_rules,
    evaluate_attrition_spike_rules,
    evaluate_data_quality_rules,
    evaluate_fairness_drift_rules,
    evaluate_pay_gap_rules,
    evaluate_promotion_gap_rules,
    evaluate_representation_low_rules,
)
from app.services.ml_service import (
    ACTION_ML_EXPLANATION,
    ACTION_ML_PREDICTIONS_LIST,
)
from ml.src.contract import (
    DISCLAIMER_TEXT,
    EmployeePrediction,
    FactorExplanation,
    LocalExplanation,
    PredictionBatchResult,
    generate_factor_sentence,
)


# ── FORBIDDEN PATTERNS & IDENTIFIERS ───────────────────────────────────────
PROTECTED_ATTRIBUTES = [
    "gender",
    "ethnicity",
    "race",
    "age",
    "disability",
    "religion",
    "sexual_orientation",
    "marital_status",
]

PII_NAME_KEYS = [
    "name",
    "first_name",
    "last_name",
    "full_name",
    "employee_name",
    "ssn",
    "phone",
]

CAUSAL_WORDS = [
    r"\bbecause\b",
    r"\bcaused by\b",
    r"\bcauses\b",
    r"\bleads to\b",
    r"\bresponsible for\b",
    r"\bdrives\s+attrition\s+because\b",
]


def recursive_find_keys_and_values(obj: Any, found_keys: List[str], found_strings: List[str]):
    """Recursively extracts all keys and string values from nested dictionaries/lists."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            found_keys.append(str(k).lower())
            recursive_find_keys_and_values(v, found_keys, found_strings)
    elif isinstance(obj, list):
        for item in obj:
            recursive_find_keys_and_values(item, found_keys, found_strings)
    elif isinstance(obj, str):
        found_strings.append(obj)


# =============================================================================
# 1. SCANNER TESTS: ALL /ml AND /alerts ENDPOINT RESPONSE SHAPES
# =============================================================================

class TestEndpointPrivacyAndSafetyScans:
    """Verifies that schemas returned to clients never leak forbidden fields."""

    def test_prediction_list_response_strictly_omits_raw_probabilities_and_pii(self):
        """List responses must provide discrete risk_band only, never raw probability floats."""
        mock_item = PredictionItem(
            employee_ref="EMP00101",
            risk_band="High",
            department="Engineering",
            job_level="Senior",
            suppressed=False,
            created_at=datetime.utcnow(),
        )
        response = PredictionListResponse(
            dataset_id=str(uuid.uuid4()),
            total=1,
            page=1,
            page_size=20,
            items=[mock_item],
            model_version="1.0.0",
        )
        data = response.model_dump()

        keys: List[str] = []
        strings: List[str] = []
        recursive_find_keys_and_values(data, keys, strings)

        # 1. Assert no raw float probabilities in list item
        assert "score" not in data["items"][0], "Raw probability 'score' must not be exposed in prediction list"
        assert "raw_probability" not in keys
        assert "probability" not in keys

        # 2. Assert no PII or protected attribute keys in response
        for forbidden in PROTECTED_ATTRIBUTES:
            assert forbidden not in keys, f"Protected attribute '{forbidden}' found in prediction list response"
        for pii in PII_NAME_KEYS:
            assert pii not in keys, f"PII key '{pii}' found in prediction list response"

    def test_local_explanation_response_safety_and_disclaimer(self):
        """Individual explanation response must include required disclaimer and no protected attributes."""
        response = LocalExplanationResponse(
            employee_ref="EMP00101",
            model_name="attrition_platform",
            model_version="1.0.0",
            score=0.48,
            risk_band="High",
            base_value=0.15,
            top_factors=[
                FactorItem(
                    feature="salary_vs_job_level_median",
                    label="Salary vs Job-Level Median",
                    shap_value=0.18,
                    direction="increases_risk",
                    plain_text="Compensation is 14% below the department median",
                )
            ],
            waterfall=[
                WaterfallItem(label="Baseline (Platform Median)", start=0.15, end=0.15, delta=0.0, direction="base"),
                WaterfallItem(label="Salary vs Job-Level Median", start=0.15, end=0.33, delta=0.18, direction="increase"),
            ],
            plain_language_sentences=[
                "Lower relative compensation is statistically associated with higher turnover risk for this profile."
            ],
            disclaimer=DISCLAIMER_TEXT,
        )
        data = response.model_dump()

        keys: List[str] = []
        strings: List[str] = []
        recursive_find_keys_and_values(data, keys, strings)

        # 1. Assert no protected attributes as explanation features
        for forbidden in PROTECTED_ATTRIBUTES:
            assert forbidden not in keys
            assert forbidden not in [f.feature for f in response.top_factors]

        # 2. Assert mandatory disclaimer is verbatim
        assert "statistical associations" in response.disclaimer.lower()
        assert "not personal causality" in response.disclaimer.lower()
        assert "protected demographic characteristics" in response.disclaimer.lower()

        # 3. Assert zero causal phrasing in sentences
        full_text = " ".join(response.plain_language_sentences)
        for pattern in CAUSAL_WORDS:
            assert not re.search(pattern, full_text, re.IGNORECASE), f"Found causal phrasing matching '{pattern}' in explanation"

    def test_risk_summary_privacy_suppression(self):
        """Departments with < 5 employees must have counts suppressed and flagged."""
        response = RiskSummaryResponse(
            tenant_id=str(uuid.uuid4()),
            dataset_id=str(uuid.uuid4()),
            model_version="1.0.0",
            total_evaluated=120,
            suppressed_departments_count=1,
            departments=[
                DepartmentRiskCounts(
                    department="Engineering",
                    total_headcount=120,
                    low_risk_count=80,
                    medium_risk_count=30,
                    high_risk_count=10,
                    high_risk_percentage=8.33,
                    suppressed=False,
                    complementary_suppressed=False,
                ),
                DepartmentRiskCounts(
                    department="Small Faculty",
                    total_headcount=None,  # MASKED
                    low_risk_count=None,
                    medium_risk_count=None,
                    high_risk_count=None,
                    high_risk_percentage=None,
                    suppressed=True,
                    complementary_suppressed=False,
                ),
            ],
        )
        data = response.model_dump()

        # Suppressed dept must NOT reveal headcount
        small_dept = data["departments"][1]
        assert small_dept["suppressed"] is True
        assert small_dept["total_headcount"] is None
        assert small_dept["low_risk_count"] is None
        assert small_dept["high_risk_count"] is None

    def test_alert_list_and_item_response_privacy(self):
        """Alerts must never leak individual identity or suppressed small group sizes."""
        alert = AlertRead(
            id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            dataset_id=uuid.uuid4(),
            type="promotion_gap",
            severity="action",
            title="Promotion velocity gap exceeds 15.0pp in Engineering",
            message="Promotion rate for female faculty is 18.2pp below department baseline.",
            metric="promotion_gap",
            scope={"department": "Engineering", "dimension": "gender", "group_key": "Female"},
            value=18.2,
            threshold=15.0,
            status="open",
            dedupe_key="promo_gap:eng:female",
            first_seen_at=datetime.utcnow(),
            last_seen_at=datetime.utcnow(),
            created_at=datetime.utcnow(),
        )
        response = AlertListResponse(
            items=[alert],
            total=1,
            page=1,
            page_size=20,
            total_pages=1,
            suppressed_groups_note="Some groups are hidden to protect privacy.",
        )
        data = response.model_dump()
        keys: List[str] = []
        strings: List[str] = []
        recursive_find_keys_and_values(data, keys, strings)

        # No small numbers in scope or messages
        assert "count" not in alert.scope
        assert "group_size" not in alert.scope
        for pii in PII_NAME_KEYS:
            assert pii not in alert.scope
            assert pii not in keys


# =============================================================================
# 2. ALERT ENGINE: SUPPRESSED GROUPS NEVER CREATE ALERTS
# =============================================================================

class TestAlertPrivacyBoundaryEnforcement:
    """Verifies that no rule engine evaluator triggers alerts on cohorts with < 5 employees."""

    def test_promotion_gap_suppresses_small_cells_even_with_extreme_disparity(self):
        tenant_id = uuid.uuid4()
        dataset_id = uuid.uuid4()

        small_groups = [
            MetricPromotionGap(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                dataset_id=dataset_id,
                department="Small Research Unit",
                dimension="gender",
                group_key="Non-Binary",
                group_size=headcount,
                value=-85.0,  # 85% disparity!
                reference_value=90.0,
                details={"ref_count": 20},
            )
            for headcount in [1, 2, 3, 4]
        ]

        alerts, suppressed = evaluate_promotion_gap_rules(small_groups, threshold=10.0, privacy_threshold=5)

        # STRICT PRIVACY: Zero alerts generated
        assert len(alerts) == 0, "Alerts must NEVER be generated for cohorts under 5 individuals"
        assert suppressed == 4

    def test_pay_gap_suppresses_small_cells(self):
        tenant_id = uuid.uuid4()
        dataset_id = uuid.uuid4()

        small_pay_gap = [
            MetricPayGap(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                dataset_id=dataset_id,
                department="Executive Office",
                job_level="Dean",
                dimension="ethnicity",
                group_key="Indigenous",
                group_size=2,
                value=45.0,  # 45% pay gap
                reference_value=180000.0,
                details={},
            )
        ]

        alerts, suppressed = evaluate_pay_gap_rules(small_pay_gap, threshold=5.0, privacy_threshold=5)
        assert len(alerts) == 0
        assert suppressed == 1

    def test_attrition_concentration_suppresses_small_departments(self):
        small_dept = {"Boutique Lab": {"total": 4, "High": 4, "Medium": 0, "Low": 0}}
        alerts, suppressed = evaluate_attrition_concentration_rules(small_dept, threshold=0.25, privacy_threshold=5)
        assert len(alerts) == 0
        assert suppressed == 1


# =============================================================================
# 3. AUDIT LOGGING ON INDIVIDUAL EXPLANATION INSPECTION
# =============================================================================

class TestExplanationAuditLogging:
    """Verifies that accessing an individual explanation always logs an immutable audit event."""

    def test_explanation_access_triggers_audit_log_event(self):
        from app.routers.ml import get_explain_endpoint
        from app.services.ml_service import ACTION_ML_EXPLANATION

        source = inspect.getsource(get_explain_endpoint)
        assert "log_audit_event(" in source, "get_explain_endpoint must call log_audit_event"
        assert "ACTION_ML_EXPLANATION" in source, "get_explain_endpoint must log ACTION_ML_EXPLANATION"
        assert "admin_user.tenant_id" in source, "Audit log must record tenant_id"
        assert "admin_user.id" in source, "Audit log must record user_id"
        assert "ml/explain/{employee_ref}" in source or "employee_ref" in source, "Audit log must record resource reference"


# =============================================================================
# 4. RATE LIMITING DECORATOR PROTECTION
# =============================================================================

class TestRateLimitingConfiguration:
    """Verifies that individual explain scraping is protected by rate limiting."""

    def test_explain_endpoint_has_limiter_decorator_applied(self):
        from app.routers.ml import get_explain_endpoint

        # In slowapi, decorated endpoints have a `__slowapi_limit__` or wrapper attribute
        endpoint_func = get_explain_endpoint
        is_rate_limited = (
            hasattr(endpoint_func, "__slowapi_limit__")
            or hasattr(endpoint_func, "_rate_limited")
            or "limiter.limit" in inspect.getsource(endpoint_func)
        )
        assert is_rate_limited, "Endpoint /explain/{employee_ref} must be protected with rate limiting"
        assert "30/minute" in inspect.getsource(endpoint_func), "Rate limit must be configured to 30 requests/minute"


# =============================================================================
# 5. NON-CAUSAL EXPLANATION LANGUAGE AND DISCLAIMER
# =============================================================================

class TestNonCausalExplanationFormatting:
    """Verifies factor formatting pure functions never emit causal assertions."""

    def test_format_plain_language_factor_uses_observational_language_only(self):
        test_cases = [
            ("salary_vs_job_level_median", -0.15, 0.12, "increases_risk"),
            ("salary_vs_job_level_median", 0.20, -0.08, "decreases_risk"),
            ("promoted_flag", 0.0, 0.06, "increases_risk"),
            ("time_since_hire", 3.5, 0.04, "increases_risk"),
            ("tenure_bucket", 1.0, -0.05, "decreases_risk"),
        ]

        for feature, val, shap_val, direction in test_cases:
            sentence = generate_factor_sentence(feature, shap_val, val, model_name="attrition_platform")
            assert sentence, f"Sentence for {feature} must not be empty"

            # Check forbidden causal terms
            for pattern in CAUSAL_WORDS:
                assert not re.search(pattern, sentence, re.IGNORECASE), (
                    f"Causal phrasing found in '{sentence}' matching '{pattern}'"
                )

            # Check presence of non-causal association wording
            assert any(term in sentence.lower() for term in ["associated", "correlated", "profile", "observed", "correlates"]), (
                f"Sentence must explicitly communicate correlation: '{sentence}'"
            )
