"""Stage 15 guard tests: ALEA-A02 (reg=0) and ALEA-A08 (no fitting path bypasses the strict gate)."""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import alea_predictor_v2_4_1 as dc  # noqa: E402


def _frame():
    teams = ["arsenal", "chelsea", "everton", "fulham"]
    rows, d = [], pd.Timestamp("2025-08-16")
    rng = np.random.default_rng(0)
    for k in range(6):
        for i, h in enumerate(teams):
            for j, a in enumerate(teams):
                if h != a:
                    rows.append({"Date": d + pd.Timedelta(days=7 * k + i), "HomeTeam": dc._team_name(h),
                                 "AwayTeam": dc._team_name(a), "FTHG": int(rng.poisson(1.5)), "FTAG": int(rng.poisson(1.1))})
    return pd.DataFrame(rows)


def test_A02_production_registry_never_runs_the_champion_unpenalised():
    reg = json.loads((ROOT / "config" / "model_registry.json").read_text())
    assert reg["champion"]["parameters"]["reg"] > 0


def test_A02_dev_tuning_grid_excludes_reg_zero():
    spec = importlib.util.spec_from_file_location("alea_dev", ROOT / "dev" / "alea_predictor_dev.py")
    src = (ROOT / "dev" / "alea_predictor_dev.py").read_text()
    assert "reg_candidates = [1.0, 3.0, 8.0]" in src


def test_A02_champion_default_grid_still_contains_zero_documented():
    """The frozen champion keeps reg=0 in its default tune grid (it may not be edited). This test pins the
    documented state so that a silent change to the frozen file is noticed; production uses fixed reg=1.0."""
    src = (ROOT / "alea_predictor_v2_4_1.py").read_text()
    assert "reg_candidates = [0.0, 1.0, 3.0, 8.0]" in src


@pytest.mark.parametrize("corrupt", ["negative", "self", "duplicate", "nan"])
def test_A08_fit_model_refuses_data_that_legacy_validate_data_only_warns_about(corrupt):
    f = _frame()
    if corrupt == "negative":
        f.loc[0, "FTHG"] = -1
    elif corrupt == "self":
        f.loc[0, "AwayTeam"] = f.loc[0, "HomeTeam"]
    elif corrupt == "duplicate":
        f = pd.concat([f, f.iloc[[0]]], ignore_index=True)
    else:
        f.loc[0, "FTAG"] = np.nan
    if corrupt != "nan":
        assert dc.validate_data(f)          # legacy helper only reports...
    with pytest.raises(dc.DataQualityError):  # ...but the strict gate refuses before any fitting
        dc.fit_model(f, as_of_date="2026-01-01", verbose=False)


def test_A08_legacy_validate_data_is_not_called_by_any_champion_fitting_path():
    src = (ROOT / "alea_predictor_v2_4_1.py").read_text()
    body = src.split("def validate_data(data):", 1)[1]
    assert "validate_data(" not in body
