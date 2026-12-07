"""Stage 18 regression: a score seen while a match may still be in progress is never settled.

Defect: before this fix, settlement accepted any score present in the Wikipedia
results matrix, with no check that the match could have finished. An in-match
edit (a live score) could become the permanent, append-only outcome.
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import run_prospective_forecast as pipeline  # noqa: E402
from stages.stage16 import fixture_timing as T  # noqa: E402
from stages.stage9.prospective_ledger import ProspectiveLedger  # noqa: E402
from tests.prospective_synth import argv, build, write_wikipedia  # noqa: E402

UTC = timezone.utc
KO = datetime(2026, 12, 6, 16, 30, tzinfo=UTC)


def _claim(ko, status="PLAYED", basis="played", title="A"):
    return T.PageClaim(team="x", title=title, revid=1, revision_timestamp="2026-12-06T00:00:00Z",
                       kickoff_utc=ko, status=status, kickoff_basis=basis, score=(1, 1) if status == "PLAYED" else None)


def _ev(*claims, listing=datetime(2026, 12, 5, 15, 0, tzinfo=UTC)):
    return T.KickoffEvidence(home="tottenham", away="arsenal", listing_kickoff_utc=listing,
                             listing_basis="listing", claims=list(claims))


# ---------------------------------------------------------------- unit level

def test_settles_after_full_time_with_late_revision():
    ev = _ev(_claim(KO, title="A"), _claim(KO, title="B"))
    d = T.settlement_gate(ev, KO, KO + timedelta(hours=3), KO + timedelta(minutes=125))
    assert d.allowed and d.basis == "kickoff_of_record" and d.latest_kickoff_utc == KO


def test_deferred_while_match_may_be_in_progress():
    ev = _ev(_claim(KO, title="A"), _claim(KO, title="B"))
    d = T.settlement_gate(ev, KO, KO + timedelta(minutes=100), KO + timedelta(minutes=95))
    assert not d.allowed and d.reason == "settlement_deferred_match_may_be_in_progress"


def test_deferred_when_results_revision_predates_full_time():
    ev = _ev(_claim(KO, title="A"), _claim(KO, title="B"))
    d = T.settlement_gate(ev, KO, KO + timedelta(hours=5), KO + timedelta(minutes=70))
    assert not d.allowed and d.reason == "settlement_deferred_revision_before_full_time"


def test_deferred_without_revision_time():
    d = T.settlement_gate(_ev(), KO, KO + timedelta(hours=5), None)
    assert not d.allowed and d.reason == "settlement_deferred_no_revision_time"


@pytest.mark.parametrize("status", ["POSTPONED", "CANCELLED", "ABANDONED"])
def test_postponed_cancelled_abandoned_never_settle(status):
    ev = _ev(_claim(KO, status=status, basis="listing"))
    d = T.settlement_gate(ev, KO, KO + timedelta(days=3), KO + timedelta(days=2))
    assert not d.allowed and d.reason == f"settlement_blocked_{status.lower()}"


def test_uses_latest_time_when_pages_disagree():
    early, late = KO, KO + timedelta(minutes=30)
    ev = _ev(_claim(early, title="A"), _claim(late, title="B"))
    assert ev.played_kickoff_utc is None
    latest, basis = T.latest_plausible_kickoff(ev, early)
    assert latest == late and basis == "latest_source_time"
    # 2h40 after the earlier time is only 2h10 after the later one: defer.
    d = T.settlement_gate(ev, early, early + timedelta(minutes=160), early + timedelta(minutes=155))
    assert not d.allowed


def test_without_page_times_uses_later_of_listing_and_recorded_kickoff():
    listing = datetime(2026, 12, 12, 15, 0, tzinfo=UTC)
    recorded = datetime(2026, 12, 14, 20, 0, tzinfo=UTC)   # moved to Monday night
    latest, basis = T.latest_plausible_kickoff(_ev(listing=listing), recorded)
    assert latest == recorded and basis == "latest_listing_or_recorded"
    assert T.latest_plausible_kickoff(None, None) == (None, "none")
    assert T.settlement_gate(None, None, KO, KO).reason == "settlement_blocked_no_kickoff"


# ------------------------------------------------------------ pipeline level

def _latest_run(env):
    return json.loads(sorted((env["out"] / "runs").glob("run_*.json"))[-1].read_text())


def test_pipeline_never_settles_a_live_score(tmp_path):
    env = build(tmp_path / "league")
    # Round index 13 is forecast before it starts (kickoff 14 Nov 15:00 UTC).
    assert pipeline.main(argv(env, "2026-11-10T12:00:00+00:00", "--init-ledger")) == 0
    with ProspectiveLedger(env["ledger"], create=False) as led:
        round13 = sorted(p["fixture_key"] for p in led.predictions())
        before = {p["fixture_key"]: p["payload_json"] for p in led.predictions()}
    assert len(round13) == 10
    target = next((h, a) for (h, a), (_, _, r) in env["results"].items() if r == 13)
    final = env["results"][target][:2]
    live = (final[0] + 1, final[1])                         # an in-match score that later changes

    # 15:55 UTC: a live edit is on the page; the match is in progress.
    write_wikipedia(env, played_rounds=14, overrides={target: live}, revid=2001, timestamp="2026-11-14T15:50:00Z")
    assert pipeline.main(argv(env, "2026-11-14T15:55:00+00:00")) == 0
    run = _latest_run(env)
    assert run["outcomes_settled"] == []
    assert {d["reason"] for d in run["settlement_deferred"]} == {"settlement_deferred_match_may_be_in_progress"}
    assert len(run["settlement_deferred"]) == 10
    report = (env["out"] / "report.md").read_text()
    assert "ALEA LIVE FORECAST REPORT" in report
    assert "| Settlement deferred | 10 (settlement_deferred_match_may_be_in_progress: 10) |" in report
    assert "| Newly settled | 0 |" in report and "prospective-ledger" in report

    # 18:00 UTC (3 h after kickoff) but the page has not been edited since 16:40: still deferred.
    write_wikipedia(env, played_rounds=14, overrides={target: live}, revid=2002, timestamp="2026-11-14T16:40:00Z")
    assert pipeline.main(argv(env, "2026-11-14T18:00:00+00:00")) == 0
    run = _latest_run(env)
    assert run["outcomes_settled"] == []
    assert {d["reason"] for d in run["settlement_deferred"]} == {"settlement_deferred_revision_before_full_time"}

    # 19:00 UTC with a post-full-time revision carrying the final score: settled correctly, once.
    write_wikipedia(env, played_rounds=14, revid=2003, timestamp="2026-11-14T17:20:00Z")
    assert pipeline.main(argv(env, "2026-11-14T19:00:00+00:00")) == 0
    run = _latest_run(env)
    assert sorted(run["outcomes_settled"]) == round13 and run["settlement_conflicts"] == []
    with ProspectiveLedger(env["ledger"], create=False) as led:
        for k in round13:
            assert led.get_outcome(k) is not None
        tkey = next(k for k in round13 if led.get_outcome(k) and
                    (led.get_outcome(k)["home_goals"], led.get_outcome(k)["away_goals"]) == final)
        assert tkey
        # the live score was never stored, as an observation or as an outcome
        assert not [o for o in led.observations() if (o["home_goals"], o["away_goals"]) == live
                    and o["fixture_key"] == tkey]
        after = {p["fixture_key"]: p["payload_json"] for p in led.predictions()}
        assert {k: after[k] for k in before} == before   # original forecasts byte-identical
        codes = {i["code"] for i in led.issues()}
        assert {"settlement_deferred_match_may_be_in_progress",
                "settlement_deferred_revision_before_full_time"} <= codes
    # A repeat run settles nothing new (no duplicate settlement).
    assert pipeline.main(argv(env, "2026-11-14T20:00:00+00:00")) == 0
    assert _latest_run(env)["outcomes_settled"] == []
    # A settled fixture seen again on a revision that predates full time is neither
    # re-observed nor reported as a pending deferral.
    with ProspectiveLedger(env["ledger"], create=False) as led:
        n_obs = len(led.observations())
    write_wikipedia(env, played_rounds=14, revid=2004, timestamp="2026-11-14T16:30:00Z")
    assert pipeline.main(argv(env, "2026-11-14T21:00:00+00:00")) == 0
    run = _latest_run(env)
    assert run["outcomes_settled"] == [] and run["settlement_deferred"] == []
    with ProspectiveLedger(env["ledger"], create=False) as led:
        assert len(led.observations()) == n_obs


def test_results_source_timeout_fails_closed_without_touching_ledger(tmp_path, monkeypatch):
    env = build(tmp_path / "league")
    assert pipeline.main(argv(env, "2026-11-10T12:00:00+00:00", "--init-ledger")) == 0
    with ProspectiveLedger(env["ledger"], create=False) as led:
        before = (led.fingerprint(), led.challenger_fingerprint(), len(led.observations()))

    def timeout(*a, **k):
        raise TimeoutError("simulated Wikipedia API timeout")
    monkeypatch.setattr(pipeline, "fetch_wikipedia_snapshot", timeout)
    code = pipeline.main(argv(env, "2026-11-14T19:00:00+00:00", "--fetch-wikipedia"))
    assert code != 0
    with ProspectiveLedger(env["ledger"], create=False) as led:
        assert (led.fingerprint(), led.challenger_fingerprint(), len(led.observations())) == before
        assert all(led.get_outcome(p["fixture_key"]) is None for p in led.predictions())
    # Recovery: the next run with a good snapshot settles normally, exactly once.
    write_wikipedia(env, played_rounds=14, revid=3001, timestamp="2026-11-14T17:30:00Z")
    assert pipeline.main(argv(env, "2026-11-14T19:30:00+00:00")) == 0
    assert len(_latest_run(env)["outcomes_settled"]) == 10
    assert pipeline.main(argv(env, "2026-11-14T19:45:00+00:00")) == 0
    assert _latest_run(env)["outcomes_settled"] == []
