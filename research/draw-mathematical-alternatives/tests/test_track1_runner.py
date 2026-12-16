import numpy as np
import pytest

from experiments.run_track1 import (
    SQLiteResearchDataAdapter,
    _candidate_probs,
    _fit_dependence,
    outcome_code,
)


def test_outcome_code_uses_home_draw_away_order():
    assert outcome_code(2, 1) == 0
    assert outcome_code(1, 1) == 1
    assert outcome_code(0, 1) == 2


@pytest.mark.parametrize("model", ["A", "B"])
def test_candidate_probabilities_are_valid(model):
    p = _candidate_probs(1.55, 1.10, 0.12, model, p=0.08)
    assert p.shape == (3,)
    assert np.all(np.isfinite(p))
    assert np.all(p >= 0)
    assert p.sum() == pytest.approx(1.0, abs=1e-12)


def test_dependence_estimator_uses_documented_warmup_defaults():
    kappa_a, kappa_b, p = _fit_dependence([])
    assert kappa_a == pytest.approx(0.05)
    assert kappa_b == pytest.approx(0.05)
    assert p == pytest.approx(0.05)


def test_sqlite_adapter_requires_database_path():
    adapter = SQLiteResearchDataAdapter("/tmp/alea.sqlite")
    assert adapter.database_path == "/tmp/alea.sqlite"
