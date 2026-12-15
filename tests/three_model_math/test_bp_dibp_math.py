"""Mathematical unit tests for Bivariate Poisson and Diagonal-inflated BP.

Run: python -m pytest tests/three_model_math/test_bp_dibp_math.py -v
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from experiments.three_model_math.bivariate_poisson import (
    bp_joint_pmf,
    bp_score_matrix,
    matrix_to_1x2,
    fit_gamma,
    predict_bp,
)
from experiments.three_model_math.diagonal_inflated_bp import (
    dibp_score_matrix,
    diagonal_q,
    fit_delta,
    predict_dibp,
)


def test_bp_pmf_nonnegative_and_sums_near_one():
    mat = bp_score_matrix(1.4, 1.1, 0.2, max_goals=12)
    assert (mat >= 0).all()
    s = mat.sum()
    assert 0.95 < s <= 1.0 + 1e-9


def test_bp_independence_when_gamma_zero():
    lam, mu = 1.5, 1.2
    mat = bp_score_matrix(lam, mu, 0.0, max_goals=10)
    expected = math.exp(-(lam + mu))
    assert abs(mat[0, 0] - expected) < 1e-9


def test_bp_hand_calculation_small():
    p00 = bp_joint_pmf(0, 0, 1.0, 1.0, 0.5)
    assert abs(p00 - math.exp(-2.5)) < 1e-12


def test_1x2_sums_to_matrix_total():
    mat = bp_score_matrix(1.3, 1.0, 0.15, max_goals=10)
    ph, pd, pa = matrix_to_1x2(mat)
    assert abs(ph + pd + pa - mat.sum()) < 1e-12


def test_gamma_clipping():
    mat = bp_score_matrix(1.0, 0.8, 5.0, max_goals=8)
    assert (mat >= 0).all()
    pred = predict_bp(1.0, 0.8, 5.0)
    assert pred["gamma"] == pytest.approx(0.8)


def test_fit_gamma_returns_in_bounds():
    rng = np.random.default_rng(42)
    lams = rng.uniform(0.8, 2.0, 50)
    mus = rng.uniform(0.7, 1.8, 50)
    hs = rng.poisson(lams)
    as_ = rng.poisson(mus)
    g = fit_gamma(lams, mus, hs, as_, max_goals=10)
    assert 0.0 <= g <= float(np.min(np.minimum(lams, mus)))


def test_dibp_delta_zero_equals_bp():
    mat_bp = bp_score_matrix(1.4, 1.1, 0.2, max_goals=10)
    mat_c = dibp_score_matrix(1.4, 1.1, 0.2, 0.0, max_goals=10)
    assert np.allclose(mat_bp, mat_c)


def test_dibp_delta_one_is_diagonal_only():
    mat = dibp_score_matrix(1.5, 1.2, 0.1, 1.0, max_goals=8)
    off = mat.copy()
    np.fill_diagonal(off, 0.0)
    assert off.sum() < 1e-12
    assert abs(mat.sum() - 1.0) < 1e-9


def test_dibp_q_normalized():
    q = diagonal_q(10, 1.3)
    assert abs(q.sum() - 1.0) < 1e-12
    assert (q >= 0).all()


def test_predict_bp_keys():
    out = predict_bp(1.4, 1.1, 0.15)
    for key in ("p_home", "p_draw", "p_away", "gamma", "top_scorelines", "tail_mass"):
        assert key in out
    assert abs(out["p_home"] + out["p_draw"] + out["p_away"] - out["score_matrix_sum"]) < 1e-9


def test_predict_dibp_keys():
    out = predict_dibp(1.4, 1.1, 0.15, 0.1)
    for key in ("p_home", "p_draw", "p_away", "delta", "gamma"):
        assert key in out
    assert 0 <= out["delta"] <= 1


def test_no_negative_probabilities():
    for g in (0.0, 0.1, 0.5):
        for d in (0.0, 0.2, 0.8):
            mat = dibp_score_matrix(1.6, 1.3, g, d, max_goals=12)
            assert (mat >= -1e-15).all()


def test_bp_zero_latent_rate_is_exact_not_epsilon_approximated():
    # alpha=0 forces H=Z; only k=H contributes.
    expected = math.exp(-1.5) * 0.5
    assert bp_joint_pmf(1, 2, 0.0, 1.0, 0.5) == pytest.approx(expected, abs=1e-14)
    assert bp_joint_pmf(2, 1, 0.0, 1.0, 0.5) == 0.0


def test_prediction_expected_goals_are_not_truncated_grid_moments():
    out = predict_bp(1.4, 1.1, 0.2, max_goals=8)
    assert out["expected_home_goals"] == pytest.approx(1.4)
    assert out["expected_away_goals"] == pytest.approx(1.1)


def test_dibp_expected_goals_use_exact_truncated_diagonal_mixture_mean():
    lam, mu, delta, cap = 1.4, 1.1, 0.2, 8
    q = diagonal_q(cap, (lam + mu) / 2.0)
    q_mean = float(np.dot(np.arange(cap + 1), q))
    out = predict_dibp(lam, mu, 0.2, delta, max_goals=cap)
    assert out["expected_home_goals"] == pytest.approx((1-delta)*lam + delta*q_mean)
    assert out["expected_away_goals"] == pytest.approx((1-delta)*mu + delta*q_mean)
