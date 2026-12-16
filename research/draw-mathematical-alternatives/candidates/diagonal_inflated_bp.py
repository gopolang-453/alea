"""
Candidate B — Diagonal-inflated Bivariate Poisson

Research only. Does not touch the frozen champion.

Mixture:
    P_B(x, y) = (1 - p) * P_A(x, y) + p * Q(x, y)

Q is supported only on the diagonal. Default Q is the conditional
distribution of the base bivariate Poisson on the diagonal, renormalised
over the finite grid 0..max_goals.

Important consequences of the mixture:
- Marginal expected goals are changed by the diagonal mixture. `expected_goals()`
  returns the exact infinite-support mixture expectations; `expected_goals_from_matrix()`
  returns truncated-grid expectations.
- Residual mass comes only from the (1-p) * base component; Q is fully
  inside the grid by construction.
"""

from __future__ import annotations

import numpy as np
from typing import Tuple, Optional
from .bivariate_poisson import BivariatePoisson


def _conditional_diagonal(bp: BivariatePoisson, max_goals: int) -> np.ndarray:
    """Q(k) ∝ P_A(k,k) for k=0..max_goals, renormalised to sum to 1."""
    diag = np.array([bp.pmf(k, k) for k in range(max_goals + 1)], dtype=float)
    s = diag.sum()
    if s <= 1e-15:
        q = np.zeros(max_goals + 1)
        q[0] = 1.0
        return q
    return diag / s


class DiagonalInflatedBP:
    """Diagonal-inflated version of the bivariate Poisson."""

    def __init__(
        self,
        lambda_h: float,
        lambda_a: float,
        lambda_c: float = 0.0,
        p: float = 0.0,
        max_goals: int = 15,
        diagonal_dist: Optional[np.ndarray] = None,
    ):
        if not (0.0 <= p <= 1.0):
            raise ValueError(f"inflation parameter p must be in [0,1], got {p}")

        self.bp = BivariatePoisson(lambda_h, lambda_a, lambda_c, max_goals=max_goals)
        self.p = float(p)
        self.max_goals = int(max_goals)

        if diagonal_dist is None:
            self.q = _conditional_diagonal(self.bp, max_goals)
        else:
            q = np.asarray(diagonal_dist, dtype=float).copy()
            if q.ndim != 1 or len(q) != max_goals + 1:
                raise ValueError("diagonal_dist must be length max_goals+1")
            if not np.all(np.isfinite(q)):
                raise ValueError("diagonal_dist must contain only finite values")
            if np.any(q < -1e-15):
                raise ValueError("diagonal_dist contains negative entries")
            q = np.maximum(q, 0.0)
            s = q.sum()
            if s <= 1e-15:
                raise ValueError("diagonal_dist must have positive total mass")
            self.q = q / s

    def pmf(self, x: int, y: int) -> float:
        if x < 0 or y < 0:
            return 0.0
        base = self.bp.pmf(x, y)
        extra = self.q[x] if (x == y and 0 <= x <= self.max_goals) else 0.0
        return (1.0 - self.p) * base + self.p * extra

    def score_matrix(self) -> Tuple[np.ndarray, float]:
        """
        Returns (matrix, residual).

        residual = 1 - sum(matrix).
        Because Q lives entirely inside the grid, residual originates only
        from the truncated base bivariate Poisson scaled by (1-p).
        """
        n = self.max_goals + 1
        mat = np.zeros((n, n), dtype=float)
        for x in range(n):
            for y in range(n):
                mat[x, y] = self.pmf(x, y)
        total = float(mat.sum())
        residual = 1.0 - total
        return mat, residual

    def outcome_probs(self) -> dict:
        mat, residual = self.score_matrix()
        home = float(np.tril(mat, -1).sum())
        draw = float(np.trace(mat))
        away = float(np.triu(mat, 1).sum())
        return {
            "home": home,
            "draw": draw,
            "away": away,
            "residual": residual,
            "sum_1x2": home + draw + away,
        }

    def expected_goals(self) -> Tuple[float, float]:
        """Exact infinite-support expectations of the mixture distribution.

        The base component retains its Poisson marginal means. The diagonal
        component Q has equal home and away scores with distribution self.q.
        Since Q is normalised and supported on 0..max_goals, its mean is
        sum(k * q[k]) for both teams.
        """
        base_h, base_a = self.bp.expected_goals()
        diagonal_mean = float(np.dot(np.arange(self.max_goals + 1), self.q))
        return (
            (1.0 - self.p) * base_h + self.p * diagonal_mean,
            (1.0 - self.p) * base_a + self.p * diagonal_mean,
        )

    def covariance(self) -> float:
        """Exact covariance of the full mixture distribution."""
        base_h, base_a = self.bp.expected_goals()
        mean_h, mean_a = self.expected_goals()
        base_cross_moment = base_h * base_a + self.bp.covariance()
        diagonal_second_moment = float(
            np.dot(np.arange(self.max_goals + 1, dtype=float) ** 2, self.q)
        )
        cross_moment = (1.0 - self.p) * base_cross_moment + self.p * diagonal_second_moment
        return cross_moment - mean_h * mean_a

    def expected_goals_from_matrix(self) -> Tuple[float, float]:
        """Actual truncated marginal expectations after diagonal inflation."""
        mat, _ = self.score_matrix()
        xs = np.arange(self.max_goals + 1)
        eh = float(np.sum(mat.sum(axis=1) * xs))
        ea = float(np.sum(mat.sum(axis=0) * xs))
        return eh, ea

    def __repr__(self) -> str:
        return (
            f"DiagonalInflatedBP(lambda_h={self.bp.lambda_h:.4f}, "
            f"lambda_a={self.bp.lambda_a:.4f}, lambda_c={self.bp.lambda_c:.4f}, "
            f"p={self.p:.4f}, max_goals={self.max_goals})"
        )
