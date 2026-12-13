"""
Candidate B — Diagonal-inflated Bivariate Poisson

Research only. Does not touch the frozen champion.

Mixture construction:

    P_B(x, y) = (1 - p) * P_A(x, y) + p * Q(x, y)

where:
    P_A is a BivariatePoisson (Candidate A),
    Q is a distribution supported only on the diagonal (x = y),
    p ∈ [0, 1] is the inflation weight.

Default Q is the conditional distribution of the bivariate Poisson
restricted to the diagonal and renormalised. Alternative diagonal
distributions can be supplied.
"""

from __future__ import annotations

import numpy as np
from typing import Tuple, Optional, Callable
from .bivariate_poisson import BivariatePoisson


def _conditional_diagonal(bp: BivariatePoisson, max_goals: int) -> np.ndarray:
    """
    Q(k) proportional to P_A(k, k) for k = 0..max_goals, then renormalised.
    Returns a vector of length max_goals+1 that sums to 1 (or near 1 if
    the underlying BP has non-negligible tail).
    """
    diag = np.array([bp.pmf(k, k) for k in range(max_goals + 1)], dtype=float)
    s = diag.sum()
    if s <= 0:
        # degenerate fallback: put mass on 0-0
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
            q = np.asarray(diagonal_dist, dtype=float)
            if q.ndim != 1 or len(q) != max_goals + 1:
                raise ValueError("diagonal_dist must be a vector of length max_goals+1")
            s = q.sum()
            if s <= 0:
                raise ValueError("diagonal_dist must have positive mass")
            self.q = q / s

    # ------------------------------------------------------------------
    # Probability mass function
    # ------------------------------------------------------------------

    def pmf(self, x: int, y: int) -> float:
        if x < 0 or y < 0:
            return 0.0
        base = self.bp.pmf(x, y)
        if x == y and x <= self.max_goals:
            extra = self.q[x]
        else:
            extra = 0.0
        return (1.0 - self.p) * base + self.p * extra

    def score_matrix(self) -> Tuple[np.ndarray, float]:
        """
        Return (matrix, residual_mass).

        residual_mass accounts for probability outside the 0..max_goals grid
        coming from the base bivariate Poisson (the diagonal component Q is
        fully contained inside the grid by construction).
        """
        n = self.max_goals + 1
        mat = np.zeros((n, n), dtype=float)
        for x in range(n):
            for y in range(n):
                mat[x, y] = self.pmf(x, y)

        # The mixture can put slightly more than 1 on the grid if the base
        # BP has tail; we report the shortfall/excess honestly.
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
        """
        Marginal expected goals are *not* exactly lambda_h / lambda_a
        once diagonal inflation is applied, because Q can shift mass.
        We return the base BP expectations for reference; callers that
        need exact inflated margins should compute them from the matrix.
        """
        return self.bp.expected_goals()

    def __repr__(self) -> str:
        return (
            f"DiagonalInflatedBP(lambda_h={self.bp.lambda_h:.4f}, "
            f"lambda_a={self.bp.lambda_a:.4f}, lambda_c={self.bp.lambda_c:.4f}, "
            f"p={self.p:.4f}, max_goals={self.max_goals})"
        )
