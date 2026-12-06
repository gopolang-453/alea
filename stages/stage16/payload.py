"""Forecast payload schema v2 (Stage 16, R06): forward-only enrichment.

Rows recorded before Stage 16 have no ``payload_schema_version`` and are
read as version 1. They are never rewritten. Version 2 adds, inside
``extra`` (so the ledger table schema and fingerprint rule are unchanged):

  identity      model id/version/module SHA-256, designation (champion|challenger)
  training      cutoff, data fingerprint, match count, newest training date
  fixture       match id, competition, season, listing and the schedule known
                at forecast time (kickoff evidence snapshot)
  distribution  the full 0..15 x 0..15 Dixon-Coles score grid (exact, not
                renormalised), the omitted tail mass and grid sum
  parameters    lambda, mu, pair rho (and whether clipped), home advantage,
                team attack/defence, global rho
  markets       exact over/under and BTTS
  confidence    max probability, entropy, margin, prior-only teams,
                recent-match counts
  warnings      data-quality and model warnings in force at forecast time
  market        bookmaker odds: null unless a licensed, timestamped source is
                configured (none is; the reason is recorded)
  provenance    feature list and sources
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

import numpy as np

PAYLOAD_SCHEMA_VERSION = 2
MARKET_UNAVAILABLE = {
    "available": False,
    "odds": None,
    "reason": "no licensed, timestamped odds source is configured for the public ledger "
              "(football-data.co.uk odds are personal/academic use only and are never stored here)",
}
CHAMPION_FEATURES = ["match date", "home team", "away team", "home goals", "away goals"]


def payload_version(payload: Dict[str, Any]) -> int:
    """Schema version of a stored payload (legacy rows -> 1)."""
    return int((payload.get("extra") or {}).get("payload_schema_version", 1))


def _entropy_bits(p) -> float:
    return float(-sum(x * math.log2(x) for x in p if x > 0))


def champion_payload_v2(model, params, home: str, away: str, *, p_1x2, registry_champion: Dict[str, Any],
                        training_matches: int, training_sha256: str, training_cutoff: str,
                        newest_training_date: Optional[str], recent_matches: Dict[str, int],
                        match_id: str, season: str, schedule: Dict[str, Any],
                        warnings: List[str]) -> Dict[str, Any]:
    """v2 additions for one champion forecast. Uses only the frozen champion's
    own public functions; nothing about the forecast itself is changed."""
    lam, mu, prior_only = model._lam_mu(params, home, away, True)
    rho, rho_clipped = model._pair_rho(lam, mu, params["rho"])
    grid = model.score_matrix(lam, mu, rho, model.MAX_GOALS)
    tail = float(model.tail_probability(lam, mu, model.MAX_GOALS))
    mk = model.exact_markets(lam, mu, rho)
    ah, dh, _ = model._resolve_team(params, home, True)
    aa, da, _ = model._resolve_team(params, away, True)
    p = [float(x) for x in p_1x2]
    srt = sorted(p, reverse=True)
    w = list(warnings)
    if prior_only:
        w.append(f"league-average prior used for {prior_only} (no training data)")
    if rho_clipped:
        w.append("rho clipped for this pairing")
    if tail > model.TRUNC_WARN:
        w.append(f"{tail:.2e} probability outside the 0-{model.MAX_GOALS} grid")
    for team, n in recent_matches.items():
        if n < 10:
            w.append(f"{team}: only {n} league matches in the last 365 days of training data")
    return {
        "payload_schema_version": PAYLOAD_SCHEMA_VERSION,
        "designation": "champion",
        "model": {"model_id": registry_champion["model_id"], "model_version": registry_champion["model_version"],
                  "module": registry_champion["module"], "module_sha256": registry_champion["module_sha256"],
                  "parameters": registry_champion["parameters"]},
        "training": {"cutoff_as_of_date": training_cutoff, "data_sha256": training_sha256,
                     "matches": int(training_matches), "newest_match_date": newest_training_date,
                     "cutoff_rule": "results with London date before the run date (same-day results excluded)"},
        "fixture": {"match_id": match_id, "competition": "Premier League", "season": season,
                    "schedule_at_forecast": schedule},
        "distribution": {"max_goals": int(model.MAX_GOALS), "rows": "home goals", "columns": "away goals",
                         "score_grid": [[float(x) for x in row] for row in grid],
                         "omitted_tail_mass": tail, "grid_sum": float(grid.sum()),
                         "note": "exact Dixon-Coles cell probabilities, not renormalised; "
                                 "grid_sum + omitted_tail_mass = 1"},
        "parameters": {"lambda_home": float(lam), "lambda_away": float(mu), "rho_pair": float(rho),
                       "rho_clipped_for_pair": bool(rho_clipped), "rho_global": float(params["rho"]),
                       "home_adv": float(params["home_adv"]), "attack_home": float(ah), "defence_home": float(dh),
                       "attack_away": float(aa), "defence_away": float(da)},
        "markets_exact": {k: float(v) for k, v in mk.items()},
        "confidence": {"max_probability": srt[0], "margin_top_two": srt[0] - srt[1],
                       "entropy_bits": _entropy_bits(p), "prior_only_teams": list(prior_only),
                       "recent_matches_365d": recent_matches,
                       "note": "descriptive only; no parameter-uncertainty interval is produced by the champion"},
        "warnings": w,
        "market": dict(MARKET_UNAVAILABLE),
        "feature_provenance": {"features": CHAMPION_FEATURES,
                               "sources": {"history": "OpenFootball football.json 2019-20..2025-26 (CC0)",
                                           "current_season_results": "Wikipedia season article (CC BY-SA 4.0)",
                                           "fixtures": "OpenFootball 2026-27 (CC0)",
                                           "kickoff_evidence": "Wikipedia club-season articles (CC BY-SA 4.0)"}},
    }


def challenger_payload_v2(entry: Dict[str, Any], *, training_matches: int, training_sha256: str,
                          training_cutoff: str, match_id: str, schedule: Dict[str, Any]) -> Dict[str, Any]:
    return {"payload_schema_version": PAYLOAD_SCHEMA_VERSION, "designation": "challenger",
            "model": {"model_id": entry["model_id"], "model_version": entry["model_version"],
                      "registered_at": entry.get("registered_at")},
            "training": {"cutoff_as_of_date": training_cutoff, "data_sha256": training_sha256,
                         "matches": int(training_matches)},
            "fixture": {"match_id": match_id, "competition": "Premier League",
                        "earliest_plausible_kickoff_utc": schedule.get("earliest_plausible_kickoff_utc"),
                        "timing_basis": schedule.get("timing_basis")},
            "market": dict(MARKET_UNAVAILABLE)}


def grid_consistency(extra: Dict[str, Any], p_1x2) -> Dict[str, float]:
    """H/D/A summed from the stored grid vs the recorded 1X2 (difference must be
    within the omitted tail mass)."""
    g = np.asarray(extra["distribution"]["score_grid"], dtype=float)
    h = float(np.tril(g, -1).sum())
    d = float(np.trace(g))
    a = float(np.triu(g, 1).sum())
    tail = float(extra["distribution"]["omitted_tail_mass"])
    diff = max(abs(h - p_1x2[0]), abs(d - p_1x2[1]), abs(a - p_1x2[2]))
    return {"grid_home": h, "grid_draw": d, "grid_away": a, "max_abs_diff": diff, "tail": tail}
