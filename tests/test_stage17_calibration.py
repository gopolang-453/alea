"""Stage 17 draw-calibration utilities."""
import numpy as np
import pytest

from stages.stage17 import calibration as C


def _probs(n=4000, seed=1):
    rng = np.random.default_rng(seed)
    a = rng.dirichlet([4, 2.5, 3], n)
    y = np.array([rng.choice(3, p=r) for r in a])
    return a, y


def test_with_draw_preserves_sum_and_home_away_ratio():
    p, _ = _probs(200)
    q = C.with_draw(p, np.full(200, 0.3))
    assert np.allclose(q.sum(1), 1)
    assert np.allclose(q[:, 1], 0.3)
    assert np.allclose(q[:, 0] / q[:, 2], p[:, 0] / p[:, 2])


def test_zero_corrections_are_identity():
    p, _ = _probs(100)
    assert np.allclose(C.draw_shift(p, 0.0), p)
    assert np.allclose(C.draw_platt(p, 0.0, 1.0), p)
    assert np.allclose(C.draw_floor(p, 0.0), p)


def test_draw_floor_only_raises():
    p, _ = _probs(500)
    q = C.draw_floor(p, 0.25)
    assert (q[:, 1] >= 0.25 - 1e-12).all()
    keep = p[:, 1] >= 0.25
    assert np.allclose(q[keep], p[keep])


def test_calibrated_forecast_has_intercept_zero_slope_one():
    p, y = _probs(20000, seed=3)
    for k in range(3):
        r = C.calibration_intercept_slope(p[:, k], y == k)
        assert abs(r["slope"] - 1) < 4 * r["slope_se"] + 0.02
        assert abs(r["intercept"]) < 4 * r["intercept_se"] + 0.02
        assert r["in_the_large_ci95"][0] < 0 < r["in_the_large_ci95"][1]


def test_underpredicted_draws_detected_and_shift_recovers():
    p, y = _probs(20000, seed=5)
    biased = C.draw_shift(p, -0.4)          # model whose draws are too low
    r = C.calibration_intercept_slope(biased[:, 1], y == 1)
    assert r["in_the_large"] < 0 and r["in_the_large_ci95"][1] < 0
    c = C.fit_draw_shift(biased, y)
    assert c == pytest.approx(0.4, abs=0.08)
    assert C.log_loss(C.draw_shift(biased, c), y).mean() < C.log_loss(biased, y).mean()


def test_overconfident_draw_slope_below_one():
    p, y = _probs(20000, seed=7)
    over = C.draw_platt(p, -0.3, 1.8)       # spreads logit(p_D): slope of truth on it < 1
    r = C.calibration_intercept_slope(over[:, 1], y == 1)
    assert r["slope"] < 0.8
    a, b = C.fit_draw_platt(over, y)
    assert b < 1


def test_poisson_binomial_matches_binomial():
    from math import comb
    r = C.poisson_binomial_tail(np.full(30, 0.25), 12)
    exact = sum(comb(30, k) * .25 ** k * .75 ** (30 - k) for k in range(12, 31))
    assert r["p_at_least"] == pytest.approx(exact, rel=1e-9)
    assert r["expected"] == pytest.approx(7.5)


def test_wilson_interval_10_of_30():
    lo, hi = C.wilson(10, 30)
    assert lo == pytest.approx(0.192, abs=0.002) and hi == pytest.approx(0.512, abs=0.002)


def test_block_ci_reproducible_and_wider_at_higher_level():
    import pandas as pd
    rng = np.random.default_rng(0)
    d = rng.normal(0, 1, 380)
    dates = pd.date_range("2024-08-17", periods=380, freq="D").repeat(1)[:380]
    a = C.block_ci(d, dates, 0.95); b = C.block_ci(d, dates, 0.95); c = C.block_ci(d, dates, 0.9875)
    assert a == b
    assert c["lo"] <= a["lo"] and c["hi"] >= a["hi"]


def _trial_report_module():
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "scripts" / "stage16_trial_report.py"
    spec = importlib.util.spec_from_file_location("stage16_trial_report", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_trial_report_class_calibration_counts_and_alarm():
    R = _trial_report_module()
    P = np.tile([0.5, 0.25, 0.25], (40, 1))
    calm = R.class_calibration(P, ["H"] * 20 + ["D"] * 10 + ["A"] * 10)
    assert calm["draw"]["observed"] == 10 and calm["draw"]["expected"] == pytest.approx(10)
    assert calm["home"]["predicted_as_argmax"] == 40 and calm["draw"]["predicted_as_argmax"] == 0
    assert not calm["draw_alarm"]
    hot = R.class_calibration(P, ["H"] * 10 + ["D"] * 25 + ["A"] * 5)
    assert hot["draw_alarm"] and hot["draw_count_test"]["two_sided"] < 0.01


def test_e17_preregistration_committed_rule_is_unchanged():
    import json
    from pathlib import Path
    pre = json.loads((Path(__file__).resolve().parents[1] / "experiments/stage17/E17_PREREGISTRATION.json").read_text())
    assert set(pre["candidates"]) == {"A_rho_fixed", "B_draw_shift", "C_draw_platt", "D_draw_floor"}
    assert "98.75%" in pre["acceptance_rule"] and pre["split"]["validation"] == ["2023-24", "2024-25"]
    assert "fitted" in pre["candidates"]["A_rho_fixed"]["grid"]["rho_star"]


def test_e17_rerun_reproduces_committed_decisions(tmp_path, monkeypatch):
    """Re-running the experiment gives the committed decisions and numbers."""
    import importlib.util
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    committed = json.loads((root / "results/stage17/e17_draw_calibration.json").read_text())
    spec = importlib.util.spec_from_file_location("e17", root / "experiments/stage17/e17_draw.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "OUT", tmp_path)
    mod.main()
    fresh = json.loads((tmp_path / "e17_draw_calibration.json").read_text())
    for k, e in committed["candidates"].items():
        assert fresh["candidates"][k]["decision"] == e["decision"]
        v, w = fresh["candidates"][k]["windows"]["validation"], e["windows"]["validation"]
        assert v["ll_diff"]["mean"] == pytest.approx(w["ll_diff"]["mean"], abs=1e-9)
        assert v["ll_diff"]["hi"] == pytest.approx(w["ll_diff"]["hi"], abs=1e-9)
