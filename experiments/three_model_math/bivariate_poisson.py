"""Model B — Bivariate Poisson (shared-component) for ALEA three-model research.

Conditional on pre-match expected goals (lam, mu) supplied by the frozen champion.
Does not modify the champion. Research-only module on research/three-model-math.
"""
from __future__ import annotations

import math
from typing import Dict, List, Sequence, Tuple

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import gammaln

MAX_GOALS_DEFAULT = 15


def _log_fact(n: int) -> float:
    return float(gammaln(n + 1))


def bp_joint_pmf(h: int, a: int, alpha: float, beta: float, gamma: float) -> float:
    """P(H=h, A=a) under shared-component Bivariate Poisson."""
    if isinstance(h, bool) or isinstance(a, bool) or int(h) != h or int(a) != a:
        raise ValueError("goal counts must be non-negative integers")
    if h < 0 or a < 0:
        return 0.0
    rates = (alpha, beta, gamma)
    if not all(math.isfinite(x) and x >= 0 for x in rates):
        raise ValueError("latent rates must be finite and non-negative")
    log_terms = []
    for k in range(min(h, a) + 1):
        x, y, z = h - k, a - k, k
        if (alpha == 0 and x > 0) or (beta == 0 and y > 0) or (gamma == 0 and z > 0):
            continue
        log_term = -(alpha + beta + gamma)
        if x:
            log_term += x * math.log(alpha)
        if y:
            log_term += y * math.log(beta)
        if z:
            log_term += z * math.log(gamma)
        log_term -= _log_fact(x) + _log_fact(y) + _log_fact(z)
        log_terms.append(log_term)
    if not log_terms:
        return 0.0
    peak = max(log_terms)
    return float(math.exp(peak) * sum(math.exp(x - peak) for x in log_terms))


def bp_score_matrix(
    lam: float,
    mu: float,
    gamma: float,
    max_goals: int = MAX_GOALS_DEFAULT,
) -> np.ndarray:
    """(max_goals+1) x (max_goals+1) joint probability matrix.

    alpha = lam - gamma, beta = mu - gamma. gamma clipped to [0, min(lam, mu)].
    Tail mass outside the grid is NOT renormalised.
    """
    g = float(np.clip(gamma, 0.0, min(lam, mu)))
    alpha = max(lam - g, 0.0)
    beta = max(mu - g, 0.0)
    mat = np.zeros((max_goals + 1, max_goals + 1), dtype=float)
    for h in range(max_goals + 1):
        for a in range(max_goals + 1):
            mat[h, a] = bp_joint_pmf(h, a, alpha, beta, g)
    return mat


def matrix_to_1x2(mat: np.ndarray) -> Tuple[float, float, float]:
    """Home / Draw / Away from a finite score matrix (no renormalisation)."""
    p_home = float(np.tril(mat, -1).sum())
    p_draw = float(np.trace(mat))
    p_away = float(np.triu(mat, 1).sum())
    return p_home, p_draw, p_away


def expected_goals_from_matrix(mat: np.ndarray) -> Tuple[float, float]:
    n = mat.shape[0]
    hs = np.arange(n)
    as_ = np.arange(n)
    eh = float((mat * hs[:, None]).sum())
    ea = float((mat * as_[None, :]).sum())
    return eh, ea


def top_scorelines(mat: np.ndarray, k: int = 5) -> List[Dict]:
    flat = []
    for h in range(mat.shape[0]):
        for a in range(mat.shape[1]):
            flat.append({"score": f"{h}-{a}", "p": float(mat[h, a])})
    flat.sort(key=lambda x: -x["p"])
    return flat[:k]


def fit_gamma(
    lams: Sequence[float],
    mus: Sequence[float],
    hs: Sequence[int],
    as_: Sequence[int],
    max_goals: int = MAX_GOALS_DEFAULT,
) -> float:
    """MLE of global gamma given fixed (lam, mu) pairs and observed scores."""
    lams = np.asarray(lams, dtype=float)
    mus = np.asarray(mus, dtype=float)
    hs = np.asarray(hs, dtype=int)
    as_ = np.asarray(as_, dtype=int)

    def nll(g: float) -> float:
        g = float(np.clip(g, 0.0, float(np.min(np.minimum(lams, mus)))))
        ll = 0.0
        for i in range(len(hs)):
            alpha = max(lams[i] - g, 0.0)
            beta = max(mus[i] - g, 0.0)
            p = bp_joint_pmf(int(hs[i]), int(as_[i]), alpha, beta, g)
            ll += math.log(max(p, 1e-300))
        return -ll

    upper = float(np.min(np.minimum(lams, mus)))
    if upper <= 0:
        return 0.0
    res = minimize_scalar(nll, bounds=(0.0, upper), method="bounded", options={"xatol": 1e-6})
    return float(res.x)


def predict_bp(
    lam: float,
    mu: float,
    gamma: float,
    max_goals: int = MAX_GOALS_DEFAULT,
) -> Dict:
    """Full prediction dict for one fixture under Model B."""
    mat = bp_score_matrix(lam, mu, gamma, max_goals=max_goals)
    p_h, p_d, p_a = matrix_to_1x2(mat)
    # The score grid is truncated, but the BP marginal means are exact.
    # Do not report grid-truncated moments as expected goals.
    eh, ea = float(lam), float(mu)
    tail = max(0.0, 1.0 - float(mat.sum()))
    return {
        "model_id": "bivariate_poisson",
        "model_version": "research-bp-v0.1",
        "p_home": p_h,
        "p_draw": p_d,
        "p_away": p_a,
        "lambda_home": float(lam),
        "lambda_away": float(mu),
        "gamma": float(np.clip(gamma, 0.0, min(lam, mu))),
        "expected_home_goals": eh,
        "expected_away_goals": ea,
        "score_matrix_sum": float(mat.sum()),
        "tail_mass": tail,
        "top_scorelines": top_scorelines(mat),
        "max_goals": max_goals,
    }


__all__ = [
    "bp_joint_pmf",
    "bp_score_matrix",
    "matrix_to_1x2",
    "fit_gamma",
    "predict_bp",
    "MAX_GOALS_DEFAULT",
]
