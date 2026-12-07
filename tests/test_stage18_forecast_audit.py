"""The independent forecast audit passes real pipeline output and catches each kind of corruption."""
import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import audit_forecasts  # noqa: E402
from scripts import run_prospective_forecast as pipeline  # noqa: E402
from stages.stage16.forecast_audit import audit_ledger, audit_row  # noqa: E402
from stages.stage9.prospective_ledger import ProspectiveLedger  # noqa: E402
from tests.prospective_synth import argv, build  # noqa: E402


@pytest.fixture(scope="module")
def env(tmp_path_factory):
    e = build(tmp_path_factory.mktemp("audit"))
    assert pipeline.main(argv(e, "2026-11-10T12:00:00+00:00", "--init-ledger")) == 0
    return e


@pytest.fixture()
def row(env):
    with ProspectiveLedger(env["ledger"], create=False) as led:
        return copy.deepcopy(led.predictions()[0])


def _edit(row, fn):
    pl = json.loads(row["payload_json"])
    fn(pl["extra"])
    row["payload_json"] = json.dumps(pl)
    return row


def test_pipeline_output_passes(env, tmp_path):
    v = audit_ledger(env["ledger"])
    assert v["ok"], v["failures"]
    assert v["champion_rows"] == v["champion_rows_with_grid"] == 10 and v["challenger_rows"] == 30
    assert audit_forecasts.main(["--ledger", str(env["ledger"]), "--report", str(tmp_path / "a.json")]) == 0


def test_clean_row_has_no_problems(row):
    assert audit_row(row) == []


def test_1x2_not_matching_grid(row):
    row["p_home"] += 0.01
    row["p_draw"] -= 0.01
    assert any(p.startswith("H ") for p in audit_row(row))


def test_1x2_not_summing_to_one(row):
    row["p_away"] += 1e-6
    assert any("1x2 sum" in p for p in audit_row(row))


def test_grid_not_normalised(row):
    _edit(row, lambda ex: ex["distribution"]["score_grid"][0].__setitem__(0, ex["distribution"]["score_grid"][0][0] + 1e-3))
    assert any("grid sum" in p for p in audit_row(row))


def test_xg_disagrees_with_distribution(row):
    _edit(row, lambda ex: ex["parameters"].__setitem__("lambda_home", ex["parameters"]["lambda_home"] + 0.01))
    probs = audit_row(row)
    assert any("grid means" in p for p in probs) and any("expected_goals_home" in p for p in probs)


def test_top5_wrong_order(row):
    def swap(ex):
        t = ex["top_scorelines"]
        t[0], t[4] = t[4], t[0]
    _edit(row, swap)
    assert any(p.startswith("top-") for p in audit_row(row))


def test_wrong_model_hash_or_parameters(row):
    _edit(row, lambda ex: ex["model"].__setitem__("module_sha256", "0" * 64))
    _edit(row, lambda ex: ex["model"]["parameters"].__setitem__("xi", 0.002))
    probs = audit_row(row)
    assert any("module sha" in p for p in probs) and any("parameter xi" in p for p in probs)


def test_post_kickoff_forecast_flagged(row):
    row["predicted_at"] = row["kickoff_at"]
    assert "predicted at or after kickoff" in audit_row(row)


def test_legacy_rows_without_grid_are_counted_not_failed(row):
    _edit(row, lambda ex: ex.pop("distribution"))
    assert audit_row(row) == []
