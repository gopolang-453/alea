"""Model C — Diagonal-inflated Bivariate Poisson for ALEA three-model research.

Builds on Model B. Research-only; does not touch the frozen champion.
"""
from __future__ import annotations

import math
from typing import Dict, Sequence

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import gammaln

from experiments.three_model_math.bivariate_poisson import (
    MAX_GOALS_DEFAULT,
    bp_score_matrix,
    matrix_to_1x2,
    expected_goals_from_matrix,
    top_scorelines,
)


def _poisson_pmf(k: int, mean: float) -> float:
    if k < 0 or mean < 0:
        return 0.0
    if mean == 0:
        return 1.0 if k == 0 else 0.0
    return math.exp(-mean + k * math.log(mean) - gammaln(k + 1))


def diagonal_q(max_goals: int, mean: float) -> np.ndarray:
    """Normalized discrete distribution over equal scores 0..max_goals (truncated Poisson)."""
    raw = np.array([_poisson_pmf(k, mean) for k in range(max_goals + 1)], dtype=float)
    s = raw.sum()
    if s <= 0:
        raw = np.ones(max_goals + 1) / (max_goals + 1)
    else:
        raw = raw / s
    return raw


def dibp_score_matrix(
    lam: float,
    mu: float,
    gamma: float,
    delta: float,
    max_goals: int = MAX_GOALS_DEFAULT,
) -> np.ndarray:
    """Mixture: (1-delta)*BP + delta*q on the diagonal."""
    delta = float(np.clip(delta, 0.0, 1.0))
    bp = bp_score_matrix(lam, mu, gamma, max_goals=max_goals)
    q = diagonal_q(max_goals, mean=(lam + mu) / 2.0)
    mat = (1.0 - delta) * bp
    for k in range(max_goals + 1):
        mat[k, k] += delta * q[k]
    return mat


def fit_delta(
    lams: Sequence[float],
    mus: Sequence[float],
    hs: Sequence[int],
    as_: Sequence[int],
    gamma: float,
    max_goals: int = MAX_GOALS_DEFAULT,
) -> float:
    """MLE of global delta given fixed gamma and (lam, mu)."""
    lams = np.asarray(lams, dtype=float)
    mus = np.asarray(mus, dtype=float)
    hs = np.asarray(hs, dtype=int)
    as_ = np.asarray(as_, dtype=int)

    def nll(d: float) -> float:
        d = float(np.clip(d, 0.0, 1.0))
        ll = 0.0
        for i in range(len(hs)):
            mat = dibp_score_matrix(lams[i], mus[i], gamma, d, max_goals=max_goals)
            h, a = int(hs[i]), int(as_[i])
            if h <= max_goals and a <= max_goals:
                p = mat[h, a]
            else:
                p = 1e-300
            ll += math.log(max(p, 1e-300))
        return -ll

    res = minimize_scalar(nll, bounds=(0.0, 1.0), method="bounded", options={"xatol": 1e-6})
    return float(res.x)


def predict_dibp(
    lam: float,
    mu: float,
    gamma: float,
    delta: float,
    max_goals: int = MAX_GOALS_DEFAULT,
) -> Dict:
    mat = dibp_score_matrix(lam, mu, gamma, delta, max_goals=max_goals)
    p_h, p_d, p_a = matrix_to_1x2(mat)
    # q is a normalized truncated-Poisson distribution on 0..max_goals.
    # Use its exact finite-support mean plus the BP component's exact means;
    # matrix moments would be biased downward by the omitted BP tail.
    q = diagonal_q(max_goals, mean=(lam + mu) / 2.0)
    q_mean = float(np.dot(np.arange(max_goals + 1), q))
    eh = (1.0 - delta) * float(lam) + delta * q_mean
    ea = (1.0 - delta) * float(mu) + delta * q_mean
    tail = max(0.0, 1.0 - float(mat.sum()))
    return {
        "model_id": "diagonal_inflated_bp",
        "model_version": "research-dibp-v0.1",
        "p_home": p_h,
        "p_draw": p_d,
        "p_away": p_a,
        "lambda_home": float(lam),
        "lambda_away": float(mu),
        "gamma": float(np.clip(gamma, 0.0, min(lam, mu))),
        "delta": float(np.clip(delta, 0.0, 1.0)),
        "expected_home_goals": eh,
        "expected_away_goals": ea,
        "score_matrix_sum": float(mat.sum()),
        "tail_mass": tail,
        "top_scorelines": top_scorelines(mat),
        "max_goals": max_goals,
        "note": "reported expected goals are mixture means, not original lam/mu",
    }


__all__ = [
    "dibp_score_matrix",
    "fit_delta",
    "predict_dibp",
    "diagonal_q",
]
