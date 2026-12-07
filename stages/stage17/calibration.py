"""Stage 17: draw-calibration diagnostics and post-hoc draw corrections.

Nothing here changes the frozen champion. The functions act on 1X2 probability
arrays of shape (n, 3) with columns (home, draw, away) and integer outcomes
y in {0: home, 1: draw, 2: away}.

Draw corrections keep the champion's home/away ratio: only P(D) moves, and
P(H), P(A) are rescaled by (1 - p_D') / (1 - p_D).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit, logit

EPS = 1e-12


def _clip(p):
    return np.clip(np.asarray(p, float), EPS, 1 - EPS)


def with_draw(probs: np.ndarray, p_draw_new: np.ndarray) -> np.ndarray:
    """Replace P(D), rescaling H and A so the row sums to 1 and H:A is unchanged."""
    probs = np.asarray(probs, float)
    pd_new = _clip(p_draw_new)
    scale = (1 - pd_new) / np.maximum(1 - probs[:, 1], EPS)
    return np.column_stack([probs[:, 0] * scale, pd_new, probs[:, 2] * scale])


def draw_shift(probs, c: float):
    """Candidate B: p_D' = sigmoid(logit(p_D) + c)."""
    probs = np.asarray(probs, float)
    return with_draw(probs, expit(logit(_clip(probs[:, 1])) + c))


def draw_platt(probs, a: float, b: float):
    """Candidate C: p_D' = sigmoid(a + b * logit(p_D))."""
    probs = np.asarray(probs, float)
    return with_draw(probs, expit(a + b * logit(_clip(probs[:, 1]))))


def draw_floor(probs, f: float):
    """Candidate D: p_D' = max(p_D, f)."""
    probs = np.asarray(probs, float)
    return with_draw(probs, np.maximum(probs[:, 1], f))


def log_loss(probs, y) -> np.ndarray:
    probs = _clip(probs)
    return -np.log(probs[np.arange(len(y)), np.asarray(y)])


def fit_draw_shift(probs, y) -> float:
    """Maximum-likelihood c for draw_shift (multinomial log-loss of the adjusted 1X2)."""
    r = minimize(lambda v: log_loss(draw_shift(probs, v[0]), y).mean(), [0.0], method="Nelder-Mead",
                 options={"xatol": 1e-7, "fatol": 1e-10})
    return float(r.x[0])


def fit_draw_platt(probs, y) -> tuple[float, float]:
    r = minimize(lambda v: log_loss(draw_platt(probs, v[0], v[1]), y).mean(), [0.0, 1.0],
                 method="Nelder-Mead", options={"xatol": 1e-7, "fatol": 1e-10, "maxiter": 4000})
    return float(r.x[0]), float(r.x[1])


def calibration_intercept_slope(p, o) -> dict:
    """One-vs-rest logistic recalibration: P(o=1) = sigmoid(a + b*logit(p)).

    A perfectly calibrated forecast has a = 0, b = 1. Also returns
    calibration-in-the-large (mean forecast minus observed rate) with a
    normal-approximation 95% interval from the Poisson-binomial variance.
    """
    p = _clip(p); o = np.asarray(o, float); x = logit(p)

    def nll(v):
        q = _clip(expit(v[0] + v[1] * x))
        return -(o * np.log(q) + (1 - o) * np.log(1 - q)).sum()

    r = minimize(nll, [0.0, 1.0], method="BFGS")
    a, b = r.x
    # observed-information standard errors
    q = expit(a + b * x); w = q * (1 - q)
    info = np.array([[w.sum(), (w * x).sum()], [(w * x).sum(), (w * x * x).sum()]])
    try:
        se = np.sqrt(np.diag(np.linalg.inv(info)))
    except np.linalg.LinAlgError:
        se = np.array([np.nan, np.nan])
    sd = np.sqrt((p * (1 - p)).sum()) / len(p)
    gap = float(p.mean() - o.mean())
    return {"n": int(len(p)), "intercept": float(a), "intercept_se": float(se[0]),
            "slope": float(b), "slope_se": float(se[1]),
            "mean_forecast": float(p.mean()), "observed_rate": float(o.mean()),
            "in_the_large": gap, "in_the_large_ci95": [gap - 1.96 * sd, gap + 1.96 * sd]}


def reliability_table(p, o, edges=(0, .2, .23, .26, .29, .32, 1.0)) -> list[dict]:
    p = np.asarray(p, float); o = np.asarray(o, float)
    b = np.clip(np.digitize(p, edges[1:-1]), 0, len(edges) - 2)
    rows = []
    for k in range(len(edges) - 1):
        m = b == k
        if m.any():
            n = int(m.sum()); obs = float(o[m].mean())
            lo, hi = wilson(int(o[m].sum()), n)
            rows.append({"bin": f"[{edges[k]:.2f}, {edges[k+1]:.2f})", "n": n,
                         "mean_forecast": float(p[m].mean()), "observed": obs, "observed_ci95": [lo, hi]})
    return rows


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    ph = k / n; d = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / d
    h = z * np.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / d
    return (float(c - h), float(c + h))


def poisson_binomial_tail(p, k: int) -> dict:
    """Exact distribution of the number of draws under the forecast P(D)s.

    Returns P(X >= k), P(X <= k) and the mean, so an observed draw count can be
    compared with what the model itself expected.
    """
    dist = np.array([1.0])
    for q in np.asarray(p, float):
        dist = np.convolve(dist, [1 - q, q])
    return {"expected": float(np.sum(p)), "observed": int(k),
            "p_at_least": float(dist[k:].sum()), "p_at_most": float(dist[:k + 1].sum()),
            "two_sided": float(min(1.0, 2 * min(dist[k:].sum(), dist[:k + 1].sum())))}


def block_ci(diff, dates, level: float, samples=2000, seed=20261207) -> dict:
    """ISO-week block bootstrap interval for a mean paired difference."""
    diff = np.asarray(diff, float)
    iso = pd.to_datetime(pd.Series(dates)).dt.isocalendar()
    keys = pd.Series(list(zip(iso.year.astype(int), iso.week.astype(int))))
    codes = pd.factorize(keys)[0]
    nb = codes.max() + 1
    sums = np.bincount(codes, weights=diff, minlength=nb)
    sizes = np.bincount(codes, minlength=nb)
    rng = np.random.default_rng(seed)
    boot = np.empty(samples)
    for s in range(samples):
        c = rng.integers(0, nb, nb)
        boot[s] = sums[c].sum() / sizes[c].sum()
    a = (1 - level) / 2
    return {"mean": float(diff.mean()), "lo": float(np.quantile(boot, a)), "hi": float(np.quantile(boot, 1 - a)),
            "level": level, "blocks": int(nb), "samples": samples, "seed": seed, "method": "iso_week_block"}
