"""Prospective-trial metrics with uncertainty (Stage 16, section 8).

All functions take aligned arrays for one set of fixtures, so champion,
challengers and market are only ever compared on identical fixtures.
Intervals: 95% percentile bootstrap over ISO-week blocks (matches in the same
week share news, weather and schedule effects), 2000 samples, fixed seed.
With few weeks the intervals are wide and are reported anyway.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd

SEED = 20261206
SAMPLES = 2000
EPS = 1e-15
PROB_BINS = [0.0, 0.3, 0.4, 0.5, 0.6, 0.7, 1.0001]


def labels_to_index(outcomes: Sequence[str]) -> np.ndarray:
    return np.asarray(["HDA".index(o) for o in outcomes])


def per_row(p: np.ndarray, y: np.ndarray) -> Dict[str, np.ndarray]:
    one_hot = np.eye(3)[y]
    cum_p, cum_o = np.cumsum(p, axis=1)[:, :2], np.cumsum(one_hot, axis=1)[:, :2]
    return {"log_loss": -np.log(np.clip(p[np.arange(len(y)), y], EPS, 1.0)),
            "brier": np.sum((p - one_hot) ** 2, axis=1),
            "rps": np.sum((cum_p - cum_o) ** 2, axis=1) / 2.0,
            "accuracy": (np.argmax(p, axis=1) == y).astype(float)}


def week_blocks(dates: Sequence[Any]) -> List[np.ndarray]:
    groups: Dict[tuple, List[int]] = {}
    for i, d in enumerate(dates):
        iso = pd.Timestamp(d).isocalendar()
        groups.setdefault((int(iso.year), int(iso.week)), []).append(i)
    return [np.asarray(g) for g in groups.values()]


def bootstrap_mean_ci(values: np.ndarray, blocks: List[np.ndarray], *, samples: int = SAMPLES,
                      seed: int = SEED) -> Optional[List[float]]:
    if len(blocks) < 2:
        return None
    rng = np.random.default_rng(seed)
    out = np.empty(samples)
    for s in range(samples):
        idx = np.concatenate([blocks[j] for j in rng.integers(0, len(blocks), len(blocks))])
        out[s] = values[idx].mean()
    return [float(np.quantile(out, 0.025)), float(np.quantile(out, 0.975))]


MIN_BLOCKS = 8


def mean_ci(values: np.ndarray, blocks: List[np.ndarray]) -> Dict[str, Any]:
    """Week-block CI when there are at least MIN_BLOCKS weeks; otherwise the
    IID (per-match) CI, labelled. With 2-3 weeks a block bootstrap resamples
    almost nothing and gives intervals that are far too narrow."""
    if len(blocks) >= MIN_BLOCKS:
        return {"ci95": bootstrap_mean_ci(values, blocks), "ci_method": f"iso_week_block ({len(blocks)} weeks)"}
    singles = [np.asarray([i]) for i in range(len(values))]
    return {"ci95": bootstrap_mean_ci(values, singles),
            "ci_method": f"iid_match (only {len(blocks)} week blocks; between-week dependence not captured)"}


def scores(p: np.ndarray, outcomes: Sequence[str], dates: Sequence[Any]) -> Dict[str, Any]:
    y = labels_to_index(outcomes)
    rows = per_row(p, y)
    blocks = week_blocks(dates)
    out: Dict[str, Any] = {"n": int(len(y)), "n_week_blocks": len(blocks)}
    for name, v in rows.items():
        out[name] = float(v.mean())
        ci = mean_ci(v, blocks)
        out[f"{name}_ci95"] = ci["ci95"]
        out["ci_method"] = ci["ci_method"]
    pred = np.argmax(p, axis=1)
    out["recall"] = {k: (float((pred[y == i] == i).mean()) if (y == i).any() else None)
                     for i, k in enumerate("HDA")}
    out["outcome_counts"] = {k: int((y == i).sum()) for i, k in enumerate("HDA")}
    out["predicted_counts"] = {k: int((pred == i).sum()) for i, k in enumerate("HDA")}
    return out


def paired_difference(p_a: np.ndarray, p_b: np.ndarray, outcomes: Sequence[str], dates: Sequence[Any]) -> Dict[str, Any]:
    """a minus b on identical fixtures (negative = a better for LL/Brier/RPS)."""
    y = labels_to_index(outcomes)
    ra, rb = per_row(p_a, y), per_row(p_b, y)
    blocks = week_blocks(dates)
    out = {"n": int(len(y)), "n_week_blocks": len(blocks)}
    for name in ("log_loss", "brier", "rps"):
        d = ra[name] - rb[name]
        out[name] = {"mean": float(d.mean()), **mean_ci(d, blocks),
                     "a_better_fixtures": int((d < 0).sum()), "b_better_fixtures": int((d > 0).sum())}
    return out


def reliability(p: np.ndarray, outcomes: Sequence[str], bins=PROB_BINS) -> List[Dict[str, Any]]:
    """Calibration table over all three outcome probabilities (one row per bin)."""
    y = labels_to_index(outcomes)
    probs = p.ravel()
    hits = np.eye(3)[y].ravel()
    table = []
    for lo, hi in zip(bins[:-1], bins[1:]):
        m = (probs >= lo) & (probs < hi)
        n = int(m.sum())
        table.append({"bin": f"[{lo:.1f}, {min(hi, 1):.1f})", "n": n,
                      "mean_forecast": float(probs[m].mean()) if n else None,
                      "observed_rate": float(hits[m].mean()) if n else None})
    return table


def ece(p: np.ndarray, outcomes: Sequence[str], bins=PROB_BINS) -> float:
    tab = reliability(p, outcomes, bins)
    total = sum(r["n"] for r in tab)
    return float(sum(r["n"] * abs(r["mean_forecast"] - r["observed_rate"]) for r in tab if r["n"]) / total)


def by_max_probability(p: np.ndarray, outcomes: Sequence[str], bins=(0.0, 0.4, 0.5, 0.6, 1.0001)) -> List[Dict[str, Any]]:
    y = labels_to_index(outcomes)
    mx = p.max(axis=1)
    rows = per_row(p, y)
    out = []
    for lo, hi in zip(bins[:-1], bins[1:]):
        m = (mx >= lo) & (mx < hi)
        if m.any():
            out.append({"max_probability": f"[{lo:.1f}, {min(hi, 1):.1f})", "n": int(m.sum()),
                        "accuracy": float(rows["accuracy"][m].mean()), "log_loss": float(rows["log_loss"][m].mean()),
                        "mean_max_probability": float(mx[m].mean())})
    return out


def by_team(p: np.ndarray, outcomes: Sequence[str], homes: Sequence[str], aways: Sequence[str]) -> List[Dict[str, Any]]:
    y = labels_to_index(outcomes)
    ll = per_row(p, y)["log_loss"]
    teams = sorted(set(homes) | set(aways))
    out = []
    for t in teams:
        m = np.asarray([h == t or a == t for h, a in zip(homes, aways)])
        out.append({"team": t, "n": int(m.sum()), "log_loss": float(ll[m].mean())})
    return out


def score_metrics(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """xG MAE, exact-score log-loss and top-scoreline hit rate.

    Each row: home_goals, away_goals, and any of expected_goals_home/away,
    score_grid (v2), top_scorelines (list of {score, probability})."""
    xg = [(r["expected_goals_home"], r["expected_goals_away"], r["home_goals"], r["away_goals"])
          for r in rows if r.get("expected_goals_home") is not None]
    out: Dict[str, Any] = {}
    if xg:
        a = np.asarray(xg, dtype=float)
        out["xg_mae"] = {"n": len(a), "home": float(np.abs(a[:, 0] - a[:, 2]).mean()),
                         "away": float(np.abs(a[:, 1] - a[:, 3]).mean()),
                         "total_goals": float(np.abs(a[:, 0] + a[:, 1] - a[:, 2] - a[:, 3]).mean())}
    grid_rows = [r for r in rows if r.get("score_grid") is not None]
    if grid_rows:
        lls = []
        for r in grid_rows:
            g = np.asarray(r["score_grid"])
            h, a = r["home_goals"], r["away_goals"]
            q = g[h, a] if h < g.shape[0] and a < g.shape[1] else EPS
            lls.append(-np.log(max(q, EPS)))
        out["exact_score_log_loss"] = {"n": len(lls), "mean": float(np.mean(lls)), "source": "v2 stored grid"}
    top = [r for r in rows if r.get("top_scorelines")]
    if top:
        hit1 = [r["top_scorelines"][0]["score"] == f"{r['home_goals']}-{r['away_goals']}" for r in top]
        hit5 = [f"{r['home_goals']}-{r['away_goals']}" in [s["score"] for s in r["top_scorelines"][:5]] for r in top]
        exp1 = [r["top_scorelines"][0]["probability"] for r in top]
        out["top_scoreline"] = {"n": len(top), "top1_hit_rate": float(np.mean(hit1)),
                                "top1_expected_rate": float(np.mean(exp1)),
                                "top5_hit_rate": float(np.mean(hit5))}
    return out
