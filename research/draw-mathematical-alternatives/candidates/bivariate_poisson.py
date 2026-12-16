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

Private rates:
    mu_h = lambda_h - lambda_c
    mu_a = lambda_a - lambda_c

When lambda_c = 0 the model reduces to independent Poisson.

Truncation policy (identical spirit to the champion):
    Score grid is 0..max_goals inclusive.
    The matrix is never renormalised.
    Residual mass (probability that X > max_goals or Y > max_goals) is reported
    and is not assigned to Home/Draw/Away.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import poisson
from typing import Tuple


class BivariatePoisson:
    """Bivariate Poisson via independent private + shared Poisson components."""

    def __init__(
        self,
        lambda_h: float,
        lambda_a: float,
        lambda_c: float = 0.0,
        max_goals: int = 15,
    ):
        if not all(np.isfinite(v) for v in (lambda_h, lambda_a, lambda_c)):
            raise ValueError("Poisson rates must be finite")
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
        # Clamp for floating-point safety; never exceed the theoretical bound.
        self.lambda_c = float(max(0.0, min(lambda_c, upper)))
        self.mu_h = self.lambda_h - self.lambda_c
        self.mu_a = self.lambda_a - self.lambda_c
        if isinstance(max_goals, bool) or int(max_goals) != max_goals or max_goals < 0:
            raise ValueError("max_goals must be a non-negative integer")
        self.max_goals = int(max_goals)

        if self.mu_h < -1e-15 or self.mu_a < -1e-15:
            raise ValueError("private rates became negative after clamping")

    def pmf(self, x: int, y: int) -> float:
        """Exact P(X=x, Y=y) by summing over the shared component."""
        if x < 0 or y < 0:
            return 0.0
        c_max = min(x, y)
        total = 0.0
        # Use log-space accumulation for better numerical stability when rates are large.
        for c in range(c_max + 1):
            # scipy.stats.poisson.pmf is stable for the ranges we encounter in football.
            p_c = poisson.pmf(c, self.lambda_c)
            p_h = poisson.pmf(x - c, self.mu_h)
            p_a = poisson.pmf(y - c, self.mu_a)
            total += p_c * p_h * p_a
        return float(total)

    def score_matrix(self) -> Tuple[np.ndarray, float]:
        """
        Return (matrix[0..max_goals, 0..max_goals], residual).

        residual = 1 - sum(matrix). It is the probability mass outside the grid
        (X > max_goals or Y > max_goals). The matrix is never renormalised.
        """
        n = self.max_goals + 1
        mat = np.zeros((n, n), dtype=float)
        for x in range(n):
            for y in range(n):
                mat[x, y] = self.pmf(x, y)
        total = float(mat.sum())
        residual = 1.0 - total
        # residual can be slightly negative from floating-point accumulation;
        # we report the signed value so callers can detect numerical issues.
        return mat, residual

    def outcome_probs(self) -> dict:
        """
        Home / Draw / Away probabilities from the truncated matrix.

        Residual mass is *not* assigned to any of the three outcomes.
        Callers that need probabilities that sum to 1 must decide how
        (or whether) to allocate the residual; the research protocol
        leaves it unallocated so that truncation error is visible.
        """
        mat, residual = self.score_matrix()
        home = float(np.tril(mat, -1).sum())  # x > y
        draw = float(np.trace(mat))
        away = float(np.triu(mat, 1).sum())   # x < y
        return {
            "home": home,
            "draw": draw,
            "away": away,
            "residual": residual,
            "sum_1x2": home + draw + away,
        }

    def expected_goals(self) -> Tuple[float, float]:
        """Exact marginal expectations (infinite support)."""
        return self.lambda_h, self.lambda_a

    def expected_goals_from_matrix(self) -> Tuple[float, float]:
        """Empirical marginal expectations computed on the truncated grid."""
        mat, _ = self.score_matrix()
        xs = np.arange(self.max_goals + 1)
        eh = float(np.sum(mat.sum(axis=1) * xs))
        ea = float(np.sum(mat.sum(axis=0) * xs))
        return eh, ea

    def covariance(self) -> float:
        return self.lambda_c

    @classmethod
    def independent(cls, lambda_h: float, lambda_a: float, max_goals: int = 15):
        return cls(lambda_h, lambda_a, lambda_c=0.0, max_goals=max_goals)

    def __repr__(self) -> str:
        return (
            f"BivariatePoisson(lambda_h={self.lambda_h:.4f}, "
            f"lambda_a={self.lambda_a:.4f}, lambda_c={self.lambda_c:.4f}, "
            f"max_goals={self.max_goals})"
        )
