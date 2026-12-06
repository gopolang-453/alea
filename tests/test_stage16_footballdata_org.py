"""R05 second source: football-data.org claims beside the Wikipedia club pages."""
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from stages.stage16 import fixture_timing as timing
from stages.stage16 import footballdata_org as FD
from stages.stage9.prospective_ledger import ProspectiveLedger
from tests.test_stage16_kickoff_timing import box, fixtures_frame, page

UTC = timezone.utc
NOW = datetime(2026, 12, 1, 6, 0, tzinfo=UTC)


def _m(home, away, utc, status="TIMED", updated="2026-11-30T10:00:00Z", ft=None, mid=1):
    return {"id": mid, "utcDate": utc, "status": status, "lastUpdated": updated,
            "homeTeam": {"name": f"{home} FC"}, "awayTeam": {"name": f"{away} FC"},
            "score": {"fullTime": {"home": ft[0] if ft else None, "away": ft[1] if ft else None}}}


def _ev(wiki_time="15:00 [[Greenwich Mean Time|GMT]]"):
    fx = fixtures_frame([("2026-12-05T15:00:00Z", "arsenal", "chelsea")])
    pages = [page("arsenal", [box("Arsenal", "Chelsea", "5 December 2026", time=wiki_time)])]
    ev, _ = timing.build_evidence(fx, pages, now=NOW)
    return ev


def test_agreement_is_labelled_and_gate_unchanged():
    ev = _ev()
    w = FD.add_claims(ev, {"matches": [_m("Arsenal", "Chelsea", "2026-12-05T15:00:00Z")]}, now=NOW)
    e = ev[("arsenal", "chelsea")]
    assert w == [] and e.kickoff_agreed
    t, basis = e.earliest_plausible_kickoff()
    assert t == datetime(2026, 12, 5, 15, tzinfo=UTC) and basis == "wikipedia_club_agreed+fdorg_agreed"
    assert timing.forecast_gate(e, NOW, min_lead_hours=48).eligible


def test_disagreement_takes_earliest_and_is_flagged():
    ev = _ev()
    FD.add_claims(ev, {"matches": [_m("Arsenal", "Chelsea", "2026-12-04T20:00:00Z")]}, now=NOW)
    e = ev[("arsenal", "chelsea")]
    t, basis = e.earliest_plausible_kickoff()
    assert t == datetime(2026, 12, 4, 20, tzinfo=UTC) and basis == "wikipedia_club_disagree"


def test_postponed_blocks_forecast_and_future_records_are_refused():
    ev = _ev()
    w = FD.add_claims(ev, {"matches": [_m("Arsenal", "Chelsea", "2026-12-05T15:00:00Z", status="POSTPONED"),
                                       _m("Arsenal", "Chelsea", "2026-12-05T15:00:00Z",
                                          updated="2026-12-02T00:00:00Z", mid=2)]}, now=NOW)
    e = ev[("arsenal", "chelsea")]
    assert any("after run time" in x for x in w)
    assert e.status == "POSTPONED" and not e.status_agreed
    assert timing.forecast_gate(e, NOW, min_lead_hours=48).reason == "not_forecast_postponed"


def test_cancelled_and_unknown_fixture():
    ev = _ev()
    w = FD.add_claims(ev, {"matches": [_m("Arsenal", "Chelsea", "2026-12-05T15:00:00Z", status="CANCELLED"),
                                       _m("Everton", "Fulham", "2026-12-05T15:00:00Z", mid=3)]}, now=NOW)
    assert ev[("arsenal", "chelsea")].status == "CANCELLED"
    assert any("not in the fixture list" in x for x in w)


def test_played_kickoff_of_record_needs_both_sources():
    fx = fixtures_frame([("2026-11-28T15:00:00Z", "arsenal", "chelsea")])
    pages = [page("arsenal", [box("Arsenal", "Chelsea", "28 November 2026", score="2–1")])]
    ev, _ = timing.build_evidence(fx, pages, now=NOW)
    FD.add_claims(ev, {"matches": [_m("Arsenal", "Chelsea", "2026-11-28T17:30:00Z", status="FINISHED",
                                      ft=(2, 1))]}, now=NOW)
    e = ev[("arsenal", "chelsea")]
    assert e.played_kickoff_utc is None  # sources disagree -> no kickoff of record
    v = timing.timing_verdict(NOW - timedelta(days=5), e)
    assert v["verdict"] == "unverified"


def test_fdorg_claims_are_not_written_to_the_public_ledger(tmp_path):
    ev = _ev()
    FD.add_claims(ev, {"matches": [_m("Arsenal", "Chelsea", "2026-12-05T15:00:00Z")]}, now=NOW)
    with ProspectiveLedger(tmp_path / "l.sqlite") as led:
        timing.record_observations(led, "2026-27", ev, NOW, "r1")
        srcs = {r["source"] for r in led._conn.execute("SELECT source FROM schedule_observations")}
    assert "football-data.org" not in srcs
    snap = ev[("arsenal", "chelsea")].snapshot()
    assert snap["independent_sources"] == ["football-data.org"]
    assert all(c["source"] != "football-data.org" for c in snap["club_pages"])


def test_fetch_without_token_is_blocked(monkeypatch):
    monkeypatch.delenv("FOOTBALL_DATA_ORG_TOKEN", raising=False)
    with pytest.raises(FD.FootballDataOrgError, match="FOOTBALL_DATA_ORG_TOKEN"):
        FD.fetch(2026)


def test_pipeline_runs_without_token_and_logs_unavailable(tmp_path, monkeypatch):
    import json as _json
    from scripts import run_prospective_forecast as pipeline
    from tests.prospective_synth import argv, build
    monkeypatch.delenv("FOOTBALL_DATA_ORG_TOKEN", raising=False)
    env = build(tmp_path)
    assert pipeline.main(argv(env, "2026-11-10T12:00:00+00:00", "--init-ledger", "--fetch-football-data-org")) == 0
    with ProspectiveLedger(env["ledger"], create=False) as led:
        assert "football_data_org_unavailable" in {i["code"] for i in led.issues()}
        assert len(led.predictions()) == 10
    run = _json.loads(sorted((env["out"] / "runs").glob("run_*.json"))[-1].read_text())
    assert run["sources"]["football_data_org"]["status"] == "unavailable"
