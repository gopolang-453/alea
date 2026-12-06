"""Decision-time odds capture and the automated paper-trial step."""
import json
from datetime import datetime, timezone

import pandas as pd
import pytest

from scripts import paper_trial_auto as AUTO
from stages.stage16 import odds_capture as OC
from stages.stage16 import paper_trial as PT
from stages.stage9.prospective_ledger import ProspectiveLedger

UTC = timezone.utc
KO = datetime(2026, 12, 12, 15, 0, tzinfo=UTC)


def _event(home, away, commence, books):
    return {"id": f"{home}-{away}", "sport_key": "soccer_epl", "commence_time": commence,
            "home_team": home, "away_team": away, "bookmakers": books}


def _book(key, ts, h, d, a, home="Arsenal", away="Chelsea"):
    return {"key": key, "title": key, "last_update": ts,
            "markets": [{"key": "h2h", "last_update": ts,
                         "outcomes": [{"name": home, "price": h}, {"name": away, "price": a},
                                      {"name": "Draw", "price": d}]}]}


def _ledger(tmp_path, kickoff=KO, predicted=datetime(2026, 12, 8, 6, 0, tzinfo=UTC)):
    path = tmp_path / "ledger.sqlite"
    with ProspectiveLedger(path) as led:
        led.record_prediction(fixture_key="2026-12-12|arsenal|chelsea", predicted_at=predicted, kickoff_at=kickoff,
                              p_home=0.55, p_draw=0.25, p_away=0.20, model_version="alea-dc-v2.4.1")
    return path


def _odds(fetched="2026-12-08T07:00:00+00:00", ts="2026-12-08T06:55:00Z", commence="2026-12-12T15:00:00Z",
          prices=(2.2, 3.5, 3.6)):
    return {"fetched_at": fetched, "events": [_event("Arsenal", "Chelsea", commence,
                                                      [_book("bet365", ts, *prices), _book("pinnacle", ts, 2.15, 3.6, 3.8)])]}


def test_parse_prefers_sharp_book_and_uses_provider_timestamp():
    (p,) = OC.parse(_odds())
    assert p.bookmaker == "pinnacle" and p.odds == (2.15, 3.6, 3.8)
    assert p.observed_at == pd.Timestamp("2026-12-08T06:55:00Z") and (p.home, p.away) == ("arsenal", "chelsea")


def test_parse_drops_untimestamped_incomplete_and_future_prices():
    ev = _odds()
    ev["events"][0]["bookmakers"] = [
        {"key": "pinnacle", "markets": [{"key": "h2h", "outcomes": []}]},          # no timestamp
        _book("bet365", "2026-12-08T08:00:00Z", 2.2, 3.5, 3.6),                     # after fetch
        _book("williamhill", "2026-12-08T06:00:00Z", 2.2, None, 3.6)]               # incomplete
    assert OC.parse(ev) == []


def test_fetch_without_key_is_blocked(monkeypatch):
    monkeypatch.delenv("ODDS_API_KEY", raising=False)
    with pytest.raises(OC.OddsCaptureError, match="ODDS_API_KEY"):
        OC.fetch()


def test_auto_decides_once_settles_and_never_rewrites(tmp_path):
    led, store = _ledger(tmp_path), tmp_path / "pt.sqlite"
    now = pd.Timestamp("2026-12-08T07:00:00Z")
    rep = AUTO.run(ledger_path=led, store_path=store, odds=_odds(), now=now)
    assert len(rep["decisions_made"]) == 1 and rep["decisions_made"][0]["bet"]  # 0.55*2.15-1 = +0.18
    rep2 = AUTO.run(ledger_path=led, store_path=store, odds=_odds(prices=(5.0, 3.5, 1.5)), now=now)
    assert rep2["decisions_made"] == []                                            # a decision is never replaced
    with PT.PaperTrialStore(store) as st:
        (d,) = st.decisions()
        assert d["odds"] == 2.15 and d["decided_at"] >= d["predicted_at"] and d["decided_at"] < d["kickoff_utc"]
    # closing price observed 30 min before kickoff
    AUTO.run(ledger_path=led, store_path=store, now=pd.Timestamp("2026-12-12T14:40:00Z"),
             odds=_odds(fetched="2026-12-12T14:35:00+00:00", ts="2026-12-12T14:30:00Z"))
    with ProspectiveLedger(led) as l:
        l.record_outcome("2026-12-12|arsenal|chelsea", 2, 0, datetime(2026, 12, 12, 18, tzinfo=UTC))
    rep4 = AUTO.run(ledger_path=led, store_path=store, odds={"fetched_at": "2026-12-13T07:00:00+00:00", "events": []},
                    now=pd.Timestamp("2026-12-13T07:00:00Z"))
    assert rep4["settled"] == ["2026-12-12|arsenal|chelsea"]
    m = rep4["store"]["metrics"]
    assert m["n_bets"] == 1 and m["roi"] == pytest.approx(1.15)
    assert AUTO.run(ledger_path=led, store_path=store, odds={"fetched_at": "2026-12-14T07:00:00+00:00",
                                                              "events": []},
                    now=pd.Timestamp("2026-12-14T07:00:00Z"))["settled"] == []


def test_rescheduled_fixture_price_is_not_matched(tmp_path):
    led = _ledger(tmp_path)
    rep = AUTO.run(ledger_path=led, store_path=tmp_path / "pt.sqlite", now=pd.Timestamp("2026-12-08T07:00:00Z"),
                   odds=_odds(commence="2026-12-14T20:00:00Z"))
    assert rep["decisions_made"] == [] and rep["unmatched_prices"][0]["reason"].startswith("no ledger forecast with")
    assert rep["no_decision"]["2026-12-12|arsenal|chelsea"] == "no matching timestamped price in this run"


def test_no_decision_after_kickoff_or_for_settled(tmp_path):
    led = _ledger(tmp_path)
    rep = AUTO.run(ledger_path=led, store_path=tmp_path / "pt.sqlite", now=pd.Timestamp("2026-12-12T16:00:00Z"),
                   odds=_odds(fetched="2026-12-12T15:30:00+00:00", ts="2026-12-12T14:59:00Z"))
    assert rep["decisions_made"] == [] and "kickoff passed" in rep["no_decision"]["2026-12-12|arsenal|chelsea"]


def test_cli_blocked_without_key(tmp_path, monkeypatch):
    monkeypatch.delenv("ODDS_API_KEY", raising=False)
    led = _ledger(tmp_path)
    code = AUTO.main(["--ledger", str(led), "--store", str(tmp_path / "pt.sqlite"),
                      "--report", str(tmp_path / "r.json")])
    assert code == AUTO.BLOCKED and json.loads((tmp_path / "r.json").read_text())["status"] == "BLOCKED"


def test_append_only_verifier_and_public_summary_has_no_odds(tmp_path):
    import shutil
    import sqlite3
    led, store = _ledger(tmp_path), tmp_path / "pt.sqlite"
    rep = AUTO.run(ledger_path=led, store_path=store, odds=_odds(), now=pd.Timestamp("2026-12-08T07:00:00Z"))
    before = tmp_path / "before.sqlite"
    shutil.copy(store, before)
    assert AUTO.verify_append_only(before, store) == []
    con = sqlite3.connect(store)            # bypass the triggers to simulate tampering
    con.execute("DROP TRIGGER decisions_no_update")
    con.execute("UPDATE decisions SET odds = 9.9")
    con.commit(); con.close()
    assert AUTO.verify_append_only(before, store)
    text = json.dumps(AUTO.public_summary({**rep, "status": "ok"}))
    assert "2.15" not in text and "pinnacle" not in text and "odds_home" not in text
