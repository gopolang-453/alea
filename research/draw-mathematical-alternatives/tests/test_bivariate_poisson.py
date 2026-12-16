"""
Mathematical verification tests for Candidate A (Bivariate Poisson)
and Candidate B (Diagonal-inflated Bivariate Poisson).

These tests are independent of the production champion and of any
historical data. They verify the pure probability constructions.
"""

import numpy as np
import pytest

from candidates.bivariate_poisson import (
    BivariatePoisson,
)
from candidates.diagonal_inflated_bp import (
    DiagonalInflatedBP,
)


# ----------------------------------------------------------------------
# Candidate A — Bivariate Poisson
# ----------------------------------------------------------------------

def test_independent_case_reduces_to_product():
    bp = BivariatePoisson(1.4, 1.1, lambda_c=0.0, max_goals=10)
    # P(X=1,Y=0) should equal Pois(1.4;1)*Pois(1.1;0)
    from scipy.stats import poisson
    expected = poisson.pmf(1, 1.4) * poisson.pmf(0, 1.1)
    assert abs(bp.pmf(1, 0) - expected) < 1e-12


def test_marginal_expectations():
    bp = BivariatePoisson(1.7, 1.2, lambda_c=0.3)
    eh, ea = bp.expected_goals()
    assert abs(eh - 1.7) < 1e-12
    assert abs(ea - 1.2) < 1e-12


def test_covariance_equals_shared_rate():
    bp = BivariatePoisson(1.5, 1.3, lambda_c=0.25)
    assert abs(bp.covariance() - 0.25) < 1e-12


def test_lambda_c_upper_bound_enforced():
    with pytest.raises(ValueError):
        BivariatePoisson(1.0, 0.8, lambda_c=0.9)


def test_non_negative_probabilities():
    bp = BivariatePoisson(1.6, 1.1, lambda_c=0.2, max_goals=8)
    mat, _ = bp.score_matrix()
    assert np.all(mat >= -1e-15)


def test_normalisation_within_grid_plus_tail():
    bp = BivariatePoisson(1.4, 1.2, lambda_c=0.15, max_goals=12)
    mat, tail = bp.score_matrix()
    total = mat.sum() + tail
    assert abs(total - 1.0) < 1e-6


def test_zero_shared_component_matches_independent():
    bp0 = BivariatePoisson(1.3, 1.0, lambda_c=0.0, max_goals=8)
    mat0, _ = bp0.score_matrix()
    # independent product matrix
    from scipy.stats import poisson
    indep = np.outer(
        poisson.pmf(np.arange(9), 1.3),
        poisson.pmf(np.arange(9), 1.0),
    )
    assert np.allclose(mat0, indep, atol=1e-10)


def test_outcome_probs_sum_close_to_one_minus_tail():
    bp = BivariatePoisson(1.8, 1.0, lambda_c=0.1, max_goals=10)
    out = bp.outcome_probs()
    assert abs(out["sum_1x2"] + out["residual"] - 1.0) < 1e-6
    assert out["home"] >= 0 and out["draw"] >= 0 and out["away"] >= 0


def test_positive_shared_raises_draw_relative_to_independent():
    """Sanity check: positive covariance should increase P(draw) for typical rates."""
    indep = BivariatePoisson(1.3, 1.2, lambda_c=0.0, max_goals=12)
    dep = BivariatePoisson(1.3, 1.2, lambda_c=0.25, max_goals=12)
    assert dep.outcome_probs()["draw"] > indep.outcome_probs()["draw"]


# ----------------------------------------------------------------------
# Candidate B — Diagonal-inflated Bivariate Poisson
# ----------------------------------------------------------------------

def test_zero_inflation_reduces_to_base_bp():
    dibp = DiagonalInflatedBP(1.4, 1.1, lambda_c=0.15, p=0.0, max_goals=8)
    bp = BivariatePoisson(1.4, 1.1, lambda_c=0.15, max_goals=8)
    for x in range(6):
        for y in range(6):
            assert abs(dibp.pmf(x, y) - bp.pmf(x, y)) < 1e-12


def test_inflation_parameter_bounds():
    with pytest.raises(ValueError):
        DiagonalInflatedBP(1.2, 1.0, p=-0.01)
    with pytest.raises(ValueError):
        DiagonalInflatedBP(1.2, 1.0, p=1.01)


def test_diagonal_inflation_increases_draw_mass():
    base = DiagonalInflatedBP(1.3, 1.2, lambda_c=0.1, p=0.0, max_goals=10)
    inflated = DiagonalInflatedBP(1.3, 1.2, lambda_c=0.1, p=0.2, max_goals=10)
    assert inflated.outcome_probs()["draw"] > base.outcome_probs()["draw"]


def test_probabilities_non_negative_after_inflation():
    dibp = DiagonalInflatedBP(1.5, 1.1, lambda_c=0.2, p=0.3, max_goals=8)
    mat, _ = dibp.score_matrix()
    assert np.all(mat >= -1e-15)


def test_mixture_normalisation():
    dibp = DiagonalInflatedBP(1.4, 1.2, lambda_c=0.1, p=0.15, max_goals=10)
    mat, residual = dibp.score_matrix()
    # residual can be slightly negative or positive because of truncation;
    # the important property is that the reported residual is consistent.
    total = mat.sum() + residual
    assert abs(total - 1.0) < 1e-5


def test_outcome_consistency():
    dibp = DiagonalInflatedBP(1.6, 1.0, lambda_c=0.05, p=0.1, max_goals=9)
    out = dibp.outcome_probs()
    mat, _ = dibp.score_matrix()
    assert abs(out["home"] - np.tril(mat, -1).sum()) < 1e-12
    assert abs(out["draw"] - np.trace(mat)) < 1e-12
    assert abs(out["away"] - np.triu(mat, 1).sum()) < 1e-12


def test_diagonal_inflated_exact_expected_goals_include_diagonal_component():
    q = np.array([0.0, 0.25, 0.75])
    model = DiagonalInflatedBP(
        1.8, 1.2, lambda_c=0.2, p=0.4, max_goals=2, diagonal_dist=q
    )
    q_mean = 0.25 * 1 + 0.75 * 2
    expected_h = 0.6 * 1.8 + 0.4 * q_mean
    expected_a = 0.6 * 1.2 + 0.4 * q_mean
    eh, ea = model.expected_goals()
    assert eh == pytest.approx(expected_h)
    assert ea == pytest.approx(expected_a)


def test_diagonal_inflated_expected_goals_match_large_grid_moments():
    model = DiagonalInflatedBP(1.6, 1.1, lambda_c=0.15, p=0.2, max_goals=25)
    exact = model.expected_goals()
    truncated = model.expected_goals_from_matrix()
    assert truncated[0] == pytest.approx(exact[0], abs=1e-8)
    assert truncated[1] == pytest.approx(exact[1], abs=1e-8)


def test_diagonal_distribution_rejects_non_finite_values():
    with pytest.raises(ValueError):
        DiagonalInflatedBP(1.2, 1.0, p=0.2, max_goals=2,
                           diagonal_dist=np.array([0.5, np.nan, 0.5]))


def test_bivariate_poisson_rejects_non_finite_rates():
    with pytest.raises(ValueError):
        BivariatePoisson(float("nan"), 1.0)
    with pytest.raises(ValueError):
        BivariatePoisson(1.0, float("inf"))


def test_bivariate_poisson_rejects_invalid_grid_size():
    with pytest.raises(ValueError):
        BivariatePoisson(1.0, 1.0, max_goals=-1)


def test_diagonal_inflated_covariance_matches_mixture_moments():
    q = np.array([0.1, 0.2, 0.7])
    model = DiagonalInflatedBP(
        1.7, 1.1, lambda_c=0.25, p=0.3, max_goals=2, diagonal_dist=q
    )
    mean_h, mean_a = model.expected_goals()
    base_cross = 1.7 * 1.1 + 0.25
    q_second = float(np.dot(np.arange(3) ** 2, q))
    expected = 0.7 * base_cross + 0.3 * q_second - mean_h * mean_a
    assert model.covariance() == pytest.approx(expected)
