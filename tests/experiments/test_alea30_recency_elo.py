import pandas as pd
import pytest

from experiments.alea30.elo_sensitivity import EloConfig
from experiments.alea30.recency_elo import (
    recency_elo_features,
    select_half_life_from_development,
)
from stages.stage9.candidates import pre_match_features


def _results():
    return pd.DataFrame({
        "Date": ["2020-01-01"],
        "HomeTeam": ["alpha"],
        "AwayTeam": ["beta"],
        "FTHG": [2],
        "FTAG": [0],
        "available_at": [pd.Timestamp("2020-01-02T12:00:00Z")],
    })


def _query(day, cutoff):
    return pd.DataFrame({
        "Date": [day],
        "HomeTeam": ["alpha"],
        "AwayTeam": ["beta"],
        "cutoff_utc": [pd.Timestamp(cutoff)],
    })


def test_no_decay_matches_standard_elo_feature():
    results = _results()
    query = _query("2020-01-03", "2020-01-03T00:00:00Z")
    got = recency_elo_features(results, query, half_life_days=None)
    expected = pre_match_features(results, query, elo=EloConfig())
    assert got["elo_diff"].iloc[0] == pytest.approx(expected["elo_diff"].iloc[0])


def test_half_life_regresses_old_rating_deviation_toward_prior():
    results = _results()
    query = _query("2021-01-01", "2021-01-01T00:00:00Z")
    no_decay = recency_elo_features(results, query, half_life_days=None)["elo_diff"].iloc[0]
    one_year_half_life = recency_elo_features(results, query, half_life_days=365)["elo_diff"].iloc[0]
    assert 50 < one_year_half_life < no_decay


def test_result_is_not_used_before_available_at():
    results = _results()
    query = _query("2020-01-02", "2020-01-02T00:00:00Z")
    got = recency_elo_features(results, query, half_life_days=None)
    assert got["elo_diff"].iloc[0] == pytest.approx(50.0)


def test_invalid_half_life_is_rejected():
    with pytest.raises(ValueError, match="positive and finite"):
        recency_elo_features(_results(), _query("2021-01-01", "2021-01-01T00:00:00Z"), half_life_days=0)


def test_half_life_selection_uses_development_only():
    grid = {
        "none": {"development": {"log_loss": 0.98, "brier": 0.60}, "final_holdout": {"log_loss": 0.7}},
        "365": {"development": {"log_loss": 0.97, "brier": 0.61}, "final_holdout": {"log_loss": 1.3}},
        "730": {"development": {"log_loss": 0.975, "brier": 0.59}, "final_holdout": {"log_loss": 0.6}},
    }
    assert select_half_life_from_development(grid) == "365"
