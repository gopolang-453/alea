import numpy as np
import pandas as pd
import pytest

from experiments.alea30.draw_reliability import draw_reliability


def _frame():
    return pd.DataFrame({
        "period": ["final_holdout_2025-26"] * 4 + ["development_walk_forward"],
        "actual": ["D", "H", "D", "A", "D"],
        "dc_champion_H": [0.3, 0.5, 0.2, 0.4, 0.3],
        "dc_champion_D": [0.4, 0.2, 0.7, 0.3, 0.4],
        "dc_champion_A": [0.3, 0.3, 0.1, 0.3, 0.3],
    })


def test_draw_reliability_uses_requested_period_and_counts_bins():
    result = draw_reliability(_frame(), period="final_holdout_2025-26", bins=5)
    model = result["models"]["dc_champion"]
    assert result["n_matches"] == 4
    assert model["n"] == 4
    assert model["observed_draw_rate"] == pytest.approx(0.5)
    assert model["mean_predicted_draw"] == pytest.approx(0.4)
    assert sum(row["n"] for row in model["reliability_bins"]) == 4


def test_draw_reliability_reports_empty_bins_without_fake_values():
    result = draw_reliability(_frame(), period="final_holdout_2025-26", bins=10)
    bins = result["models"]["dc_champion"]["reliability_bins"]
    assert any(row["n"] == 0 and row["observed_draw_rate"] is None for row in bins)


def test_draw_reliability_rejects_non_normalised_probabilities():
    data = _frame()
    data.loc[0, "dc_champion_D"] = 0.9
    with pytest.raises(ValueError, match="sum to 1"):
        draw_reliability(data, period="final_holdout_2025-26")


def test_draw_reliability_rejects_missing_period():
    with pytest.raises(ValueError, match="no prediction rows"):
        draw_reliability(_frame(), period="missing")


def test_draw_reliability_rejects_invalid_bin_count():
    with pytest.raises(ValueError, match="bins"):
        draw_reliability(_frame(), bins=1)
