"""R14 shadow challenger: promoted-team prediction-time offset.

Pre-registered in ``experiments/stage16/R14_PREREGISTRATION.json`` and selected
by ``experiments/stage16/r14_promoted_offset.py`` (delta=0.05, K=10 on the
tuning seasons; accepted on the validation seasons; 2025-26 reported, not
confirmatory). It is a *shadow challenger only* and never replaces the
champion.

Definition: start from the champion's own expected goals (lambda, mu) and its
single fitted rho. For each newly promoted side, ``w = max(0, 1 - n/K)``, where
``n`` is that side's league matches already played this season. The promoted
side's scoring rate is multiplied by ``exp(-delta*w)`` and its opponent's by
``exp(+delta*w)``. 1X2 comes from the frozen champion's ``exact_markets``,
which is called read-only; nothing in the champion module is changed.

When no side is promoted, or both have played at least K matches, the
challenger equals the champion exactly. For the rest of 2026-27 it is
therefore inert (Coventry, Hull and Ipswich have all played more than 10
matches), and it becomes informative from the start of 2027-28.
"""
from __future__ import annotations

from datetime import datetime
from typing import Callable, Dict, Iterable, Optional, Sequence, Set, Tuple

import numpy as np
import pandas as pd

MODEL_ID = "promoted_offset_d005_k10"
MODEL_VERSION = "stage16-r14-promoted-offset-d0.05-k10-v1"
DELTA = 0.05
K = 10


def season_start(d) -> pd.Timestamp:
    d = pd.Timestamp(d)
    y = d.year if d.month >= 7 else d.year - 1
    return pd.Timestamp(year=y, month=7, day=1)


def promoted_teams(training: pd.DataFrame, current_teams: Iterable[str], now,
                   canon: Callable[[str], str] = lambda s: s) -> Set[str]:
    """Teams in this season's league that did not play in the previous season's league.

    Returns an empty set (the challenger becomes the champion) if the previous
    season is not in the training data, so the challenger never guesses.
    """
    start = season_start(pd.Timestamp(now).tz_localize(None) if pd.Timestamp(now).tzinfo else now)
    prev_start = pd.Timestamp(year=start.year - 1, month=7, day=1)
    dates = pd.to_datetime(training["Date"])
    prev = training[(dates >= prev_start) & (dates < start)]
    if len(prev) < 300:  # previous season not (fully) available: do not guess
        return set()
    prev_teams = {canon(t) for t in pd.concat([prev.HomeTeam, prev.AwayTeam])}
    return {canon(t) for t in current_teams} - prev_teams


def matches_played(training: pd.DataFrame, team: str, now,
                   canon: Callable[[str], str] = lambda s: s) -> int:
    start = season_start(pd.Timestamp(now).tz_localize(None) if pd.Timestamp(now).tzinfo else now)
    dates = pd.to_datetime(training["Date"])
    cur = training[dates >= start]
    return int(sum(canon(h) == team for h in cur.HomeTeam) + sum(canon(a) == team for a in cur.AwayTeam))


def weight(is_promoted: bool, n_played: int, k: int = K) -> float:
    return float(is_promoted) * max(0.0, 1.0 - n_played / k)


def adjust_rates(lam: float, mu: float, w_home: float, w_away: float,
                 delta: float = DELTA) -> Tuple[float, float]:
    return (float(lam * np.exp(-delta * w_home + delta * w_away)),
            float(mu * np.exp(-delta * w_away + delta * w_home)))


def challenger_1x2(exact_markets: Callable, lam: float, mu: float, rho: float,
                   w_home: float, w_away: float, champion_p: Sequence[float],
                   delta: float = DELTA) -> Dict[str, object]:
    """Challenger probabilities. Identical (bit for bit) to the champion when w=0."""
    if w_home == 0.0 and w_away == 0.0:
        return {"p": [float(x) for x in champion_p], "adjusted": False,
                "expected_goals_home": float(lam), "expected_goals_away": float(mu)}
    l2, m2 = adjust_rates(lam, mu, w_home, w_away, delta)
    mk = exact_markets(l2, m2, rho)
    tot = mk["home"] + mk["draw"] + mk["away"]
    return {"p": [mk["home"] / tot, mk["draw"] / tot, mk["away"] / tot], "adjusted": True,
            "expected_goals_home": l2, "expected_goals_away": m2}


REGISTRY_ENTRY = {
    "model_id": MODEL_ID,
    "model_version": MODEL_VERSION,
    "registered_at": "2026-12-06",
    "status": "active",
    "role": "shadow challenger only; can never replace the champion without a separate owner decision",
    "definition": ("champion lambda/mu/rho; promoted side's rate x exp(-0.05*w), opponent's x exp(+0.05*w), "
                   "w = max(0, 1 - n/10), n = promoted side's league matches already played this season; "
                   "1X2 from the frozen champion's exact_markets (read-only). Equals the champion when w = 0."),
    "parameters": {"delta": DELTA, "K": K},
    "preregistration": "experiments/stage16/R14_PREREGISTRATION.json",
    "evidence": "results/stage16/r14_promoted_offset.json",
    "reason": ("E16-R14 passed its pre-declared validation rule (2023-24..2024-25: log-loss diff -0.0013 "
               "[-0.0022, -0.0006], n=760) but not 2025-26 (+0.0005 [-0.0005, +0.0013]); all historical windows "
               "were seen by the promoted-team audit, so only prospective fixtures can confirm"),
    "note": "inert for the rest of 2026-27 (every promoted club has played >= 10 matches)",
}
