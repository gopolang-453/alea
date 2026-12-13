"""
Candidate A — Bivariate Poisson score model (Karlis–Ntzoufras style)

Research only. Does not touch the frozen champion.

Construction (common-shock / shared component):
    X = U_H + C
    Y = U_A + C

where U_H, U_A, C are independent Poisson random variables.

Parameters:
    lambda_h  : intended marginal E[X]
    lambda_a  : intended marginal E[Y]
    lambda_c  : shared rate (covariance). Must satisfy 0 <= lambda_c <= min(lambda_h, lambda_a)

Private rates are then:
    mu_h = lambda_h - lambda_c
    mu_a = lambda_a - lambda_c

When lambda_c = 0 the model reduces to independent Poisson.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import poisson
from typing import Tuple, Optional


class BivariatePoisson:
    """Bivariate Poisson via independent private + shared Poisson components."""

    def __init__(
        self,
        lambda_h: float,
        lambda_a: float,
        lambda_c: float = 0.0,
        max_goals: int = 15,
    ):
        if lambda_h < 0 or lambda_a < 0:
            raise ValueError("lambda_h and lambda_a must be non-negative")
        if lambda_c < 0:
            raise ValueError("lambda_c must be non-negative")
        upper = min(lambda_h, lambda_a)
        if lambda_c > upper + 1e-12:
            raise ValueError(
                f"lambda_c={lambda_c} exceeds min(lambda_h, lambda_a)={upper}"
            )

        self.lambda_h = float(lambda_h)
        self.lambda_a = float(lambda_a)
        self.lambda_c = float(min(lambda_c, upper))  # numerical safety
        self.mu_h = self.lambda_h - self.lambda_c
        self.mu_a = self.lambda_a - self.lambda_c
        self.max_goals = int(max_goals)

    # ------------------------------------------------------------------
    # Core probability mass function
    # ------------------------------------------------------------------

    def pmf(self, x: int, y: int) -> float:
        """P(X=x, Y=y) by summing over the shared component."""
        if x < 0 or y < 0:
            return 0.0
        # C can be at most min(x, y)
        c_max = min(x, y)
        total = 0.0
        for c in range(c_max + 1):
            p_c = poisson.pmf(c, self.lambda_c)
            p_h = poisson.pmf(x - c, self.mu_h)
            p_a = poisson.pmf(y - c, self.mu_a)
            total += p_c * p_h * p_a
        return float(total)

    def score_matrix(self) -> Tuple[np.ndarray, float]:
        """
        Return (matrix[0..max_goals, 0..max_goals], tail_mass).

        The matrix is *not* renormalised. tail_mass is the probability
        that either side scores more than max_goals.
        """
        n = self.max_goals + 1
        mat = np.zeros((n, n), dtype=float)
        for x in range(n):
            for y in range(n):
                mat[x, y] = self.pmf(x, y)
        total = mat.sum()
        tail = max(0.0, 1.0 - total)
        return mat, tail

    # ------------------------------------------------------------------
    # 1X2 and other aggregates
    # ------------------------------------------------------------------

    def outcome_probs(self) -> dict:
        """
        Return dict with keys home, draw, away, and tail.

        Computed by summing the truncated matrix and reporting the
        residual mass that falls outside the grid.
        """
        mat, tail = self.score_matrix()
        home = float(np.tril(mat, -1).sum())   # x > y
        draw = float(np.trace(mat))
        away = float(np.triu(mat, 1).sum())    # x < y
        # residual mass is not assigned to any outcome
        return {
            "home": home,
            "draw": draw,
            "away": away,
            "tail": tail,
            "sum_1x2": home + draw + away,
        }

    def expected_goals(self) -> Tuple[float, float]:
        """Marginal expected goals (exact, not from the truncated matrix)."""
        return self.lambda_h, self.lambda_a

    def covariance(self) -> float:
        """Cov(X,Y) = lambda_c under the common-shock construction."""
        return self.lambda_c

    # ------------------------------------------------------------------
    # Convenience constructors
    # ------------------------------------------------------------------

    @classmethod
    def independent(cls, lambda_h: float, lambda_a: float, max_goals: int = 15):
        """Special case lambda_c = 0 (independent Poisson)."""
        return cls(lambda_h, lambda_a, lambda_c=0.0, max_goals=max_goals)

    def __repr__(self) -> str:
        return (
            f"BivariatePoisson(lambda_h={self.lambda_h:.4f}, "
            f"lambda_a={self.lambda_a:.4f}, lambda_c={self.lambda_c:.4f}, "
            f"max_goals={self.max_goals})"
        )
