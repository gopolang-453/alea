import json
import sqlite3

import numpy as np
import pandas as pd
import pytest

from stages.stage16 import metrics as M
from stages.stage16 import paper_trial as PT

PRED = {"p_home": 0.50, "p_draw": 0.25, "p_away": 0.25, "predicted_at": "2026-12-01T06:00:00+00:00"}
KO = "2026-12-05T15:00:00+00:00"


@pytest.fixture()
def store(tmp_path):
    with PT.PaperTrialStore(tmp_path / "pt.sqlite") as st:
        yield st


@pytest.fixture()
def rule():
    return PT.load_rule()


def test_rule_is_predeclared_and_hashed(rule):
    assert rule["min_edge"] == 0.05 and rule["declared_before_results"] is True
    assert len(rule["_sha256"]) == 64
    assert "forbidden" in rule["real_money"]


def test_select_bet_threshold_and_no_bet():
    s = PT.select_bet([0.5, 0.25, 0.25], [2.2, 3.4, 3.6], 0.05)
    assert s["selection"] == "H" and s["best_ev"] == pytest.approx(0.10)
    s = PT.select_bet([0.5, 0.25, 0.25], [1.9, 3.4, 3.6], 0.05)
    assert s["selection"] is None and "<" in s["reason"]
    with pytest.raises(PT.PaperTrialError):
        PT.select_bet([0.5, 0.25, 0.25], [1.0, 3.4, 3.6], 0.05)


def test_profit_and_drawdown():
    assert PT.profit("H", 2.5, "H") == pytest.approx(1.5)
    assert PT.profit("H", 2.5, "D") == -1.0
    assert PT.profit(None, None, "D") == 0.0
    assert PT.max_drawdown([1, -1, -1, 2, -3]) == pytest.approx(3.0)
    assert PT.max_drawdown([1, 1]) == 0.0


def test_timing_rules(store, rule):
    sid = store.add_odds("2026-12-05|a|b", "2026-12-02T10:00:00+00:00", "pre_decision", [2.2, 3.4, 3.6],
                         source="manual", bookmaker="x", now="2026-12-02T10:05:00+00:00")
    kw = dict(fixture_key="2026-12-05|a|b", prediction=PRED, kickoff_utc=KO, odds_snapshot_id=sid, rule=rule)
    with pytest.raises(PT.PaperTrialError, match="precedes the forecast"):
        store.decide(decided_at="2026-11-30T00:00:00+00:00", **kw)
    with pytest.raises(PT.PaperTrialError, match="before kickoff"):
        store.decide(decided_at="2026-12-05T15:00:00+00:00", **kw)
    with pytest.raises(PT.PaperTrialError, match="after the decision"):
        store.decide(decided_at="2026-12-02T09:00:00+00:00", **kw)
    with pytest.raises(PT.PaperTrialError, match="timezone"):
        store.decide(decided_at="2026-12-03T09:00:00", **kw)
    s = store.decide(decided_at="2026-12-03T09:00:00+00:00", **kw)
    assert s["selection"] == "H"
    with pytest.raises(PT.PaperTrialError, match="already exists"):
        store.decide(decided_at="2026-12-04T09:00:00+00:00", **kw)
    assert store.decisions()[0]["rule_sha256"] == rule["_sha256"]


def test_future_odds_and_wrong_fixture_rejected(store, rule):
    with pytest.raises(PT.PaperTrialError, match="future"):
        store.add_odds("k", "2026-12-03T00:00:00+00:00", "pre_decision", [2, 3, 4], source="m", bookmaker="x",
                       now="2026-12-02T00:00:00+00:00")
    sid = store.add_odds("other", "2026-12-02T00:00:00+00:00", "pre_decision", [2, 3, 4], source="m",
                         bookmaker="x", now="2026-12-02T00:00:00+00:00")
    with pytest.raises(PT.PaperTrialError, match="another fixture"):
        store.decide(fixture_key="k", prediction=PRED, kickoff_utc=KO, decided_at="2026-12-03T00:00:00+00:00",
                     odds_snapshot_id=sid, rule=rule)


def test_append_only_and_settlement(store, rule):
    sid = store.add_odds("k", "2026-12-02T00:00:00+00:00", "pre_decision", [2.2, 3.4, 3.6], source="m",
                         bookmaker="x", now="2026-12-02T00:00:00+00:00")
    cid = store.add_odds("k", "2026-12-05T14:59:00+00:00", "closing", [2.0, 3.5, 4.0], source="m",
                         bookmaker="x", now="2026-12-05T16:00:00+00:00")
    store.decide(fixture_key="k", prediction=PRED, kickoff_utc=KO, decided_at="2026-12-03T00:00:00+00:00",
                 odds_snapshot_id=sid, rule=rule)
    did = store.decisions()[0]["id"]
    with pytest.raises(PT.PaperTrialError, match="before kickoff"):
        store.settle(did, "H", "2026-12-05T14:00:00+00:00")
    assert store.settle(did, "H", "2026-12-05T18:00:00+00:00", cid) == pytest.approx(1.2)
    with pytest.raises(PT.PaperTrialError, match="already settled"):
        store.settle(did, "A", "2026-12-06T18:00:00+00:00")
    for sql in ("UPDATE decisions SET selection='A'", "DELETE FROM odds_snapshots", "UPDATE settlements SET profit=9"):
        with pytest.raises(sqlite3.DatabaseError, match="append-only"):
            store.con.execute(sql)
    rep = store.report()
    assert rep["metrics"]["n_bets"] == 1 and rep["metrics"]["clv_raw_mean"] == pytest.approx(0.10)


def test_no_bet_decisions_are_recorded(store, rule):
    sid = store.add_odds("k", "2026-12-02T00:00:00+00:00", "pre_decision", [1.8, 3.4, 3.6], source="m",
                         bookmaker="x", now="2026-12-02T00:00:00+00:00")
    s = store.decide(fixture_key="k", prediction=PRED, kickoff_utc=KO, decided_at="2026-12-03T00:00:00+00:00",
                     odds_snapshot_id=sid, rule=rule)
    assert s["selection"] is None
    rep = store.report()
    assert rep["decisions"] == 1 and rep["no_bet"] == 1 and rep["metrics"]["n_bets"] == 0


def test_bet_metrics_ci_method_switches_with_blocks():
    dates = pd.date_range("2026-08-01", periods=40, freq="7D").strftime("%Y-%m-%d")
    bets = pd.DataFrame({"date": dates, "selection": ["H"] * 40, "odds": [2.0] * 40,
                         "profit": [1.0, -1.0] * 20})
    r = PT.bet_metrics(bets)
    assert r["roi"] == 0.0 and r["ci_method"].startswith("iso_week_block")
    r2 = PT.bet_metrics(bets.iloc[:6])
    assert r2["ci_method"].startswith("iid_match")


def test_metrics_scores_basic():
    p = np.array([[0.6, 0.2, 0.2], [0.2, 0.2, 0.6]])
    out = M.scores(p, ["H", "A"], ["2026-12-01", "2026-12-08"])
    assert out["log_loss"] == pytest.approx(-np.log(0.6))
    assert out["accuracy"] == 1.0


def test_backtest_refuses_ci(monkeypatch):
    from scripts import paper_trial_backtest as bt
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert bt.main([]) == 2
