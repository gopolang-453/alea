"""
Skeleton walk-forward evaluation harness for Candidates A and B.

This file defines the interface and the metric suite that every
comparison against the frozen champion must report. The actual data
loading and champion prediction calls are left as explicit hooks so
that the research code never imports production modules that could
accidentally write to the ledger.

Usage (once data hooks are filled):

    python -m research.draw_mathematical_alternatives.experiments.eval_harness_skeleton
"""

from __future__ import annotations

import numpy as np
from typing import Dict, List, Tuple

# Local experimental models only — never import the production champion here.
from research.draw_mathematical_alternatives.candidates import (
    BivariatePoisson,
    DiagonalInflatedBP,
)


def log_loss(y_true: np.ndarray, p: np.ndarray) -> float:
    """Multiclass log-loss. y_true is integer 0/1/2 (H/D/A), p is (n,3)."""
    p = np.clip(p, 1e-15, 1 - 1e-15)
    return float(-np.mean(np.log(p[np.arange(len(y_true)), y_true])))


def brier_score(y_true: np.ndarray, p: np.ndarray) -> float:
    """Multiclass Brier score."""
    onehot = np.eye(3)[y_true]
    return float(np.mean(np.sum((p - onehot) ** 2, axis=1)))


def rps(y_true: np.ndarray, p: np.ndarray) -> float:
    """Ranked Probability Score (cumulative)."""
    onehot = np.eye(3)[y_true]
    cum_p = np.cumsum(p, axis=1)
    cum_o = np.cumsum(onehot, axis=1)
    return float(np.mean(np.sum((cum_p - cum_o) ** 2, axis=1)))


def draw_brier(y_true: np.ndarray, p_draw: np.ndarray) -> float:
    """Brier score for the draw indicator only."""
    ind = (y_true == 1).astype(float)
    return float(np.mean((p_draw - ind) ** 2))


def top_probability_accuracy(y_true: np.ndarray, p: np.ndarray) -> float:
    return float(np.mean(np.argmax(p, axis=1) == y_true))


def summarise(y_true: np.ndarray, p: np.ndarray) -> Dict[str, float]:
    """Full metric suite required by the research protocol."""
    return {
        "log_loss": log_loss(y_true, p),
        "brier": brier_score(y_true, p),
        "rps": rps(y_true, p),
        "draw_brier": draw_brier(y_true, p[:, 1]),
        "top_acc": top_probability_accuracy(y_true, p),
        "mean_p_draw": float(np.mean(p[:, 1])),
        "obs_draw_rate": float(np.mean(y_true == 1)),
    }


# ----------------------------------------------------------------------
# Placeholder for chronological folds
# ----------------------------------------------------------------------

def walk_forward_placeholder():
    """
    Placeholder.

    Real implementation must:
    1. Load historical matches with the same cut-offs used by the champion.
    2. For each fold, obtain champion attack/defence (or λ_H, λ_A) estimates
       that were available before the fold's first match.
    3. Fit or set lambda_c (and p for Candidate B) on training data only.
    4. Generate 1X2 probabilities for the test fold.
    5. Compare against the champion's recorded probabilities on the same
       fixtures using paired bootstrap intervals.

    Until the data hooks are connected this function simply documents
    the required interface.
    """
    raise NotImplementedError(
        "Connect historical data and champion λ estimates before running "
        "walk-forward evaluation. See RESEARCH_REPORT.md evaluation protocol."
    )


if __name__ == "__main__":
    print("Evaluation harness skeleton loaded.")
    print("Mathematical unit tests live in tests/test_bivariate_poisson.py")
    print("Walk-forward evaluation requires data hooks (not yet connected).")
