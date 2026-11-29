import pandas as pd
import pytest

from experiments.alea30.draw_reliability_seasons import draw_reliability_by_season


def _frame():
    return pd.DataFrame({
        "period": ["development_walk_forward"] * 4 + ["final_holdout_2025-26"] * 2,
        "season": ["2023-24"] * 4 + ["2025-26"] * 2,
        "actual": ["D", "H", "A", "D", "H", "D"],
        "dc_champion_H": [0.3, 0.5, 0.4, 0.2, 0.5, 0.3],
        "dc_champion_D": [0.4, 0.2, 0.3, 0.6, 0.2, 0.4],
        "dc_champion_A": [0.3, 0.3, 0.3, 0.2, 0.3, 0.3],
    })


def test_season_diagnostic_keeps_seasons_separate_and_counts_rows():
    result = draw_reliability_by_season(_frame(), bins=5)
    assert result["source_rows"] == 6
    assert result["season_count"] == 2
    assert result["seasons"]["2023-24"]["n_matches"] == 4
    assert result["seasons"]["2025-26"]["n_matches"] == 2
    assert result["seasons"]["2025-26"]["period_labels"] == ["final_holdout_2025-26"]


def test_season_diagnostic_rejects_missing_season_column():
    data = _frame().drop(columns=["season"])
    with pytest.raises(ValueError, match="season"):
        draw_reliability_by_season(data)


def test_season_diagnostic_rejects_missing_season_values():
    data = _frame()
    data.loc[0, "season"] = None
    with pytest.raises(ValueError, match="must not be missing"):
        draw_reliability_by_season(data)


def test_season_diagnostic_accepts_six_decimal_export_rounding():
    data = _frame()
    data.loc[0, ["dc_champion_H", "dc_champion_D", "dc_champion_A"]] = [0.284684, 0.218410, 0.496905]
    result = draw_reliability_by_season(data)
    assert result["seasons"]["2023-24"]["n_matches"] == 4
