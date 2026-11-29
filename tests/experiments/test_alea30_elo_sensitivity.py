import pytest

from experiments.alea30.elo_sensitivity import select_k_from_development


def test_k_selection_uses_development_metrics_only():
    grid = {
        "10.0": {"development": {"log_loss": 1.02, "brier": 0.62},
                 "final_holdout": {"log_loss": 0.80}},
        "20.0": {"development": {"log_loss": 0.99, "brier": 0.61},
                 "final_holdout": {"log_loss": 1.20}},
        "30.0": {"development": {"log_loss": 1.00, "brier": 0.60},
                 "final_holdout": {"log_loss": 0.70}},
    }
    assert select_k_from_development(grid) == 20.0


def test_k_selection_uses_brier_as_tie_breaker():
    grid = {
        "10.0": {"development": {"log_loss": 1.0, "brier": 0.62}},
        "20.0": {"development": {"log_loss": 1.0, "brier": 0.60}},
    }
    assert select_k_from_development(grid) == 20.0


def test_k_selection_rejects_empty_grid():
    with pytest.raises(ValueError, match="must not be empty"):
        select_k_from_development({})
