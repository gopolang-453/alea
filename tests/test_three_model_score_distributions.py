import numpy as np
import pytest
from scipy.stats import poisson

from experiments.three_model_tournament.score_distributions import (
    bivariate_poisson_pmf, bivariate_poisson_grid, diagonal_inflated_grid,
    forecast_bivariate_poisson, forecast_diagonal_inflated,
    fit_shared_gamma, fit_diagonal_inflated,
)


def test_bp_independence_reduces_to_product_poisson():
    assert bivariate_poisson_pmf(2, 1, 1.2, 0.8, 0.0) == pytest.approx(
        poisson.pmf(2, 1.2) * poisson.pmf(1, 0.8))


def test_bp_known_zero_zero_probability():
    assert bivariate_poisson_pmf(0, 0, 1.0, 2.0, 0.5) == pytest.approx(np.exp(-3.5))


def test_bp_grid_has_correct_marginal_means_and_covariance():
    g = 0.3
    grid = bivariate_poisson_grid(1.4, 1.1, g, 30)
    h, a = np.indices(grid.shape)
    mass = grid.sum()
    assert mass == pytest.approx(1.0, abs=1e-10)
    assert (grid*h).sum() == pytest.approx(1.4, abs=1e-9)
    assert (grid*a).sum() == pytest.approx(1.1, abs=1e-9)
    assert (grid*h*a).sum() - (grid*h).sum()*(grid*a).sum() == pytest.approx(g, abs=1e-8)


def test_bp_rejects_invalid_gamma():
    with pytest.raises(ValueError):
        bivariate_poisson_grid(1.0, 0.5, 0.6)


def test_diagonal_mixture_is_normalized_and_reports_changed_marginals():
    delta, theta = 0.2, 1.7
    grid = diagonal_inflated_grid(1.4, 1.1, 0.2, delta, theta, 35)
    h, a = np.indices(grid.shape)
    assert grid.sum() == pytest.approx(1.0, abs=1e-10)
    assert (grid*h).sum() == pytest.approx((1-delta)*1.4+delta*theta, abs=1e-8)
    assert (grid*a).sum() == pytest.approx((1-delta)*1.1+delta*theta, abs=1e-8)


def test_diagonal_inflation_increases_draw_mass_for_reasonable_parameters():
    base = bivariate_poisson_grid(1.4, 1.1, 0.15, 25)
    inflated = diagonal_inflated_grid(1.4, 1.1, 0.15, 0.2, 1.2, 25)
    assert np.trace(inflated) > np.trace(base)


def test_forecasts_are_not_renormalized_and_have_small_tail_bound():
    for forecast in (
        forecast_bivariate_poisson(1.5, 1.1, 0.2),
        forecast_diagonal_inflated(1.5, 1.1, 0.2, 0.15, 1.2),
    ):
        assert forecast.probability_sum <= 1.0 + 1e-12
        assert forecast.probability_sum + forecast.omitted_mass_bound >= 1.0 - 1e-9
        assert forecast.omitted_mass_bound <= 1e-10
        assert np.all(forecast.score_matrix >= 0)


def test_fitting_functions_return_constrained_parameters():
    mh = [1.4, 1.2, 1.8, 0.9, 1.5, 1.1]
    ma = [1.0, 1.3, 0.8, 1.1, 1.4, 1.0]
    hg = [2, 1, 3, 0, 1, 2]
    ag = [1, 1, 0, 0, 2, 1]
    b = fit_shared_gamma(mh, ma, hg, ag)
    c = fit_diagonal_inflated(mh, ma, hg, ag)
    assert 0 <= b["gamma"] <= min(min(mh), min(ma))
    assert 0 <= c["gamma"] <= min(min(mh), min(ma))
    assert 0 <= c["delta"] <= 0.95
    assert c["diagonal_rate"] >= 0
