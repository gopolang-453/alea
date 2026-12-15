"""Experimental score-distribution challengers for ALEA.

These models condition on champion-supplied pre-match marginal goal means.
They do NOT refit team attack/defence strengths and are not independent
team-strength models. Production champion code is never imported or mutated.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import exp, factorial
from typing import Iterable

import numpy as np
from scipy.optimize import minimize
from scipy.special import gammaln
from scipy.stats import poisson


@dataclass(frozen=True)
class DistributionForecast:
    p_home: float
    p_draw: float
    p_away: float
    expected_home_goals: float
    expected_away_goals: float
    score_matrix: np.ndarray
    max_goals: int
    omitted_mass_bound: float
    top_scorelines: tuple[tuple[int, int, float], ...]

    @property
    def probability_sum(self) -> float:
        return self.p_home + self.p_draw + self.p_away


def _validate_rates(alpha: float, beta: float, gamma: float) -> None:
    vals = (alpha, beta, gamma)
    if not all(np.isfinite(v) and v >= 0 for v in vals):
        raise ValueError("Latent Poisson rates must be finite and non-negative.")


def bivariate_poisson_pmf(home: int, away: int, alpha: float,
                          beta: float, gamma: float) -> float:
    """P(H=home,A=away), H=X+Z, A=Y+Z for independent Poisson X,Y,Z."""
    _validate_rates(alpha, beta, gamma)
    if isinstance(home, bool) or isinstance(away, bool) or home < 0 or away < 0:
        raise ValueError("Goal counts must be non-negative integers.")
    if int(home) != home or int(away) != away:
        raise ValueError("Goal counts must be integers.")
    home, away = int(home), int(away)
    if gamma == 0:
        return float(poisson.pmf(home, alpha) * poisson.pmf(away, beta))
    if alpha == 0 and home > away or beta == 0 and away > home:
        return 0.0
    ks = np.arange(min(home, away) + 1)
    terms = ((home - ks) * np.log(alpha) if alpha > 0 else
             np.where(home - ks == 0, 0.0, -np.inf))
    terms = terms + ((away - ks) * np.log(beta) if beta > 0 else
                     np.where(away - ks == 0, 0.0, -np.inf))
    terms = terms + ks * np.log(gamma)
    terms = terms - gammaln(home - ks + 1) - gammaln(away - ks + 1) - gammaln(ks + 1)
    m = float(np.max(terms))
    if not np.isfinite(m):
        return 0.0
    return float(np.exp(-(alpha + beta + gamma) + m) * np.exp(terms - m).sum())


def bivariate_poisson_grid(mu_home: float, mu_away: float, gamma: float,
                           max_goals: int = 12) -> np.ndarray:
    """Finite score grid; omitted probability is NOT renormalized."""
    if not (np.isfinite(mu_home) and np.isfinite(mu_away) and mu_home >= 0 and mu_away >= 0):
        raise ValueError("Marginal means must be finite and non-negative.")
    if not (0 <= gamma <= min(mu_home, mu_away)):
        raise ValueError("gamma must lie in [0, min(mu_home, mu_away)].")
    if max_goals < 0:
        raise ValueError("max_goals must be non-negative.")
    alpha, beta = mu_home - gamma, mu_away - gamma
    return np.array([[bivariate_poisson_pmf(h, a, alpha, beta, gamma)
                      for a in range(max_goals + 1)]
                     for h in range(max_goals + 1)], dtype=float)


def diagonal_inflated_grid(mu_home: float, mu_away: float, gamma: float,
                           delta: float, diagonal_rate: float,
                           max_goals: int = 12) -> np.ndarray:
    """(1-delta)*BP + delta*Poisson(theta) mass placed on equal-score cells.

    The inflation component has E[D]=theta for BOTH teams. Consequently the
    unconditional means are (1-delta)*mu_i + delta*theta, not the original
    champion means. Forecast output reports these mixture means explicitly.
    """
    if not (0 <= delta <= 1):
        raise ValueError("delta must lie in [0, 1].")
    if not (np.isfinite(diagonal_rate) and diagonal_rate >= 0):
        raise ValueError("diagonal_rate must be finite and non-negative.")
    base = bivariate_poisson_grid(mu_home, mu_away, gamma, max_goals)
    out = (1.0 - delta) * base
    for k in range(max_goals + 1):
        out[k, k] += delta * poisson.pmf(k, diagonal_rate)
    return out


def _forecast_from_grid(grid: np.ndarray, expected_home: float,
                        expected_away: float, omitted_bound: float,
                        top_n: int = 5) -> DistributionForecast:
    h, a = np.indices(grid.shape)
    p_home = float(grid[h > a].sum())
    p_draw = float(np.trace(grid))
    p_away = float(grid[h < a].sum())
    flat = np.argsort(grid.ravel())[::-1][:top_n]
    top = tuple((int(i // grid.shape[1]), int(i % grid.shape[1]),
                 float(grid.ravel()[i])) for i in flat)
    return DistributionForecast(p_home, p_draw, p_away, expected_home,
                                expected_away, grid, grid.shape[0] - 1,
                                float(omitted_bound), top)


def _tail_bound(mu_home: float, mu_away: float, delta: float = 0.0,
                diagonal_rate: float = 0.0, max_goals: int = 12) -> float:
    # Union bound for mass outside the square. BP marginals are Poisson;
    # diagonal-inflated marginals are mixtures of the BP marginal and D.
    bp_tail = poisson.sf(max_goals, mu_home) + poisson.sf(max_goals, mu_away)
    if delta == 0:
        return float(min(1.0, bp_tail))
    d_tail = 2.0 * poisson.sf(max_goals, diagonal_rate)
    return float(min(1.0, (1 - delta) * bp_tail + delta * d_tail))


def _adaptive_grid(grid_fn, mu_h: float, mu_a: float, delta: float = 0.0,
                   diagonal_rate: float = 0.0, tolerance: float = 1e-10,
                   max_grid: int = 100):
    for cap in (8, 12, 16, 20, 24, 32, 40, 60, 80, 100):
        grid = grid_fn(cap)
        bound = _tail_bound(mu_h, mu_a, delta, diagonal_rate, cap)
        if bound <= tolerance:
            return grid, bound
    raise RuntimeError(f"Score grid did not reach tail tolerance {tolerance}; "
                       f"last omitted-mass bound={bound:.3g} at cap={max_grid}.")


def forecast_bivariate_poisson(mu_home: float, mu_away: float, gamma: float,
                               tolerance: float = 1e-10) -> DistributionForecast:
    grid, bound = _adaptive_grid(
        lambda cap: bivariate_poisson_grid(mu_home, mu_away, gamma, cap),
        mu_home, mu_away, tolerance=tolerance)
    return _forecast_from_grid(grid, mu_home, mu_away, bound)


def forecast_diagonal_inflated(mu_home: float, mu_away: float, gamma: float,
                               delta: float, diagonal_rate: float,
                               tolerance: float = 1e-10) -> DistributionForecast:
    mix_h = (1 - delta) * mu_home + delta * diagonal_rate
    mix_a = (1 - delta) * mu_away + delta * diagonal_rate
    grid, bound = _adaptive_grid(
        lambda cap: diagonal_inflated_grid(mu_home, mu_away, gamma, delta,
                                           diagonal_rate, cap),
        mu_home, mu_away, delta, diagonal_rate, tolerance)
    return _forecast_from_grid(grid, mix_h, mix_a, bound)


def fit_shared_gamma(mu_home: Iterable[float], mu_away: Iterable[float],
                     home_goals: Iterable[int], away_goals: Iterable[int],
                     weights: Iterable[float] | None = None) -> dict:
    """Weighted conditional MLE for one shared gamma; marginal means are fixed."""
    mh, ma = np.asarray(mu_home, float), np.asarray(mu_away, float)
    hg, ag = np.asarray(home_goals, int), np.asarray(away_goals, int)
    w = np.ones(len(mh)) if weights is None else np.asarray(weights, float)
    if not (len(mh) == len(ma) == len(hg) == len(ag) == len(w)) or len(mh) == 0:
        raise ValueError("All training arrays must have the same non-zero length.")
    if np.any(~np.isfinite(mh)) or np.any(~np.isfinite(ma)) or np.any(mh < 0) or np.any(ma < 0):
        raise ValueError("Training marginal means must be finite and non-negative.")
    if np.any(hg < 0) or np.any(ag < 0) or np.any(w < 0) or not np.any(w > 0):
        raise ValueError("Goals and weights must be non-negative; at least one weight positive.")
    upper = float(np.min(np.minimum(mh, ma)))
    if upper <= 1e-12:
        return {"gamma": 0.0, "n_matches": len(mh), "objective": None}
    def objective(x):
        g = float(x[0])
        ll = 0.0
        for i in range(len(mh)):
            p = bivariate_poisson_pmf(hg[i], ag[i], mh[i]-g, ma[i]-g, g)
            ll += w[i] * np.log(max(p, 1e-300))
        return -ll
    result = minimize(objective, x0=np.array([min(upper * 0.05, 0.05)]),
                      method="L-BFGS-B", bounds=[(0.0, upper)])
    if not result.success and not np.isfinite(result.fun):
        raise RuntimeError(f"gamma fit failed: {result.message}")
    return {"gamma": float(result.x[0]), "n_matches": len(mh),
            "objective": float(result.fun), "optimizer_success": bool(result.success),
            "optimizer_message": str(result.message)}


def fit_diagonal_inflated(mu_home: Iterable[float], mu_away: Iterable[float],
                          home_goals: Iterable[int], away_goals: Iterable[int],
                          weights: Iterable[float] | None = None) -> dict:
    """Weighted conditional MLE for shared gamma, inflation delta and Poisson D rate."""
    mh, ma = np.asarray(mu_home, float), np.asarray(mu_away, float)
    hg, ag = np.asarray(home_goals, int), np.asarray(away_goals, int)
    w = np.ones(len(mh)) if weights is None else np.asarray(weights, float)
    if not (len(mh) == len(ma) == len(hg) == len(ag) == len(w)) or len(mh) == 0:
        raise ValueError("All training arrays must have the same non-zero length.")
    if np.any(~np.isfinite(mh)) or np.any(~np.isfinite(ma)) or np.any(mh < 0) or np.any(ma < 0):
        raise ValueError("Training marginal means must be finite and non-negative.")
    if np.any(hg < 0) or np.any(ag < 0) or np.any(w < 0) or not np.any(w > 0):
        raise ValueError("Goals and weights must be non-negative; at least one weight positive.")
    upper = float(np.min(np.minimum(mh, ma)))
    mean_goal = float(np.average(np.concatenate([hg, ag]), weights=np.concatenate([w, w])))
    def objective(x):
        gamma, delta, theta = map(float, x)
        ll = 0.0
        for i in range(len(mh)):
            bp = bivariate_poisson_pmf(hg[i], ag[i], mh[i]-gamma,
                                       ma[i]-gamma, gamma)
            p = (1-delta) * bp
            if hg[i] == ag[i]:
                p += delta * poisson.pmf(hg[i], theta)
            ll += w[i] * np.log(max(p, 1e-300))
        return -ll
    result = minimize(objective, x0=np.array([min(upper*0.03, 0.03), 0.05,
                                               max(0.05, mean_goal)]),
                      method="L-BFGS-B",
                      bounds=[(0.0, upper), (0.0, 0.95), (0.0, 5.0)])
    if not np.isfinite(result.fun):
        raise RuntimeError(f"diagonal-inflated fit failed: {result.message}")
    return {"gamma": float(result.x[0]), "delta": float(result.x[1]),
            "diagonal_rate": float(result.x[2]), "n_matches": len(mh),
            "objective": float(result.fun), "optimizer_success": bool(result.success),
            "optimizer_message": str(result.message)}
