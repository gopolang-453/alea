"""Stage 15 temporal-leakage regression tests (ALEA_TEMPORAL_LEAKAGE_REPORT.md, L-01..L-05).

Tests that need git-ignored local data skip cleanly when it is absent (e.g. CI).
"""
import json
import sqlite3
import sys
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

STORE = ROOT / "data" / "alea_openfootball.sqlite"
RAW_1920 = ROOT / "data" / "raw" / "openfootball" / "2019-20.json"
STAGE9 = ROOT / "results" / "stage9_mle" / "predictions.csv"


@pytest.mark.skipif(not STORE.exists(), reason="local store not present")
def test_L01_every_stored_result_becomes_available_after_its_match_day():
    con = sqlite3.connect(STORE)
    bad = 0
    for _, available_at, payload in con.execute("SELECT fixture_key, available_at, payload_json FROM records WHERE kind='result'"):
        played = date.fromisoformat(json.loads(payload)["date"][:10])
        if datetime.fromisoformat(available_at).date() <= played:
            bad += 1
    assert bad == 0


@pytest.mark.skipif(not STORE.exists(), reason="local store not present")
def test_L02_store_has_no_2019_20_match_dated_before_the_season():
    con = sqlite3.connect(STORE)
    early = [k for (k,) in con.execute("SELECT fixture_key FROM records WHERE kind='result'") if k[:7] == "2019-07"]
    assert early == []


@pytest.mark.skipif(not RAW_1920.exists(), reason="raw 2019-20 OpenFootball file not present")
def test_L03_uncorrected_upstream_2019_20_dates_are_rejected_by_the_season_window_gate():
    """Upstream lists the 66 post-restart fixtures as July 2019. Loaded naively (as the champion's
    own load_from_openfootball does), they would sit *before* the season and leak July-2020
    results into any 2019-20 backtest. The Stage 9 validator must refuse such a frame."""
    from run_stage9_mle_backtest import validate_historical_dataset
    raw = json.loads(RAW_1920.read_text())
    rows = []
    for m in raw["matches"]:
        ft = m.get("score", {}).get("ft")
        rows.append({"Date": pd.Timestamp(m["date"]), "Season": "2019-20", "HomeTeam": m["team1"], "AwayTeam": m["team2"],
                     "FTHG": ft[0], "FTAG": ft[1], "available_at": "2020-08-01T00:00:00+00:00"})
    frame = pd.DataFrame(rows)
    assert (frame.Date < "2019-08-01").sum() == 66
    with pytest.raises(ValueError, match="outside"):
        validate_historical_dataset(frame)


@pytest.mark.skipif(not STAGE9.exists(), reason="Stage 9 predictions not present")
def test_L04_every_committed_backtest_forecast_was_trained_only_on_earlier_matches():
    p = pd.read_csv(STAGE9, parse_dates=["date", "training_cutoff", "training_data_through"])
    assert (p.training_data_through < p.date).all()
    assert (p.training_cutoff <= p.date).all()
    assert (p.training_data_through < p.training_cutoff).all()


def test_L05_odds_information_date_never_after_kickoff():
    import alea_predictor_v2_4_1 as dc
    for d in pd.date_range("2024-08-01", "2024-09-30"):
        info = pd.Timestamp(dc.odds_information_date(d))
        assert info <= d
