import pytest
from experiments.alea30.home_advantage import select_home_advantage_from_development

def test_selection_uses_development_only():
    grid={"25.0":{"development":{"log_loss":1.02,"brier":.62},"final_holdout":{"log_loss":.7}},"40.0":{"development":{"log_loss":.99,"brier":.61},"final_holdout":{"log_loss":1.2}}}
    assert select_home_advantage_from_development(grid)==40.0

def test_brier_is_development_tie_breaker():
    grid={"40.0":{"development":{"log_loss":1.0,"brier":.62}},"60.0":{"development":{"log_loss":1.0,"brier":.60}}}
    assert select_home_advantage_from_development(grid)==60.0

def test_empty_grid_rejected():
    with pytest.raises(ValueError,match="must not be empty"):
        select_home_advantage_from_development({})
