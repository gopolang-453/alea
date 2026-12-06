"""Stage 16 R06 payload v2, repeat-forecast protection, V14 blocking, grid consistency."""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.run_stage9_mle_backtest import load_model_module  # noqa: E402
from stages.stage16.payload import champion_payload_v2, grid_consistency, payload_version  # noqa: E402
from stages.stage16.v14_challenger import ChallengerBlocked, V14_CONFIG, config_sha256, require_active  # noqa: E402
from stages.stage9.prospective_ledger import LedgerError, ProspectiveLedger  # noqa: E402

UTC = timezone.utc
REGISTRY = json.loads((ROOT / "config/model_registry.json").read_text())
CHAMPION_SHA = "4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a"


@pytest.fixture(scope="module")
def model():
    return load_model_module("v2.4.1")


def _params(model, rho=-0.08):
    teams = ["a", "b", "c", "d"]
    att = dict(zip(teams, [0.25, 0.05, -0.1, -0.2]))
    dfn = dict(zip(teams, [-0.2, 0.0, 0.1, 0.1]))
    return {"teams": teams, "attack": att, "defence": dfn, "home_adv": 0.25, "rho": rho,
            "model_version": model.MODEL_VERSION}


def _payload(model, params, home, away):
    pred = model.predict(params, home, away, allow_new_teams=True)
    mk = pred["markets"]
    p = [mk["home"], mk["draw"], mk["away"]]
    return p, champion_payload_v2(
        model, params, home, away, p_1x2=p, registry_champion=REGISTRY["champion"], training_matches=100,
        training_sha256="0" * 64, training_cutoff="2026-12-06", newest_training_date="2026-12-05",
        recent_matches={home: 20, away: 3}, match_id=f"2026-27|{home}|{away}", season="2026-27",
        schedule={"timing_basis": "wikipedia_club_agreed"}, warnings=[])


@pytest.mark.parametrize("pair", [("a", "d"), ("d", "a"), ("b", "c"), ("a", "promoted")])
def test_grid_consistent_with_exact_1x2(model, pair):
    params = _params(model)
    p, extra = _payload(model, params, *pair)
    g = grid_consistency(extra, p)
    # Grid sums differ from the exact (full-distribution) 1X2 only by the omitted tail
    assert g["max_abs_diff"] <= g["tail"] + 1e-12
    assert abs(extra["distribution"]["grid_sum"] + extra["distribution"]["omitted_tail_mass"] - 1) < 1e-12
    grid = np.asarray(extra["distribution"]["score_grid"])
    assert grid.shape == (16, 16) and (grid >= 0).all()
    # Top scorelines in predict() are the largest grid cells
    pred = model.predict(params, *pair, allow_new_teams=True)
    h, a = map(int, pred["top_scores"][0][0].split("-"))
    assert grid[h, a] == pytest.approx(grid.max())
    assert extra["parameters"]["lambda_home"] == pytest.approx(pred["lambda_home"], abs=5e-4)


def test_payload_records_identity_warnings_and_no_market(model):
    _, extra = _payload(model, _params(model), "a", "promoted")
    assert extra["payload_schema_version"] == 2 and extra["designation"] == "champion"
    assert extra["model"]["module_sha256"] == CHAMPION_SHA
    assert extra["confidence"]["prior_only_teams"] == ["promoted"]
    assert any("league-average prior" in w for w in extra["warnings"])
    assert any("only 3 league matches" in w for w in extra["warnings"])
    assert extra["market"] == {"available": False, "odds": None, "reason": extra["market"]["reason"]}
    assert 0 < extra["confidence"]["entropy_bits"] < np.log2(3)


def test_payload_version_reads_legacy_rows():
    assert payload_version({"extra": {"xi": 0.0018}}) == 1
    assert payload_version({"extra": {"payload_schema_version": 2}}) == 2
    assert payload_version({}) == 1


def test_repeated_forecast_cannot_silently_replace(tmp_path, model):
    led = ProspectiveLedger(tmp_path / "l.sqlite")
    ko = datetime(2026, 12, 12, 15, tzinfo=UTC)
    _, extra = _payload(model, _params(model), "a", "b")
    kw = dict(fixture_key="2026-12-12|a|b", predicted_at=ko - timedelta(days=3), kickoff_at=ko,
              p_home=0.5, p_draw=0.3, p_away=0.2, model_version="alea-dc-v2.4.1", extra=extra)
    assert led.record_prediction(**kw) is True
    assert led.record_prediction(**kw) is False                 # identical repeat: no-op
    fp = led.fingerprint()
    changed = dict(extra, warnings=["different"])
    with pytest.raises(LedgerError):
        led.record_prediction(**{**kw, "extra": changed})       # different payload: refused
    with pytest.raises(LedgerError):
        led.record_prediction(**{**kw, "p_home": 0.6, "p_away": 0.1})
    with pytest.raises(LedgerError):                            # same match under a new date key
        led.record_prediction(**{**kw, "fixture_key": "2026-12-13|a|b"})
    assert led.fingerprint() == fp and len(led.predictions()) == 1
    led.close()


def test_v1_and_v2_rows_coexist_and_evaluate(tmp_path, model):
    from stages.stage9.prospective_evaluation import evaluate_ledger
    led = ProspectiveLedger(tmp_path / "l.sqlite")
    ko = datetime(2026, 12, 12, 15, tzinfo=UTC)
    led.record_prediction(fixture_key="2026-12-12|a|b", predicted_at=ko - timedelta(days=3), kickoff_at=ko,
                          p_home=0.5, p_draw=0.3, p_away=0.2, model_version="alea-dc-v2.4.1",
                          extra={"xi": 0.0018, "training_matches": 100})
    _, extra = _payload(model, _params(model), "c", "d")
    led.record_prediction(fixture_key="2026-12-12|c|d", predicted_at=ko - timedelta(days=3), kickoff_at=ko,
                          p_home=0.4, p_draw=0.3, p_away=0.3, model_version="alea-dc-v2.4.1", extra=extra)
    for key, (h, a) in (("2026-12-12|a|b", (1, 0)), ("2026-12-12|c|d", (0, 0))):
        led.record_outcome(key, h, a, recorded_at=ko + timedelta(hours=3))
    ev = evaluate_ledger(led, REGISTRY, ko + timedelta(days=1))
    assert ev["champion"]["n"] == 2
    led.close()


# ------------------------------------------------------------------- V14
def test_v14_is_registered_blocked_and_never_active():
    pending = {c["model_id"]: c for c in REGISTRY.get("pending_challengers", [])}
    entry = pending[V14_CONFIG["model_id"]]
    assert entry["status"] == "blocked_licence" and entry["licensed_shot_source"] is None
    assert entry["config_sha256"] == config_sha256() == config_sha256(entry["config"])
    assert V14_CONFIG["model_id"] not in {c["model_id"] for c in REGISTRY["challengers"]}
    with pytest.raises(ChallengerBlocked):
        require_active(REGISTRY)


def test_v14_activation_needs_licence_and_matching_config():
    reg = json.loads(json.dumps(REGISTRY))
    entry = reg["pending_challengers"][0]
    entry["status"] = "active"
    with pytest.raises(ChallengerBlocked, match="licensed"):
        require_active(reg)
    entry["licensed_shot_source"] = "example"
    entry["config_sha256"] = "0" * 64
    with pytest.raises(ChallengerBlocked, match="hash"):
        require_active(reg)
    entry["config_sha256"] = config_sha256()
    assert require_active(reg)["model_id"] == V14_CONFIG["model_id"]


def test_pipeline_ignores_non_active_challengers():
    src = (ROOT / "scripts/run_prospective_forecast.py").read_text()
    assert 'c.get("status", "active") == "active"' in src


def test_champion_file_unchanged():
    from stages.stage12.reliability import sha256_file
    assert sha256_file(ROOT / "alea_predictor_v2_4_1.py") == CHAMPION_SHA == REGISTRY["champion"]["module_sha256"]
