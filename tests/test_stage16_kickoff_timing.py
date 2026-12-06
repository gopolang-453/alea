"""Stage 16 R05: kickoff evidence, reschedule detection and timing gates."""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import run_prospective_forecast as pipeline  # noqa: E402
from stages.stage16 import fixture_timing as timing  # noqa: E402
from stages.stage16.club_schedules import league_boxes, parse_club_page  # noqa: E402
from stages.stage9.prospective_ledger import LedgerError, ProspectiveLedger  # noqa: E402
from tests.prospective_synth import TEAMS, WIKI_NAMES, argv, build, round_kickoff  # noqa: E402

UTC = timezone.utc


def box(home, away, date, time="15:00 [[Greenwich Mean Time|GMT]]", score=""):
    return (f"{{{{Football box collapsible\n| round = 1\n| date = {date}\n| time = {time}\n"
            f"| team1 = [[{home} F.C.|{home}]]\n| score = {score}\n| team2 = [[{away} F.C.|{away}]]\n"
            f"| stadium = X\n}}}}")


def page(team, boxes, *, revid=1, ts="2026-11-01T00:00:00Z", section="Premier League"):
    text = f"==Competitions==\n==={section}===\n====Matches====\n" + "\n".join(boxes) + "\n===FA Cup===\n"
    return parse_club_page(text, team=team, title=f"2026–27 {team} season", revid=revid, revision_timestamp=ts)


def fixtures_frame(rows):
    return pd.DataFrame([{"kickoff_utc": pd.Timestamp(k), "home": h, "away": a} for k, h, a in rows])


# ------------------------------------------------------------------ parser
def test_parser_statuses_bases_and_zone_labels():
    p = page("arsenal", [
        box("Arsenal", "Chelsea", "28 November 2026", score="2–1"),
        box("Arsenal", "Fulham", "5 December 2026", time="17:30 [[British Summer Time|BST]]"),
        box("Arsenal", "Everton", "12 December 2026", score="P–P"),
        box("Arsenal", "Liverpool", "19 December 2026", score="Cancelled"),
        box("Arsenal", "Brentford", "26 December 2026", time=""),
    ])
    by = {b.away: b for b in p.boxes}
    assert by["chelsea"].status == "PLAYED" and by["chelsea"].kickoff_basis == "played"
    assert by["chelsea"].kickoff_utc == datetime(2026, 11, 28, 15, tzinfo=UTC) and by["chelsea"].score == (2, 1)
    assert by["fulham"].status == "SCHEDULED" and by["fulham"].kickoff_basis == "listing"
    assert by["fulham"].warnings  # BST label in December is flagged, local time kept
    assert by["everton"].status == "POSTPONED"
    assert by["liverpool"].status == "CANCELLED"
    assert by["brentford"].kickoff_basis == "listing_date_only" and by["brentford"].kickoff_utc is None


def test_summer_time_conversion_and_other_competitions_ignored():
    p = page("arsenal", [box("Arsenal", "Chelsea", "22 August 2026", time="12:30 BST")])
    assert p.boxes[0].kickoff_utc == datetime(2026, 8, 22, 11, 30, tzinfo=UTC)
    cup = page("arsenal", [box("Arsenal", "Chelsea", "22 August 2026")], section="EFL Cup")
    assert league_boxes(cup, {"arsenal", "chelsea"}) == []


# --------------------------------------------------------------- evidence
LISTED = datetime(2026, 12, 5, 15, tzinfo=UTC)


def _evidence(home_time, away_time=None, *, score="", now=None):
    fx = fixtures_frame([(LISTED, "arsenal", "chelsea")])
    pages = [page("arsenal", [box("Arsenal", "Chelsea", home_time[0], time=home_time[1], score=score)])]
    if away_time is not None:
        pages.append(page("chelsea", [box("Arsenal", "Chelsea", away_time[0], time=away_time[1], score=score)]))
    ev, warnings = timing.build_evidence(fx, pages, now=now)
    return ev[("arsenal", "chelsea")], warnings


def test_unchanged_fixture_agreed_and_eligible():
    ev, _ = _evidence(("5 December 2026", "15:00 GMT"), ("5 December 2026", "15:00 GMT"))
    earliest, basis = ev.earliest_plausible_kickoff()
    assert earliest == LISTED and basis == "wikipedia_club_agreed"
    g = timing.forecast_gate(ev, LISTED - timedelta(hours=72), min_lead_hours=48)
    assert g.eligible
    assert not timing.forecast_gate(ev, LISTED - timedelta(hours=47), min_lead_hours=48).eligible


def test_moved_earlier_uses_earliest_time_for_gate():
    ev, _ = _evidence(("4 December 2026", "20:00 GMT"), ("4 December 2026", "20:00 GMT"))
    earliest, basis = ev.earliest_plausible_kickoff()
    assert earliest == datetime(2026, 12, 4, 20, tzinfo=UTC)
    # 50 h before the listed kickoff but only 31 h before the real one -> refused
    g = timing.forecast_gate(ev, LISTED - timedelta(hours=50), min_lead_hours=48)
    assert not g.eligible and g.reason == "too_close_to_kickoff"


def test_postponed_and_played_are_never_forecast():
    ev, _ = _evidence(("5 December 2026", "15:00 GMT"), score="P–P")
    assert timing.forecast_gate(ev, LISTED - timedelta(days=5), min_lead_hours=48).reason == "not_forecast_postponed"
    ev, _ = _evidence(("5 December 2026", "15:00 GMT"), score="1–0")
    assert timing.forecast_gate(ev, LISTED - timedelta(days=5), min_lead_hours=48).reason == "already_played"


def test_no_evidence_at_all_is_unverifiable():
    ev = timing.KickoffEvidence("arsenal", "chelsea", None, "listing")
    assert timing.forecast_gate(ev, LISTED, min_lead_hours=48).reason == "timing_unverifiable"


def test_listing_only_uses_window_assumption_and_can_be_required():
    ev, _ = _evidence(("5 December 2026", "15:00 GMT"))
    ev.claims.clear()
    earliest, basis = ev.earliest_plausible_kickoff()
    assert basis == "listing_window_assumption"
    assert earliest == datetime(2026, 12, 4, 18, tzinfo=UTC)
    assert timing.forecast_gate(ev, LISTED - timedelta(days=3), min_lead_hours=48).eligible
    g = timing.forecast_gate(ev, LISTED - timedelta(days=3), min_lead_hours=48, require_source=True)
    assert not g.eligible and g.reason == "timing_unverifiable_no_source_time"


def test_revision_newer_than_run_is_ignored():
    ev, warnings = _evidence(("5 December 2026", "15:00 GMT"), now=datetime(2026, 10, 1, tzinfo=UTC))
    assert ev.claims == [] and warnings


def test_timing_verdicts():
    ev, _ = _evidence(("5 December 2026", "15:00 GMT"), ("5 December 2026", "15:00 GMT"), score="1–1")
    assert timing.timing_verdict(LISTED - timedelta(hours=80), ev)["verdict"] == "verified"
    assert timing.timing_verdict(LISTED + timedelta(minutes=1), ev)["verdict"] == "violated"
    ev, _ = _evidence(("5 December 2026", "15:00 GMT"), ("5 December 2026", "15:30 GMT"), score="1–1")
    v = timing.timing_verdict(LISTED - timedelta(hours=80), ev)
    assert v["verdict"] == "unverified" and "disagree" in v["reason"]


# ------------------------------------------------- ledger events (append-only)
def _ledger_with_forecast(tmp_path, predicted_at=LISTED - timedelta(hours=80)):
    led = ProspectiveLedger(tmp_path / "l.sqlite")
    led.record_prediction(fixture_key="2026-12-05|arsenal|chelsea", predicted_at=predicted_at, kickoff_at=LISTED,
                          p_home=0.5, p_draw=0.3, p_away=0.2, model_version="alea-dc-v2.4.1")
    return led


@pytest.mark.parametrize("case", ["unchanged", "rescheduled_later", "moved_before_forecast", "postponed",
                                  "cancelled", "disagreement"])
def test_derived_fixture_events(tmp_path, case):
    pred_at = LISTED - timedelta(hours=80)
    led = _ledger_with_forecast(tmp_path, pred_at)
    spec = {"unchanged": (("5 December 2026", "15:00 GMT"),) * 2,
            "rescheduled_later": (("6 December 2026", "16:30 GMT"),) * 2,
            "moved_before_forecast": (("1 December 2026", "20:00 GMT"),) * 2,
            "postponed": (("5 December 2026", "15:00 GMT"),) * 2,
            "cancelled": (("5 December 2026", "15:00 GMT"),) * 2,
            "disagreement": (("5 December 2026", "15:00 GMT"), ("5 December 2026", "17:30 GMT"))}[case]
    score = {"postponed": "P–P", "cancelled": "Cancelled"}.get(case, "")
    fx = fixtures_frame([(LISTED, "arsenal", "chelsea")])
    pages = [page("arsenal", [box("Arsenal", "Chelsea", spec[0][0], time=spec[0][1], score=score)]),
             page("chelsea", [box("Arsenal", "Chelsea", spec[1][0], time=spec[1][1], score=score)])]
    ev, _ = timing.build_evidence(fx, pages)
    now = LISTED - timedelta(hours=10)
    first = timing.derive_events(led, "2026-27", ev, now, "r1")
    assert timing.record_observations(led, "2026-27", ev, now, "r1") == 3
    # A second run with the same evidence adds nothing (no duplicates)
    assert timing.derive_events(led, "2026-27", ev, now, "r2") == []
    assert timing.record_observations(led, "2026-27", ev, now, "r2") == 0
    status = led.fixture_status("2026-12-05|arsenal|chelsea", now)
    events = [e["event_type"] for e in led.events()]
    if case == "unchanged":
        assert first == [] and events == [] and status.status == "pending"
    elif case == "rescheduled_later":
        assert events == ["RESCHEDULED"] and status.status == "pending"
        assert led.events()[0]["new_kickoff_at"] == "2026-12-06T16:30:00+00:00"
    elif case == "moved_before_forecast":
        assert events == ["RESCHEDULED"] and status.status == "void"
    elif case == "postponed":
        assert events == ["POSTPONED"] and status.status == "postponed"
    elif case == "cancelled":
        assert events == ["CANCELLED"] and status.status == "void"
    else:
        assert events == [] and any(i["code"] == "schedule_kickoff_disagreement" for i in led.issues())
    # The forecast row itself is never touched
    assert led.get_prediction("2026-12-05|arsenal|chelsea")["kickoff_at"] == LISTED.isoformat()
    with pytest.raises(Exception):
        led._conn.execute("UPDATE schedule_observations SET kickoff_utc = NULL")
    led.record_decision(run_id="r1", decided_at=now, match_id="2026-27|arsenal|chelsea",
                        fixture_key="2026-12-05|arsenal|chelsea", decision="already_in_ledger")
    with pytest.raises(Exception):
        led._conn.execute("DELETE FROM forecast_decisions")
    led.close()


def test_schedule_observation_validation(tmp_path):
    led = ProspectiveLedger(tmp_path / "l.sqlite")
    with pytest.raises(LedgerError):
        led.record_schedule_observation(match_id="2026-27|a|b", observed_at=LISTED, source="x",
                                        kickoff_utc=LISTED, kickoff_basis="guess", status="SCHEDULED")
    with pytest.raises(LedgerError):
        led.record_schedule_observation(match_id="a|b", observed_at=LISTED, source="x",
                                        kickoff_utc=LISTED, kickoff_basis="listing", status="SCHEDULED")
    led.close()


# --------------------------------------------------- end-to-end (synthetic)
def _club_snapshot(env, path, *, postpone=None, move=None, revid=5000):
    """Club pages for the synthetic league's next round (index 13)."""
    rnd = env["rounds"][13]
    day = round_kickoff(13)
    pages = []
    for idx, (team, wiki) in enumerate(zip(TEAMS, WIKI_NAMES)):
        boxes = []
        for h, a in rnd:
            if idx not in (h, a):
                continue
            d, t, score = day, "15:00 GMT", ""
            if move and (h, a) == move[0]:
                d, t = move[1], move[2]
            if postpone and (h, a) == postpone:
                score = "P–P"
            boxes.append(box(WIKI_NAMES[h], WIKI_NAMES[a], f"{d.day} {d.strftime('%B %Y')}", time=t, score=score))
        text = "==Competitions==\n===Premier League===\n====Matches====\n" + "\n".join(boxes)
        from stages.stage1.data_store import canonical_team
        pages.append({"team": canonical_team(wiki), "title": f"2026–27 {wiki} season", "revid": revid + idx,
                      "timestamp": "2026-11-01T00:00:00Z", "wikitext": text})
    path.write_text(json.dumps({"season": "2026-27", "pages": pages}))


def test_pipeline_records_v2_payloads_decisions_and_skips_postponed(tmp_path):
    env = build(tmp_path)
    rnd = env["rounds"][13]
    snap = tmp_path / "clubs.json"
    moved = rnd[1]
    _club_snapshot(env, snap, postpone=rnd[0], move=(moved, round_kickoff(13) + timedelta(days=1), "16:30 GMT"))
    code = pipeline.main(argv(env, "2026-11-10T12:00:00+00:00", "--init-ledger", "--club-schedules-snapshot",
                              str(snap)))
    assert code == 0
    with ProspectiveLedger(env["ledger"], create=False) as led:
        preds = {p["fixture_key"]: p for p in led.predictions()}
        assert len(preds) == 9  # one postponed match is not forecast
        decisions = led.decisions()
        assert len(decisions) == 10
        reasons = {d["reason"] for d in decisions}
        assert "not_forecast_postponed" in reasons
        for p in preds.values():
            extra = json.loads(p["payload_json"])["extra"]
            assert extra["payload_schema_version"] == 2 and extra["designation"] == "champion"
            assert extra["model"]["module_sha256"] == "4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a"
            assert len(extra["distribution"]["score_grid"]) == 16
            assert extra["fixture"]["schedule_at_forecast"]["timing_basis"].startswith("wikipedia_club")
            assert extra["market"]["available"] is False and extra["market"]["odds"] is None
        moved_key = [k for k in preds if TEAMS[moved[0]] and k.endswith(
            f"|{pipeline.canonical_team(TEAMS[moved[0]])}|{pipeline.canonical_team(TEAMS[moved[1]])}")][0]
        assert preds[moved_key]["kickoff_at"] == (round_kickoff(13) + timedelta(days=1, hours=1, minutes=30)).isoformat()
        for c in led.challenger_predictions():
            assert json.loads(c["payload_json"])["extra"]["designation"] == "challenger"
        assert len(led.schedule_observations()) > 0
    # Re-running the same evidence changes nothing in the forecast table
    fp = ProspectiveLedger(env["ledger"], create=False).fingerprint()
    assert pipeline.main(argv(env, "2026-11-10T13:00:00+00:00", "--club-schedules-snapshot", str(snap))) == 0
    assert ProspectiveLedger(env["ledger"], create=False).fingerprint() == fp


def test_pipeline_without_club_pages_falls_back_and_can_refuse(tmp_path):
    env = build(tmp_path)
    assert pipeline.main(argv(env, "2026-11-10T12:00:00+00:00", "--init-ledger", "--require-kickoff-source")) == 0
    with ProspectiveLedger(env["ledger"], create=False) as led:
        assert led.predictions() == []
        assert {d["reason"] for d in led.decisions()} == {"timing_unverifiable_no_source_time"}
        assert any(i["code"] == "kickoff_evidence_unavailable" for i in led.issues())


def test_run_with_no_fixture_in_window_succeeds(tmp_path):
    """Regression (found in Stage 16): an empty forecast window (international
    break, or a settle-only run) made pandas select zero columns from an empty
    Python-list mask and the run crashed after settling."""
    env = build(tmp_path)
    assert pipeline.main(argv(env, "2026-11-10T12:00:00+00:00", "--init-ledger", "--horizon-days", "0.01")) == 0
    with ProspectiveLedger(env["ledger"], create=False) as led:
        assert led.predictions() == []
    run = json.loads(sorted((env["out"] / "runs").glob("run_*.json"))[-1].read_text())
    assert run["status"] == "ok" and run["forecasts_recorded"] == 0
