"""V14 shadow challenger: prepared, not active (Stage 16, section 6).

V14 = Dixon-Coles fitted to pseudo-goals (1 - alpha) * goals + alpha * k * SOT
(alpha 0.3, k = goals/SOT ratio in the training rows only, tau term on actual
goals) with time decay xi 0.0025 and ridge 1.0. Research result (Stage 15,
E15-10..19): development -0.0041 [-0.0066, -0.0016]; 2025-26 holdout -0.0044
[-0.0097, +0.0009]; untouched 2026-27 -0.0016 [-0.0148, +0.0107] (n=130).

It needs shots on target per match for every training match *and* for the
current season before each forecast. The only source used so far
(football-data.co.uk) has no licence for automated production use or for
publishing derived data. Until a licensed provider is configured, V14 is
BLOCKED: the registry marks it ``blocked_licence``, the scheduled pipeline
only records ``active`` challengers, and ``require_active`` below refuses to
run it.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Optional

V14_CONFIG: Dict[str, Any] = {
    "model_id": "v14_dc_shots_sot",
    "model_version": "stage15-v14-dc-sot-a0.3-xi0.0025-v1",
    "base": "alea_predictor_v2_4_1.fit_model (frozen champion code, unchanged)",
    "pseudo_goals": {"alpha": 0.3, "shot_column": "shots_on_target", "k": "goals/SOT ratio of the training rows"},
    "tau_on": "actual goals",
    "xi": 0.0025,
    "reg": 1.0,
    "training_window": "same historical seasons and current-season results as the champion, same cutoff",
    "data_dependencies": [
        {"field": "home_shots_on_target", "per": "match", "needed_from": "2019-20", "needed_before": "forecast time"},
        {"field": "away_shots_on_target", "per": "match", "needed_from": "2019-20", "needed_before": "forecast time"},
    ],
}


def config_sha256(config: Optional[Dict[str, Any]] = None) -> str:
    return hashlib.sha256(json.dumps(config or V14_CONFIG, sort_keys=True).encode()).hexdigest()


class ChallengerBlocked(RuntimeError):
    pass


def require_active(registry: Dict[str, Any], model_id: str = V14_CONFIG["model_id"]) -> Dict[str, Any]:
    """Return the registry entry only if the challenger is active and its
    immutable config hash matches; otherwise raise ChallengerBlocked."""
    entries = registry.get("challengers", []) + registry.get("pending_challengers", [])
    entry = next((c for c in entries if c["model_id"] == model_id), None)
    if entry is None:
        raise ChallengerBlocked(f"{model_id} is not registered")
    if entry.get("status", "active") != "active":
        raise ChallengerBlocked(f"{model_id} is {entry.get('status')}: {entry.get('blocked_reason', '')}")
    if entry.get("config_sha256") != config_sha256():
        raise ChallengerBlocked(f"{model_id} config hash differs from the registered one")
    if not entry.get("licensed_shot_source"):
        raise ChallengerBlocked(f"{model_id} has no licensed shot-data source configured")
    return entry
