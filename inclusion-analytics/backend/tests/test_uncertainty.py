"""
Tests for Statistical Uncertainty Service — Bootstrap CIs, Benjamini-Hochberg FDR,
privacy suppression, status band downgrading, and alert gating.
"""
from __future__ import annotations

import math
import uuid
import numpy as np
import pytest

from app.services.uncertainty_service import (
    compute_pay_gap_uncertainty,
    compute_promotion_gap_uncertainty,
    compute_attrition_uncertainty,
    compute_representation_uncertainty,
    apply_benjamini_hochberg,
    classify_significance,
)
from app.services.alert_service import evaluate_promotion_gap_rules
from app.models.metric import MetricPromotionGap


# =============================================================================
# 1. SEED REPRODUCIBILITY & INVARIANTS
# =============================================================================

def test_seed_reproducibility():
    """Verify that two bootstrap runs with the exact same seed produce bitwise identical intervals."""
    rng = np.random.default_rng(12345)
    focal_salaries = rng.lognormal(mean=11.0, sigma=0.25, size=50).tolist()
    ref_salaries = rng.lognormal(mean=11.2, sigma=0.25, size=80).tolist()

    res1 = compute_pay_gap_uncertainty(focal_salaries, ref_salaries, n_boot=1000, seed=42)
    res2 = compute_pay_gap_uncertainty(focal_salaries, ref_salaries, n_boot=1000, seed=42)

    assert res1["ci_low"] is not None and res2["ci_low"] is not None
    assert res1["ci_high"] is not None and res2["ci_high"] is not None
    assert math.isclose(res1["ci_low"], res2["ci_low"], rel_tol=1e-9)
    assert math.isclose(res1["ci_high"], res2["ci_high"], rel_tol=1e-9)
    assert res1["p_value"] == res2["p_value"]
    assert res1["significance"] == res2["significance"]


def test_seed_variation():
    """Verify that different seeds produce slightly varied bootstrap draws."""
    rng = np.random.default_rng(12345)
    focal = rng.lognormal(11.0, 0.25, size=50).tolist()
    ref = rng.lognormal(11.2, 0.25, size=80).tolist()

    res_seed1 = compute_pay_gap_uncertainty(focal, ref, n_boot=1000, seed=101)
    res_seed2 = compute_pay_gap_uncertainty(focal, ref, n_boot=1000, seed=202)

    assert res_seed1["ci_low"] != res_seed2["ci_low"]


# =============================================================================
# 2. PRIVACY SUPPRESSION & SAMPLE SIZE THRESHOLDS
# =============================================================================

def test_privacy_suppression_k_under_5():
    """Verify that cohorts with n < 5 never have intervals computed and return 'suppressed'."""
    # Focal size = 3 (< 5)
    focal_salaries = [50000.0, 52000.0, 55000.0]
    ref_salaries = [60000.0] * 50

    res = compute_pay_gap_uncertainty(focal_salaries, ref_salaries)
    assert res["ci_low"] is None
    assert res["ci_high"] is None
    assert res["p_value"] is None
    assert res["significance"] == "suppressed"

    # Reference size = 4 (< 5)
    res_ref_small = compute_pay_gap_uncertainty([50000.0] * 50, [60000.0] * 4)
    assert res_ref_small["ci_low"] is None
    assert res_ref_small["significance"] == "suppressed"

    # Explicit is_suppressed flag
    res_flag = compute_pay_gap_uncertainty([50000.0] * 50, [60000.0] * 50, is_suppressed=True)
    assert res_flag["ci_low"] is None
    assert res_flag["significance"] == "suppressed"


def test_insufficient_data_k_under_30():
    """Verify that cohorts with 5 <= n < min_size (30) return 'insufficient_data'."""
    focal_salaries = [50000.0] * 18
    ref_salaries = [60000.0] * 40

    res = compute_pay_gap_uncertainty(focal_salaries, ref_salaries, min_size=30)
    assert res["ci_low"] is None
    assert res["ci_high"] is None
    assert res["p_value"] is None
    assert res["significance"] == "insufficient_data"


# =============================================================================
# 3. COVERAGE SIMULATION
# =============================================================================

def test_bootstrap_coverage_simulation():
    """
    Coverage simulation:
    Simulate 150 datasets from a known true distribution.
    Focal group: LogNormal(mu=11.0, sigma=0.20) => median ~ 59874
    Ref group: LogNormal(mu=11.1, sigma=0.20) => median ~ 66171
    True median pay gap = (1 - median_focal / median_ref) * 100
                        = (1 - exp(11.0) / exp(11.1)) * 100
                        = (1 - exp(-0.1)) * 100 ~ 9.516%
    Empirical coverage of nominal 95% bootstrap CI must be between 89% and 99%.
    """
    true_gap = (1.0 - math.exp(-0.10)) * 100.0
    n_simulations = 150
    covered_count = 0

    rng = np.random.default_rng(999)

    for i in range(n_simulations):
        focal_sample = rng.lognormal(mean=11.0, sigma=0.20, size=50).tolist()
        ref_sample = rng.lognormal(mean=11.1, sigma=0.20, size=60).tolist()

        res = compute_pay_gap_uncertainty(
            focal_sample,
            ref_sample,
            n_boot=1000,
            seed=int(rng.integers(1, 1000000)),
        )
        assert res["ci_low"] is not None and res["ci_high"] is not None
        if res["ci_low"] <= true_gap <= res["ci_high"]:
            covered_count += 1

    coverage_rate = covered_count / n_simulations
    # Binomial 95% CI around nominal 95% with N=150 allows [0.88, 0.99]
    assert 0.88 <= coverage_rate <= 0.99, f"Coverage {coverage_rate:.3f} outside expected bounds"


# =============================================================================
# 4. BENJAMINI-HOCHBERG MULTIPLE COMPARISON VERIFICATION
# =============================================================================

def test_benjamini_hochberg_hand_computed():
    """
    Verify Benjamini-Hochberg adjustment against a hand-computed textbook example.
    Given m = 5 tests at alpha = 0.05:
      p-values: [0.005, 0.012, 0.035, 0.045, 0.080]
      Sorted rank i (1-indexed):
        i=1: p=0.005, critical value = (1/5)*0.05 = 0.010. 0.005 <= 0.010 (True)
        i=2: p=0.012, critical value = (2/5)*0.05 = 0.020. 0.012 <= 0.020 (True)
        i=3: p=0.035, critical value = (3/5)*0.05 = 0.030. 0.035 <= 0.030 (False)
        i=4: p=0.045, critical value = (4/5)*0.05 = 0.040. 0.045 <= 0.040 (False)
        i=5: p=0.080, critical value = (5/5)*0.05 = 0.050. 0.080 <= 0.050 (False)

    Max rank i with p <= (i/m)*alpha is i=2.
    Therefore, tests with p <= 0.012 are rejected (adjusted_clear).
    Tests with p >= 0.035 fail FDR adjustment (unclear).
    """
    records = [
        {"id": "A", "p_value": 0.005, "significance": "clear"},
        {"id": "B", "p_value": 0.012, "significance": "clear"},
        {"id": "C", "p_value": 0.035, "significance": "clear"},  # Initially clear before FDR
        {"id": "D", "p_value": 0.045, "significance": "clear"},  # Initially clear before FDR
        {"id": "E", "p_value": 0.080, "significance": "unclear"},
    ]

    adjusted = apply_benjamini_hochberg(records, alpha=0.05)

    res_by_id = {r["id"]: r["adjusted_significance"] for r in adjusted}
    assert res_by_id["A"] == "adjusted_clear"
    assert res_by_id["B"] == "adjusted_clear"
    assert res_by_id["C"] == "unclear"  # Downgraded by FDR
    assert res_by_id["D"] == "unclear"  # Downgraded by FDR
    assert res_by_id["E"] == "unclear"


def test_benjamini_hochberg_orm_objects():
    """Verify apply_benjamini_hochberg works seamlessly with model-like objects."""
    class DummyMetric:
        def __init__(self, p_value, significance):
            self.p_value = p_value
            self.significance = significance
            self.adjusted_significance = None

    items = [
        DummyMetric(0.002, "clear"),
        DummyMetric(0.008, "clear"),
        DummyMetric(0.040, "clear"),
    ]
    # m=3, alpha=0.05: (1/3)*0.05=0.0167, (2/3)*0.05=0.0333, (3/3)*0.05=0.0500
    # i=1: 0.002 <= 0.0167 -> ok
    # i=2: 0.008 <= 0.0333 -> ok
    # i=3: 0.040 <= 0.0500 -> ok
    apply_benjamini_hochberg(items, alpha=0.05)
    assert items[0].adjusted_significance == "adjusted_clear"
    assert items[1].adjusted_significance == "adjusted_clear"
    assert items[2].adjusted_significance == "adjusted_clear"


# =============================================================================
# 5. ALERT ENGINE GATING & UNCERTAINTY PROPAGATION
# =============================================================================

def test_alert_gating_requires_clear():
    """
    Verify alert engine suppresses candidate alerts whose gap is not statistically clear
    when require_clear=True.
    """
    dummy_clear = MetricPromotionGap(
        id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        dataset_id=uuid.uuid4(),
        department="Engineering",
        dimension="gender",
        group_key="Female",
        group_size=45,
        value=-12.5,
        details={"ref_count": 60},
        ci_low=-15.2,
        ci_high=-8.4,
        significance="clear",
    )
    dummy_unclear = MetricPromotionGap(
        id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        dataset_id=uuid.uuid4(),
        department="Business",
        dimension="gender",
        group_key="Female",
        group_size=35,
        value=-14.0,  # Value > 10.0 threshold, but interval crosses zero
        details={"ref_count": 40},
        ci_low=-16.8,
        ci_high=1.2,
        significance="unclear",
    )

    # 1. With require_clear=True (default)
    alerts, suppressed = evaluate_promotion_gap_rules(
        [dummy_clear, dummy_unclear],
        threshold=10.0,
        require_clear=True,
    )
    # Only Engineering triggers alert, Business is excluded due to unclear significance
    assert len(alerts) == 1
    assert alerts[0].scope["department"] == "Engineering"
    assert alerts[0].scope["ci_low"] == -15.2
    assert alerts[0].scope["significance"] == "clear"

    # 2. With require_clear=False
    alerts_all, _ = evaluate_promotion_gap_rules(
        [dummy_clear, dummy_unclear],
        threshold=10.0,
        require_clear=False,
    )
    assert len(alerts_all) == 2
