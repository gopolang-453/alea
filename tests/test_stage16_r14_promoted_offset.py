"""R14 promoted-team shadow challenger (stages/stage16/promoted_offset.py)."""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from stages.stage16 import promoted_offset as R14

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("champ", ROOT / "alea_predictor_v2_4_1.py")
champ = importlib.util.module_from_spec(spec)
spec.loader.exec_module(champ)


def _season(year, teams, start_day=10):
    rows, d = [], pd.Timestamp(year=year, month=8, day=start_day)
    for i, h in enumerate(teams):
        for a in teams:
            if h != a:
                rows.append({"Date": d + pd.Timedelta(days=len(rows) // 10), "HomeTeam": h, "AwayTeam": a,
                             "FTHG": 1, "FTAG": 1})
    return pd.DataFrame(rows)


TEAMS_A = [f"t{i}" for i in range(20)]
TEAMS_B = TEAMS_A[:17] + ["p1", "p2", "p3"]


def test_weight_fades_and_stops_at_k():
    assert R14.weight(True, 0) == 1.0
    assert R14.weight(True, 5) == pytest.approx(0.5)
    assert R14.weight(True, 10) == 0.0 and R14.weight(True, 30) == 0.0
    assert R14.weight(False, 0) == 0.0


def test_promoted_teams_from_previous_season_membership():
    prev = _season(2025, TEAMS_A)
    assert R14.promoted_teams(prev, TEAMS_B, pd.Timestamp("2026-08-01")) == {"p1", "p2", "p3"}
    # previous season missing -> never guess
    assert R14.promoted_teams(prev.iloc[:100], TEAMS_B, pd.Timestamp("2026-08-01")) == set()


def test_matches_played_counts_current_season_only():
    tr = pd.concat([_season(2025, TEAMS_A), _season(2026, TEAMS_B).iloc[:30]], ignore_index=True)
    n = R14.matches_played(tr, "p1", pd.Timestamp("2026-12-01"))
    cur = tr[pd.to_datetime(tr.Date) >= "2026-07-01"]
    assert n == int((cur.HomeTeam == "p1").sum() + (cur.AwayTeam == "p1").sum())
    assert R14.matches_played(tr, "t0", pd.Timestamp("2026-12-01")) < 38


def test_inert_challenger_equals_champion_exactly():
    p = [0.5, 0.3, 0.2]
    r = R14.challenger_1x2(champ.exact_markets, 1.5, 1.1, -0.08, 0.0, 0.0, p)
    assert r["p"] == p and r["adjusted"] is False


def test_delta_zero_reproduces_champion_markets():
    mk = champ.exact_markets(1.4, 1.2, -0.07)
    r = R14.challenger_1x2(champ.exact_markets, 1.4, 1.2, -0.07, 1.0, 0.0, [0, 0, 0], delta=0.0)
    assert np.allclose(r["p"], [mk["home"], mk["draw"], mk["away"]], atol=1e-12)


def test_promoted_home_side_is_weakened():
    p0 = champ.exact_markets(1.4, 1.2, -0.07)
    r = R14.challenger_1x2(champ.exact_markets, 1.4, 1.2, -0.07, 1.0, 0.0, [0, 0, 0])
    assert r["adjusted"] and r["p"][0] < p0["home"] and r["p"][2] > p0["away"]
    assert sum(r["p"]) == pytest.approx(1.0, abs=1e-12)
    assert r["expected_goals_home"] == pytest.approx(1.4 * np.exp(-0.05))
    assert r["expected_goals_away"] == pytest.approx(1.2 * np.exp(0.05))


def test_registry_entry_matches_module_and_preregistered_selection():
    reg = json.loads((ROOT / "config/model_registry.json").read_text())
    entry = {c["model_id"]: c for c in reg["challengers"]}[R14.MODEL_ID]
    assert entry["status"] == "active" and entry["parameters"] == {"delta": R14.DELTA, "K": R14.K}
    assert reg["champion"]["module_sha256"] == "4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a"
    res = ROOT / "results/stage16/r14_promoted_offset.json"
    if res.exists():
        sel = json.loads(res.read_text())["selected"]
        assert (sel["delta"], sel["K"]) == (R14.DELTA, R14.K)
