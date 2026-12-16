"""
Evaluation harness for Candidates A and B — two tracks.

Track 1 — Fixed champion expected goals
    Use the same pre-match λ_H, λ_A that the frozen champion used.
    Only the joint distribution (shared component / diagonal inflation) changes.
    Isolates the effect of the alternative score model.

Track 2 — Independently estimated models
    Candidates estimate their own team-strength parameters on training data.
    Compares complete architectures under identical chronological folds.

Primary proper scores: log-loss, multiclass Brier.
RPS is reported with the documented Home < Draw < Away ordering; see docs/RPS_ORDERING.md.

This module does not load data itself. It expects a ResearchDataAdapter
(see data/README.md). Until an adapter is supplied, the walk-forward
entry points raise NotImplementedError with a clear message.
"""

from __future__ import annotations

import numpy as np
from typing import Dict, Optional, Iterator, Tuple
import pandas as pd

from candidates import (
    BivariatePoisson,
    DiagonalInflatedBP,
)


# ------------------------------------------------------------------
# Metrics
# ------------------------------------------------------------------

def log_loss(y: np.ndarray, p: np.ndarray) -> float:
    p = np.clip(p, 1e-15, 1.0)
    return float(-np.mean(np.log(p[np.arange(len(y)), y])))


def brier(y: np.ndarray, p: np.ndarray) -> float:
    onehot = np.eye(3)[y]
    return float(np.mean(np.sum((p - onehot) ** 2, axis=1)))


def rps(y: np.ndarray, p: np.ndarray) -> float:
    """
    Ranked Probability Score with ordering Home=0, Draw=1, Away=2.
    See docs/RPS_ORDERING.md for justification and caveats.
    """
    onehot = np.eye(3)[y]
    cum_p = np.cumsum(p, axis=1)
    cum_o = np.cumsum(onehot, axis=1)
    return float(np.mean(np.sum((cum_p - cum_o) ** 2, axis=1)))


def draw_brier(y: np.ndarray, p_draw: np.ndarray) -> float:
    ind = (y == 1).astype(float)
    return float(np.mean((p_draw - ind) ** 2))


def top_acc(y: np.ndarray, p: np.ndarray) -> float:
    return float(np.mean(np.argmax(p, axis=1) == y))


def summarise(y: np.ndarray, p: np.ndarray) -> Dict[str, float]:
    return {
        "log_loss": log_loss(y, p),
        "brier": brier(y, p),
        "rps": rps(y, p),
        "draw_brier": draw_brier(y, p[:, 1]),
        "top_acc": top_acc(y, p),
        "mean_p_home": float(np.mean(p[:, 0])),
        "mean_p_draw": float(np.mean(p[:, 1])),
        "mean_p_away": float(np.mean(p[:, 2])),
        "obs_home": float(np.mean(y == 0)),
        "obs_draw": float(np.mean(y == 1)),
        "obs_away": float(np.mean(y == 2)),
    }


# ------------------------------------------------------------------
# Track 1 helper: probabilities from fixed lambdas
# ------------------------------------------------------------------

def probs_from_lambdas(
    lambda_h: float,
    lambda_a: float,
    model: str = "A",
    lambda_c: float = 0.0,
    p_inflate: float = 0.0,
    max_goals: int = 15,
) -> np.ndarray:
    """Return length-3 probability vector [home, draw, away]."""
    if model == "A":
        m = BivariatePoisson(lambda_h, lambda_a, lambda_c, max_goals=max_goals)
    elif model == "B":
        m = DiagonalInflatedBP(lambda_h, lambda_a, lambda_c, p=p_inflate, max_goals=max_goals)
    else:
        raise ValueError(model)
    out = m.outcome_probs()
    # Leave residual unallocated (research protocol). For scoring we
    # renormalise the three outcomes so that they form a proper distribution
    # while the residual magnitude is still available for diagnostics.
    s = out["sum_1x2"]
    if s <= 0:
        return np.array([1/3, 1/3, 1/3])
    return np.array([out["home"], out["draw"], out["away"]]) / s


# ------------------------------------------------------------------
# Walk-forward entry points (require a data adapter)
# ------------------------------------------------------------------

def run_track1(adapter, output: str, min_train_matches: int = 380, step_days: int = 14):
    """
    Run Track 1 through a concrete SQLiteResearchDataAdapter.

    The adapter generates frozen-champion pre-match lambdas on chronological
    folds and fits candidate dependence parameters using earlier out-of-fold
    forecasts only. Results are written to the requested JSON/CSV paths.
    """
    method = getattr(adapter, "run_track1", None)
    if method is None:
        raise TypeError("adapter must implement run_track1(output, min_train_matches, step_days)")
    return method(
        output=output, min_train_matches=min_train_matches, step_days=step_days
    )


def run_track2(adapter):
    """
    Track 2: candidates estimate their own team strengths on training folds.
    """
    raise NotImplementedError(
        "Track 2 requires a concrete ResearchDataAdapter and an independent "
        "team-strength estimator. See data/README.md."
    )


if __name__ == "__main__":
    print("Evaluation harness loaded.")
    print("Metrics: log-loss, Brier, RPS (Home<Draw<Away), draw-Brier, top-acc.")
    print("Tracks 1 and 2 require a ResearchDataAdapter (not yet connected).")
