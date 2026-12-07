#!/usr/bin/env python3
"""Scheduled prospective forecasting: settle, gate, forecast, report.

Pipeline (fails closed; see docs/OPERATIONS.md for recovery):
 1. Verify the frozen champion (``config/model_registry.json`` module hash).
 2. Load the OpenFootball fixture list (CC0) and validate its structure.
 3. Load current-season results from a Wikipedia snapshot (CC BY-SA 4.0;
    ``--fetch-wikipedia`` downloads one) and, optionally, cross-check sources:
    OpenFootball scores in the fixture file and a *local* football-data.co.uk
    CSV (``--crosscheck-csv``; personal/academic fair use only, never committed).
 4. Structural gates: team names consistent across sources, every result maps
    to exactly one fixture, no unparseable score cells for due fixtures.
 5. Settle ledger forecasts whose results are available. Sources must agree;
    disagreements are logged as conflicts and nothing is overwritten.
 6. Data gates: completeness (isolated gaps are tolerated only when later
    results exist - the signature of a postponement), cross-source agreement,
    freshness. Any failure blocks forecasting (exit code 2).
 7. Fit the frozen champion on results available before ``--now`` and forecast
    fixtures with listed kickoff in ``(now + min_lead, now + horizon]``.
    Registered challengers are recorded for the same fixtures.
 8. Append to the ledger (never overwrite), write JSON + Markdown reports and a
    log file. Exit 0 ok, 2 blocked by a gate, 3 ledger integrity failure.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.fetch_openfootball import parse_openfootball_file  # noqa: E402
from scripts.run_stage9_mle_backtest import _coerce_goals, load_model_module  # noqa: E402
from stages.stage1.data_store import canonical_team, parse_match_dates  # noqa: E402
from stages.stage1.live_sources import (  # noqa: E402
    LONDON,
    SourceError,
    attach_kickoffs,
    fetch_wikipedia_snapshot,
    load_openfootball_fixtures,
    load_openfootball_results as _load_of_results,
    load_wikipedia_snapshot,
    london_to_utc,
    results_not_in_fixtures,
    validate_fixture_list,
)
from stages.stage12.reliability import data_freshness, sha256_file  # noqa: E402
from stages.stage9.candidates import EloConfig, OrderedLogit, pre_match_features  # noqa: E402
from stages.stage9.prospective_evaluation import dumps, evaluate_ledger, render_markdown  # noqa: E402
from stages.stage9.prospective_ledger import LedgerError, ProspectiveLedger, match_identity  # noqa: E402
from stages.stage16 import fixture_timing as timing  # noqa: E402
from stages.stage16.club_schedules import fetch_club_snapshots, load_club_snapshots  # noqa: E402
from stages.stage16.payload import challenger_payload_v2, champion_payload_v2  # noqa: E402
from stages.stage16 import promoted_offset as R14  # noqa: E402
from stages.stage16 import footballdata_org as FDORG  # noqa: E402

HISTORICAL_SEASONS = ["2019-20", "2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]
CURRENT_SEASON = "2026-27"
OPENFOOTBALL_FIXTURES_URL = "https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/en.1.json"
# Longest gap between rounds in the 2026-27 list is 503 h (international
# breaks); 24 days leaves a margin. Beyond it the feed is stale regardless.
MAX_SCHEDULED_BREAK_HOURS = 24 * 24
MATCH_DURATION = timedelta(hours=2)
ELO_BURN_IN = 380
ORDERED_LOGIT_RIDGE = 0.001
log = logging.getLogger("alea.prospective")


class GateError(RuntimeError):
    pass


# ----------------------------------------------------------- compatibility API
def fixture_key(kickoff_utc: datetime, home: str, away: str) -> str:
    return f"{kickoff_utc.astimezone(LONDON).date().isoformat()}|{home}|{away}"


def _london_to_utc(date_str: str, time_str: str | None) -> datetime:
    return london_to_utc(date_str, time_str)


def load_fixtures(path: Path) -> pd.DataFrame:
    try:
        return load_openfootball_fixtures(path)
    except SourceError as exc:
        raise GateError(str(exc)) from exc


def load_openfootball_results(path: Path, season: str = CURRENT_SEASON) -> pd.DataFrame:
    return _load_of_results(path)


def load_results_csv(path: Path) -> pd.DataFrame:
    raw = pd.read_csv(path, encoding="utf-8-sig")
    required = {"Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"}
    if missing := required - set(raw.columns):
        raise GateError(f"results CSV missing columns {sorted(missing)}")
    raw = raw.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
    dates = parse_match_dates(raw["Date"])
    times = raw["Time"].fillna("15:00") if "Time" in raw.columns else pd.Series("15:00", index=raw.index)
    rows = []
    for (idx, row), day, time_str in zip(raw.iterrows(), dates, times):
        rows.append({
            "kickoff_utc": london_to_utc(day.date().isoformat(), str(time_str)),
            "home": canonical_team(row["HomeTeam"]),
            "away": canonical_team(row["AwayTeam"]),
            "FTHG": int(row["FTHG"]),
            "FTAG": int(row["FTAG"]),
        })
    frame = pd.DataFrame(rows, columns=["kickoff_utc", "home", "away", "FTHG", "FTAG"])
    if frame.duplicated(["home", "away"]).any():
        raise GateError("results CSV repeats a home/away pairing")
    return frame


# ------------------------------------------------------------------- gates
def run_gates(fixtures, current, crosschecks, now, *, grace_hours, max_age_hours, min_later_results=5):
    """Completeness, consistency and freshness gates. Raises GateError.

    ``crosschecks`` is a DataFrame or ``{name: DataFrame}`` of other result
    feeds; every result present in both must agree exactly.

    A due fixture without a result is tolerated (reported as a suspected
    postponement) only if at least ``min_later_results`` results exist for
    fixtures listed three or more days later. Otherwise the feed is treated
    as stale and the run is blocked.
    """
    if isinstance(crosschecks, pd.DataFrame):
        crosschecks = {"openfootball": crosschecks}
    report = {}
    played = set(zip(current.home, current.away))
    due = fixtures[fixtures.kickoff_utc + MATCH_DURATION + timedelta(hours=grace_hours) < now]
    listed = dict(zip(zip(fixtures.home, fixtures.away), fixtures.kickoff_utc))
    result_kickoffs = [listed[p] for p in played if p in listed]
    suspected, missing = [], []
    for r in due.itertuples():
        if (r.home, r.away) in played:
            continue
        later = sum(1 for k in result_kickoffs if k >= r.kickoff_utc + timedelta(days=3))
        entry = f"{r.home} v {r.away} ({r.kickoff_utc.isoformat()})"
        (suspected if later >= min_later_results else missing).append(entry)
    report["fixtures_due"] = int(len(due))
    report["due_without_result"] = missing
    report["suspected_postponed"] = suspected
    if missing:
        raise GateError(f"results feed incomplete: {len(missing)} past fixtures have no result, e.g. {missing[:3]}")

    unknown = played - set(zip(fixtures.home, fixtures.away))
    if unknown:
        raise GateError(f"results not in fixture list: {sorted(unknown)[:3]}")

    report["cross_checks"] = {}
    total_disagreements = 0
    for name, other in crosschecks.items():
        merged = current.merge(other, on=["home", "away"], suffixes=("", "_x"))
        bad = merged[(merged.FTHG != merged.FTHG_x) | (merged.FTAG != merged.FTAG_x)]
        only_other = sorted(set(zip(other.home, other.away)) - played)
        report["cross_checks"][name] = {
            "compared": int(len(merged)),
            "disagreements": bad[["home", "away", "FTHG", "FTAG", "FTHG_x", "FTAG_x"]].to_dict("records"),
            "results_only_in_crosscheck": [f"{h} v {a}" for h, a in only_other],
        }
        total_disagreements += len(bad)
    # Backwards-compatible keys for the single-crosscheck case.
    first = next(iter(report["cross_checks"].values()), {"compared": 0, "disagreements": []})
    report["cross_checked_results"] = first["compared"]
    report["cross_check_disagreements"] = first["disagreements"]
    if total_disagreements:
        raise GateError(f"feeds disagree on {total_disagreements} results")

    latest = (max(result_kickoffs) + MATCH_DURATION).to_pydatetime() if result_kickoffs else None
    if latest is None and len(current):
        latest = (current.kickoff_utc.max() + MATCH_DURATION).to_pydatetime()
    if latest is not None and latest > now:
        # A result whose listed date is still ahead was played early; it is
        # evidence the feed is current, not a future timestamp.
        latest = now
    fresh = data_freshness(latest, now, max_age_hours=max_age_hours)
    if fresh["status"] == "stale" and latest is not None:
        # An old latest result only means a stale feed if fixtures have been
        # played since then. During international breaks (gaps of up to ~21
        # days in the 2026-27 list) nothing is due, so the feed is current.
        played_since = fixtures[(fixtures.kickoff_utc + MATCH_DURATION > latest)
                                & (fixtures.kickoff_utc + MATCH_DURATION <= now)]
        fresh["fixtures_played_since_latest_result"] = int(len(played_since))
        fresh["max_break_hours"] = MAX_SCHEDULED_BREAK_HOURS
        # Hard ceiling: the exemption never covers a gap longer than the
        # longest scheduled break, so an incomplete fixture list cannot hide
        # a feed that has stopped updating.
        if played_since.empty and fresh["age_hours"] <= MAX_SCHEDULED_BREAK_HOURS:
            fresh["status"] = "fresh"
            fresh["note"] = "no fixture has been played since the latest result (scheduled break)"
    report["freshness"] = {**fresh, "latest_result_available_at": latest.isoformat() if latest else None}
    if fresh["status"] != "fresh":
        raise GateError(f"results feed is {fresh['status']}: {fresh}")
    return report


# ----------------------------------------------------------------- training
def build_training(historical_dir: Path, current: pd.DataFrame, now: datetime, *,
                   require_past_kickoff: bool = True) -> pd.DataFrame:
    """Historical seasons + current results known at ``now``.

    Current-season dates are listed (OpenFootball) dates, clamped to the run
    date so a match played earlier than listed never gets a future date.
    """
    frames = []
    for season in HISTORICAL_SEASONS:
        path = historical_dir / f"{season}.json"
        if not path.is_file():
            raise GateError(f"missing historical season file {path}")
        part = parse_openfootball_file(path, season)
        part["HomeTeam"] = part["HomeTeam"].map(canonical_team)
        part["AwayTeam"] = part["AwayTeam"].map(canonical_team)
        frames.append(part[["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]])
    # The frozen champion excludes same-day matches from training (its own
    # leakage guard), so a result that is already known on the run date (an
    # evening run, or a match played earlier than listed) is dated the day
    # before the run. That shifts its time-decay weight by at most one day.
    latest_allowed = now.astimezone(LONDON).date() - timedelta(days=1)
    # A result that is present in the snapshot has been played even if its
    # listed date is later (date moved earlier), so the primary feed passes
    # require_past_kickoff=False; the timestamp-based filter is kept for
    # feeds that may contain scheduled rows.
    live = current[current.kickoff_utc + MATCH_DURATION <= now] if require_past_kickoff else current
    frames.append(pd.DataFrame({
        "Date": [min(k.astimezone(LONDON).date(), latest_allowed).isoformat() for k in live.kickoff_utc],
        "HomeTeam": live.home.values, "AwayTeam": live.away.values,
        "FTHG": live.FTHG.values, "FTAG": live.FTAG.values,
    }))
    training = pd.concat(frames, ignore_index=True)
    training["Date"] = pd.to_datetime(training["Date"])
    return _coerce_goals(training).sort_values("Date", kind="stable").reset_index(drop=True)


def challenger_probabilities(training: pd.DataFrame, window: pd.DataFrame, now: datetime,
                             champion_p: np.ndarray) -> dict:
    """Registered Stage 9 challengers for the forecast window (protocol-identical)."""
    results = training.copy()
    results["available_at"] = (results["Date"] + pd.Timedelta(days=1)).dt.tz_localize("UTC")
    results["actual"] = np.where(results.FTHG > results.FTAG, "H",
                                 np.where(results.FTHG == results.FTAG, "D", "A"))
    pool = results.copy()
    pool["cutoff_utc"] = pool["Date"].dt.tz_localize("UTC")
    pool[["elo_diff", "form_diff"]] = pre_match_features(results, pool, elo=EloConfig()).values
    pool = pool.iloc[ELO_BURN_IN:]
    queries = pd.DataFrame({"HomeTeam": window.home.values, "AwayTeam": window.away.values,
                            "cutoff_utc": [now] * len(window)})
    feats = pre_match_features(results, queries, elo=EloConfig())
    elo_p = OrderedLogit(ORDERED_LOGIT_RIDGE).fit(pool.elo_diff.to_numpy(), pool.actual.to_numpy()) \
        .predict(feats.elo_diff.to_numpy())
    return {"elo_ordered_logit": elo_p, "dc_elo_equal_average": (champion_p + elo_p) / 2.0,
            "_elo_diff": feats.elo_diff.to_numpy()}


def promoted_offset_probabilities(model, params, training: pd.DataFrame, fixtures: pd.DataFrame,
                                  window: pd.DataFrame, now: datetime, champion_p: np.ndarray) -> dict:
    """R14 shadow challenger (stages/stage16/promoted_offset.py). Uses the champion's
    own fitted rates and rho; equals the champion whenever no promoted side has
    played fewer than K matches this season."""
    canon = model._team_name
    promoted = R14.promoted_teams(training, list(fixtures.home) + list(fixtures.away), now, canon)
    out, meta = np.zeros((len(window), 3)), []
    for i, row in enumerate(window.itertuples()):
        mh, ma = canon(row.home), canon(row.away)
        pred = model.predict(params, mh, ma, allow_new_teams=True)
        nh, na = R14.matches_played(training, mh, now, canon), R14.matches_played(training, ma, now, canon)
        wh, wa = R14.weight(mh in promoted, nh), R14.weight(ma in promoted, na)
        r = R14.challenger_1x2(model.exact_markets, float(pred["lambda_home"]), float(pred["lambda_away"]),
                               float(params["rho"]), wh, wa, champion_p[i])
        out[i] = r["p"]
        meta.append({"r14": {"promoted_home": mh in promoted, "promoted_away": ma in promoted,
                             "home_matches_played": nh, "away_matches_played": na,
                             "w_home": wh, "w_away": wa, "adjusted": r["adjusted"],
                             "expected_goals_home": r["expected_goals_home"],
                             "expected_goals_away": r["expected_goals_away"],
                             "delta": R14.DELTA, "K": R14.K}})
    return {R14.MODEL_ID: out, f"_{R14.MODEL_ID}_meta": meta}


# --------------------------------------------------------------------- main
def _code_sha():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:
        return None


def _setup_logging(log_path: Path) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log.setLevel(logging.INFO)
    log.handlers.clear()
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    for handler in (logging.FileHandler(log_path, encoding="utf-8"), logging.StreamHandler(sys.stderr)):
        handler.setFormatter(fmt)
        log.addHandler(handler)


def verify_champion(registry: dict) -> None:
    champ = registry["champion"]
    actual = sha256_file(ROOT / champ["module"])
    if actual != champ["module_sha256"]:
        raise GateError(f"frozen champion {champ['module']} hash {actual} does not match registry "
                        f"{champ['module_sha256']}; refusing to forecast")


def champion_detail(model, params, home: str, away: str, n_scores: int = 5) -> dict:
    """Expected goals and most likely scorelines from the frozen champion's own
    ``predict()`` (the same Dixon-Coles fit that produced the 1X2 forecast).
    Only used for forecasts recorded from now on; existing rows are never changed."""
    pred = model.predict(params, home, away, allow_new_teams=True)
    mk = pred["markets"]
    total = mk["home"] + mk["draw"] + mk["away"]
    return {"p_1x2": [mk["home"] / total, mk["draw"] / total, mk["away"] / total],"expected_goals_home": float(pred["lambda_home"]),
            "expected_goals_away": float(pred["lambda_away"]),
            "top_scorelines": [{"score": s, "probability": round(float(q), 6)}
                               for s, q in pred["top_scores"][:n_scores]]}


UPCOMING_FIXTURES_FILE = "fixtures_upcoming.json"


def _write_upcoming_fixtures(output_dir: Path, fixtures: pd.DataFrame, played: set, now: datetime,
                             source: dict, days: int = 60) -> None:
    """Publish the not-yet-played fixtures (OpenFootball, CC0) for the web app.
    Informational only: not part of the ledger or the commit gate."""
    upcoming = fixtures[(fixtures.kickoff_utc > now) & (fixtures.kickoff_utc <= now + timedelta(days=days))]
    upcoming = upcoming[np.asarray([(h, a) not in played for h, a in zip(upcoming.home, upcoming.away)],
                                   dtype=bool)]
    doc = {"generated_at": now.isoformat(), "window_days": days,
           "source": {k: source.get(k) for k in ("name", "url", "sha256", "retrieved_at")},
           "licence": "CC0 1.0 (OpenFootball football.json)",
           "note": "Listed kickoff times; broadcasters can move matches.",
           "fixtures": [{"fixture_key": fixture_key(r.kickoff_utc, r.home, r.away),
                         "kickoff_utc": r.kickoff_utc.isoformat(), "home": r.home, "away": r.away}
                        for r in upcoming.sort_values("kickoff_utc").itertuples()]}
    output_dir.mkdir(parents=True, exist_ok=True)
    tmp = output_dir / (UPCOMING_FIXTURES_FILE + ".tmp")
    tmp.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    tmp.replace(output_dir / UPCOMING_FIXTURES_FILE)


def _write_outputs(output_dir: Path, stamp: str, run: dict, ledger: ProspectiveLedger | None,
                   registry: dict, now: datetime, grace_hours: float) -> None:
    (output_dir / "runs").mkdir(parents=True, exist_ok=True)
    if ledger is not None and run.get("run_id"):
        run["issues_this_run"] = [{k: i.get(k) for k in ("severity", "code", "fixture_key", "detail")}
                                  for i in ledger.issues() if i.get("run_id") == run["run_id"]]
    if os.environ.get("GITHUB_RUN_ID"):
        run["workflow"] = {"run_id": os.environ["GITHUB_RUN_ID"],
                           "url": f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/"
                                  f"{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/{os.environ['GITHUB_RUN_ID']}",
                           "event": os.environ.get("GITHUB_EVENT_NAME"), "ref": os.environ.get("GITHUB_REF_NAME")}
    (output_dir / "runs" / f"run_{stamp}.json").write_text(json.dumps(run, indent=2, default=str) + "\n")
    if run.get("forecasts"):
        pd.DataFrame(run["forecasts"]).to_csv(output_dir / "runs" / f"forecasts_{stamp}.csv", index=False)
    if ledger is not None:
        ev = evaluate_ledger(ledger, registry, now, grace_hours=grace_hours)
        (output_dir / "evaluation.json").write_text(dumps(ev))
        report = render_markdown(ev, run=run)
        (output_dir / "report.md").write_text(report)
        (output_dir / "runs" / f"report_{stamp}.md").write_text(report)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--historical-dir", default=str(ROOT / "data/raw/openfootball"))
    parser.add_argument("--fixtures-json", default=str(ROOT / "data/raw/live/of_2026-27.json"))
    parser.add_argument("--wikipedia-snapshot", default=str(ROOT / "data/raw/live/wikipedia_2026-27.json"))
    parser.add_argument("--fetch-wikipedia", action="store_true",
                        help="download the latest revision to --wikipedia-snapshot first")
    parser.add_argument("--club-schedules-snapshot", default=None,
                        help="Wikipedia club-season articles snapshot (kickoff evidence, CC BY-SA 4.0)")
    parser.add_argument("--fetch-football-data-org", action="store_true",
                        help="add football-data.org (FOOTBALL_DATA_ORG_TOKEN) as a second kickoff/status source")
    parser.add_argument("--football-data-org-json", default=None,
                        help="saved football-data.org response (tests/offline) instead of fetching")
    parser.add_argument("--fetch-club-schedules", action="store_true",
                        help="download the latest club-season article revisions first")
    parser.add_argument("--require-kickoff-source", action="store_true",
                        help="refuse to forecast a fixture without a club-page kickoff time")
    parser.add_argument("--crosscheck-csv", default=None,
                        help="optional local football-data.co.uk CSV (never committed)")
    parser.add_argument("--registry", default=str(ROOT / "config/model_registry.json"))
    parser.add_argument("--ledger", default=str(ROOT / "results/prospective/ledger.sqlite"))
    parser.add_argument("--init-ledger", action="store_true", help="allow creating a new empty ledger")
    parser.add_argument("--output-dir", default=str(ROOT / "results/prospective"))
    parser.add_argument("--now", default=None, help="ISO timestamp with offset (default: current UTC time)")
    parser.add_argument("--horizon-days", type=float, default=7.0)
    parser.add_argument("--min-lead-hours", type=float, default=48.0,
                        help="only forecast fixtures listed at least this far ahead (covers TV date moves)")
    parser.add_argument("--grace-hours", type=float, default=60.0,
                        help="hours after listed full time before a missing result counts as overdue")
    parser.add_argument("--max-age-hours", type=float, default=240.0)
    args = parser.parse_args(argv)

    now = datetime.fromisoformat(args.now) if args.now else datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise SystemExit("--now must include a timezone offset")
    now = now.astimezone(timezone.utc)
    stamp = f"{now:%Y%m%dT%H%M%SZ}"
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    _setup_logging(output_dir / "logs" / f"run_{stamp}.log")
    registry = json.loads(Path(args.registry).read_text(encoding="utf-8"))
    run = {"run_id": stamp, "run_at_utc": now.isoformat(), "status": "started",
           "champion": registry["champion"]["model_version"], "code_sha": _code_sha(),
           "parameters": {k: getattr(args, k) for k in ("horizon_days", "min_lead_hours", "grace_hours",
                                                          "max_age_hours")}}
    try:
        ledger = ProspectiveLedger(args.ledger, create=args.init_ledger)
    except LedgerError as exc:
        run.update(status="failed", reason=f"ledger unavailable: {exc}")
        log.error(run["reason"])
        _write_outputs(output_dir, stamp, run, None, registry, now, args.grace_hours)
        return 3
    with ledger:
        integrity = ledger.integrity_report()
        run["ledger_before"] = {k: integrity[k] for k in ("ok", "champion_forecasts", "outcomes", "fingerprint")}
        if not integrity["ok"]:
            run.update(status="failed", reason=f"ledger integrity failure: {integrity['problems']}")
            log.error(run["reason"])
            _write_outputs(output_dir, stamp, run, None, registry, now, args.grace_hours)
            return 3
        try:
            code = _pipeline(args, now, stamp, registry, ledger, run)
        except (GateError, SourceError) as exc:
            run.update(status="blocked", reason=str(exc))
            ledger.log_issue("error", "run_blocked", str(exc), run_id=stamp, at=now)
            log.error("BLOCKED: %s", exc)
            code = 2
        except Exception as exc:  # never fail silently: record, report, non-zero exit
            run.update(status="failed", reason=f"{type(exc).__name__}: {exc}")
            ledger.log_issue("error", "run_failed", run["reason"], run_id=stamp, at=now)
            log.exception("FAILED")
            code = 1
        after = ledger.integrity_report()
        run["ledger_after"] = {"ok": after["ok"], "champion_forecasts": after["champion_forecasts"],
                               "outcomes": after["outcomes"], "fingerprint": ledger.fingerprint(),
                               "challenger_fingerprint": ledger.challenger_fingerprint()}
        if not after["ok"]:
            run.update(status="failed", reason=f"ledger integrity failure after writing: {after['problems']}")
            log.error(run["reason"])
            code = 3
        ledger.record_run(stamp, now, run["status"], {k: v for k, v in run.items() if k != "forecasts"})
        _write_outputs(output_dir, stamp, run, ledger, registry, now, args.grace_hours)
    log.info("status=%s recorded=%s settled=%s", run["status"], run.get("forecasts_recorded"),
             run.get("outcomes_settled"))
    print(json.dumps({k: v for k, v in run.items() if k not in ("forecasts", "gates")}, indent=2, default=str))
    return code


def _pipeline(args, now, stamp, registry, ledger: ProspectiveLedger, run: dict) -> int:
    verify_champion(registry)
    if args.fetch_wikipedia:
        snap = fetch_wikipedia_snapshot(CURRENT_SEASON)
        Path(args.wikipedia_snapshot).parent.mkdir(parents=True, exist_ok=True)
        Path(args.wikipedia_snapshot).write_text(json.dumps(snap), encoding="utf-8")
        log.info("fetched Wikipedia revision %s (%s)", snap["revid"], snap["timestamp"])
    fixtures = load_fixtures(Path(args.fixtures_json))
    club_fetch_failed = None
    if args.fetch_club_schedules:
        if not args.club_schedules_snapshot:
            raise GateError("--fetch-club-schedules needs --club-schedules-snapshot")
        try:
            snap = fetch_club_snapshots(CURRENT_SEASON, set(fixtures.home) | set(fixtures.away))
        except Exception as exc:  # noqa: BLE001 - degrade to the conservative listing-window rule
            club_fetch_failed = f"{type(exc).__name__}: {exc}"[:300]
            log.error("club-season fetch failed (%s); using the listing-window assumption", club_fetch_failed)
        else:
            Path(args.club_schedules_snapshot).parent.mkdir(parents=True, exist_ok=True)
            Path(args.club_schedules_snapshot).write_text(json.dumps(snap), encoding="utf-8")
            log.info("fetched %d club-season article revisions", len(snap["pages"]))
    problems = validate_fixture_list(fixtures)
    if problems:
        raise GateError(f"fixture list failed validation: {problems[:5]}")
    wiki = load_wikipedia_snapshot(args.wikipedia_snapshot)
    try:
        wiki_fetched_at = json.loads(Path(args.wikipedia_snapshot).read_text(encoding="utf-8")).get("fetched_at")
    except (OSError, ValueError):
        wiki_fetched_at = None
    fixtures_mtime = datetime.fromtimestamp(Path(args.fixtures_json).stat().st_mtime, timezone.utc).isoformat()
    run["sources"] = {
        "fixtures": {"name": "OpenFootball football.json (CC0)", "sha256": sha256_file(args.fixtures_json),
                     "url": OPENFOOTBALL_FIXTURES_URL, "retrieved_at": fixtures_mtime,
                     "retrieved_at_basis": "local file modification time"},
        "results": {"name": "Wikipedia (CC BY-SA 4.0)", "title": wiki.title, "revid": wiki.revid,
                    "url": f"https://en.wikipedia.org/w/index.php?oldid={wiki.revid}",
                    "retrieved_at": wiki_fetched_at,
                    "revision_timestamp": wiki.revision_timestamp, "update_parameter": wiki.update_date,
                    "content_sha256": wiki.content_sha256, "results": int(len(wiki.results))},
        "wikipedia_attribution": wiki.attribution,
    }
    if wiki.revision_timestamp:
        rev_time = datetime.fromisoformat(wiki.revision_timestamp.replace("Z", "+00:00"))
        if rev_time > now + timedelta(minutes=5):
            raise GateError(f"Wikipedia revision {wiki.revid} is newer than the run time; "
                            "a backdated run would use future information")
    fixture_teams = set(fixtures.home) | set(fixtures.away)
    wiki_teams = set(wiki.teams.values())
    if wiki_teams != fixture_teams:
        raise GateError(f"team names inconsistent between sources: only Wikipedia {sorted(wiki_teams - fixture_teams)}, "
                        f"only fixtures {sorted(fixture_teams - wiki_teams)}")
    stray = results_not_in_fixtures(wiki.results, fixtures)
    if stray:
        raise GateError(f"Wikipedia results not in fixture list: {stray[:3]}")
    current = attach_kickoffs(wiki.results, fixtures)

    # ---- kickoff evidence (R05): listing + Wikipedia club-season pages
    try:
        of_doc = json.loads(Path(args.fixtures_json).read_text(encoding="utf-8"))
        untimed = {(canonical_team(m["team1"]), canonical_team(m["team2"]))
                   for m in of_doc.get("matches", []) if not m.get("time")}
    except (OSError, ValueError, KeyError):
        untimed = set()
    placeholder = [(h, a) in untimed for h, a in zip(fixtures.home, fixtures.away)]
    club_pages = []
    if club_fetch_failed:
        # never fall back to an older snapshot file: it could hide a schedule change
        ledger.log_issue("error", "club_schedule_fetch_failed", club_fetch_failed, run_id=stamp, at=now)
        run["club_schedule_fetch_failed"] = club_fetch_failed
    elif args.club_schedules_snapshot and Path(args.club_schedules_snapshot).is_file():
        club_pages = load_club_snapshots(args.club_schedules_snapshot)
        run["sources"]["kickoff_evidence"] = {
            "name": "Wikipedia club-season articles (CC BY-SA 4.0)",
            "pages": [{"title": pg.title, "revid": pg.revid, "revision_timestamp": pg.revision_timestamp,
                       "url": f"https://en.wikipedia.org/w/index.php?oldid={pg.revid}"} for pg in club_pages],
            "attribution": "Kickoff dates/times parsed from Wikipedia club-season articles by Wikipedia "
                           "contributors, CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/)"}
    else:
        ledger.log_issue("warning", "kickoff_evidence_unavailable",
                         f"no club-schedule snapshot at {args.club_schedules_snapshot}; forecasts fall back to "
                         "the listing-window assumption", run_id=stamp, at=now)
    evidence, ev_warnings = timing.build_evidence(fixtures, club_pages, now=now, placeholder_times=placeholder)
    if args.fetch_football_data_org or args.football_data_org_json:
        try:
            fd_doc = (json.loads(Path(args.football_data_org_json).read_text(encoding="utf-8"))
                      if args.football_data_org_json else FDORG.fetch(int(CURRENT_SEASON[:4])))
        except (FDORG.FootballDataOrgError, OSError, ValueError) as exc:
            ledger.log_issue("warning", "football_data_org_unavailable", str(exc)[:300], run_id=stamp, at=now)
            run["sources"]["football_data_org"] = {"status": "unavailable", "reason": str(exc)[:300]}
        else:
            ev_warnings += FDORG.add_claims(evidence, fd_doc, now=now)
            run["sources"]["football_data_org"] = {
                "status": "used", "matches": len(fd_doc.get("matches", [])),
                "attribution": "Football data provided by the Football-Data.org API",
                "terms": "free tier, non-commercial; raw data not stored in the public ledger"}
    for w in ev_warnings:
        ledger.log_issue("warning", "kickoff_evidence_warning", w, run_id=stamp, at=now)

    crosschecks = {"openfootball": load_openfootball_results(Path(args.fixtures_json))}
    if args.crosscheck_csv and os.environ.get("GITHUB_ACTIONS") == "true":
        # The crosscheck feed's observations are stored in the ledger, which is
        # published on a public branch; that feed's terms do not allow this.
        raise GateError("--crosscheck-csv is for local use only and is refused in GitHub Actions")
    if args.crosscheck_csv:
        crosschecks["football-data.co.uk (local)"] = load_results_csv(Path(args.crosscheck_csv))
        run["sources"]["crosscheck_csv_sha256"] = sha256_file(args.crosscheck_csv)
    for name, frame in crosschecks.items():
        bad_teams = (set(frame.home) | set(frame.away)) - fixture_teams
        if bad_teams:
            raise GateError(f"{name}: unknown team names {sorted(bad_teams)}")

    # ---- settlement (before data gates: agreeing results can always be settled)
    by_pair = {name: {(r.home, r.away): (int(r.FTHG), int(r.FTAG)) for r in frame.itertuples()}
               for name, frame in [("wikipedia", current), *crosschecks.items()]}
    unparsed = {(u["home"], u["away"]): u["cell"] for u in wiki.unparsed}
    settled, conflicts, deferred = [], [], []
    wiki_rev_time = (datetime.fromisoformat(wiki.revision_timestamp.replace("Z", "+00:00"))
                     if wiki.revision_timestamp else None)
    for pred in ledger.predictions():
        season, home, away = match_identity(pred["fixture_key"])
        if season != CURRENT_SEASON:
            continue
        obs = [(src, *pairs[(home, away)], str(wiki.revid) if src == "wikipedia" else None)
               for src, pairs in by_pair.items() if (home, away) in pairs]
        if (home, away) in unparsed:
            ledger.log_issue("warning", "unparsed_result_cell", unparsed[(home, away)],
                             fixture_key=pred["fixture_key"], run_id=stamp, at=now)
        if not obs:
            continue
        gate = timing.settlement_gate(evidence.get((home, away)), datetime.fromisoformat(pred["kickoff_at"]),
                                      now, wiki_rev_time)
        if not gate.allowed:
            if ledger.effective_outcome(pred["fixture_key"]) is not None:
                # Already settled: do not re-observe from a revision that predates full time,
                # and do not report it as a pending deferral.
                continue
            deferred.append({"fixture_key": pred["fixture_key"], "reason": gate.reason,
                             "latest_kickoff_utc": gate.latest_kickoff_utc.isoformat()
                             if gate.latest_kickoff_utc else None, "basis": gate.basis})
            ledger.log_issue("info", gate.reason,
                             f"score seen but not settled; latest plausible kickoff "
                             f"{gate.latest_kickoff_utc.isoformat() if gate.latest_kickoff_utc else 'unknown'} "
                             f"({gate.basis}); results revision {wiki.revid}",
                             fixture_key=pred["fixture_key"], run_id=stamp, at=now)
            continue
        if not any(o[0] == "wikipedia" for o in obs):
            ledger.log_issue("warning", "result_missing_from_primary",
                             f"result only in {[o[0] for o in obs]}", fixture_key=pred["fixture_key"],
                             run_id=stamp, at=now)
            continue
        status = ledger.observe_and_settle(pred["fixture_key"], obs, now, run_id=stamp)
        if status == "settled":
            settled.append(pred["fixture_key"])
        elif status == "conflict":
            conflicts.append(pred["fixture_key"])
        listed_ko = datetime.fromisoformat(pred["kickoff_at"])
        if now < listed_ko - timedelta(hours=24):
            ledger.log_issue("warning", "played_well_before_listed_kickoff",
                             f"result observed {now.isoformat()} but listed kickoff {pred['kickoff_at']}; "
                             "verify the forecast preceded the actual kickoff", fixture_key=pred["fixture_key"],
                             run_id=stamp, at=now)
    run["outcomes_settled"] = settled
    run["settlement_conflicts"] = conflicts
    run["settlement_deferred"] = deferred
    run["schedule_observations_added"] = timing.record_observations(ledger, CURRENT_SEASON, evidence, now, stamp)
    run["fixture_events_added"] = timing.derive_events(ledger, CURRENT_SEASON, evidence, now, stamp)
    verdicts = {}
    for pred in ledger.predictions():
        season, home, away = match_identity(pred["fixture_key"])
        if season == CURRENT_SEASON:
            verdicts[pred["fixture_key"]] = timing.timing_verdict(
                datetime.fromisoformat(pred["predicted_at"]), evidence.get((home, away)))
    run["timing_verification"] = {
        "verified": sum(v["verdict"] == "verified" for v in verdicts.values()),
        "unverified": sum(v["verdict"] == "unverified" for v in verdicts.values()),
        "violated": sorted(k for k, v in verdicts.items() if v["verdict"] == "violated"),
        "min_lead_hours_verified": min((v["lead_hours"] for v in verdicts.values() if "lead_hours" in v),
                                       default=None)}
    for key in run["timing_verification"]["violated"]:
        ledger.log_issue("error", "forecast_not_before_kickoff_of_record", json.dumps(verdicts[key]),
                         fixture_key=key, run_id=stamp, at=now)
    for key, cell in unparsed.items():
        ledger.log_issue("warning", "unparsed_result_cell", f"{key[0]} v {key[1]}: {cell}", run_id=stamp, at=now)

    # ---- data gates
    run["gates"] = run_gates(fixtures, current, crosschecks, now,
                             grace_hours=args.grace_hours, max_age_hours=args.max_age_hours)
    for entry in run["gates"]["suspected_postponed"]:
        ledger.log_issue("warning", "suspected_postponement", entry, run_id=stamp, at=now)
    due_unparsed = [k for k in unparsed if k in set(zip(fixtures.home, fixtures.away))]
    if due_unparsed:
        raise GateError(f"unparseable result cells: {due_unparsed[:3]}")

    # ---- fit frozen champion
    model = load_model_module("v2.4.1")
    training = build_training(Path(args.historical_dir), current, now, require_past_kickoff=False)
    data_hash = hashlib.sha256(training.to_csv(index=False).encode()).hexdigest()
    params_cfg = registry["champion"]["parameters"]
    model_training = training.copy()
    for column in ("HomeTeam", "AwayTeam"):
        model_training[column] = model_training[column].map(model._team_name)
    as_of = pd.Timestamp(now.astimezone(LONDON).date())
    params = model.fit_model(model_training, xi=params_cfg["xi"], reg=params_cfg["reg"],
                             verbose=False, as_of_date=as_of)
    if params["model_version"] != registry["champion"]["model_version"]:
        raise GateError(f"fitted model reports {params['model_version']}, registry says "
                        f"{registry['champion']['model_version']}")
    log.info("champion fitted on %d matches (sha256 %s)", len(training), data_hash[:12])

    played = set(zip(current.home, current.away))
    _write_upcoming_fixtures(Path(args.output_dir), fixtures, played, now, run["sources"]["fixtures"])
    horizon_end = now + timedelta(days=args.horizon_days)

    def _in_horizon(r) -> bool:
        ev = evidence[(r.home, r.away)]
        times = [t for t in (r.kickoff_utc.to_pydatetime(), ev.source_kickoff_utc) if t is not None]
        return any(now < t <= horizon_end for t in times)

    # Boolean masks must be arrays: an empty Python list would select zero
    # *columns* and crash the run whenever no fixture is in the window.
    in_horizon = fixtures[np.asarray([_in_horizon(r) for r in fixtures.itertuples()], dtype=bool)]
    in_horizon = in_horizon[np.asarray([(h, a) not in played for h, a in zip(in_horizon.home, in_horizon.away)],
                                       dtype=bool)]
    gate = {(r.home, r.away): timing.forecast_gate(evidence[(r.home, r.away)], now,
                                                   min_lead_hours=args.min_lead_hours,
                                                   require_source=args.require_kickoff_source)
            for r in in_horizon.itertuples()}
    run["fixtures_discovered"] = len(in_horizon)
    run["too_close_to_kickoff"] = [fixture_key(r.kickoff_utc, r.home, r.away) for r in in_horizon.itertuples()
                                   if gate[(r.home, r.away)].reason == "too_close_to_kickoff"]
    run["not_forecast"] = {fixture_key(r.kickoff_utc, r.home, r.away): gate[(r.home, r.away)].reason
                           for r in in_horizon.itertuples() if not gate[(r.home, r.away)].eligible}
    for r in in_horizon.itertuples():
        g = gate[(r.home, r.away)]
        if not g.eligible:
            key = fixture_key(r.kickoff_utc, r.home, r.away)
            prior = ledger.get_prediction(key) or ledger.find_prediction_for_match(key)
            ledger.record_decision(run_id=stamp, decided_at=now,
                                   match_id=timing.match_id(CURRENT_SEASON, r.home, r.away), fixture_key=key,
                                   decision="already_in_ledger" if prior else "not_forecast", reason=g.reason,
                                   effective_kickoff_utc=g.earliest_kickoff_utc, timing_basis=g.timing_basis)
    window = in_horizon[np.asarray([gate[(h, a)].eligible for h, a in zip(in_horizon.home, in_horizon.away)],
                                   dtype=bool)]
    window = window.sort_values("kickoff_utc").reset_index(drop=True)

    champ_p = np.zeros((len(window), 3))
    prior_only, existing_rows = [], []
    detail: dict = {}
    for i, row in enumerate(window.itertuples()):
        key = fixture_key(row.kickoff_utc, row.home, row.away)
        existing = ledger.get_prediction(key) or ledger.find_prediction_for_match(key)
        existing_rows.append(existing)
        mh, ma = model._team_name(row.home), model._team_name(row.away)
        prior_only.append(mh not in params["attack"] or ma not in params["attack"])
        if existing is not None:
            # The recorded forecast is the champion forecast; it is never recomputed.
            champ_p[i] = [existing["p_home"], existing["p_draw"], existing["p_away"]]
        else:
            probs = np.asarray(model._predict_outcome_probs(params, mh, ma, allow_new_teams=True)[:3], dtype=float)
            champ_p[i] = probs / probs.sum()
            detail[i] = champion_detail(model, params, mh, ma)
            if np.max(np.abs(np.asarray(detail[i].pop("p_1x2")) - champ_p[i])) > 1e-6:
                raise GateError(f"{key}: champion predict() and outcome probabilities disagree; refusing to record")
    challengers = challenger_probabilities(training, window, now, champ_p) if len(window) else {}
    if len(window):
        challengers.update(promoted_offset_probabilities(model, params, training, fixtures, window, now, champ_p))
    # Only active challengers record forecasts. A challenger registered with a
    # blocked status (e.g. V14, licence not obtained) is never recorded.
    registered = {c["model_id"]: c for c in registry.get("challengers", [])
                  if c.get("status", "active") == "active"}

    newest_training = training["Date"].max().date().isoformat() if len(training) else None
    recent_from = pd.Timestamp(now.astimezone(LONDON).date()) - pd.Timedelta(days=365)
    recent = training[training["Date"] >= recent_from]
    recent_counts = pd.concat([recent.HomeTeam, recent.AwayTeam]).value_counts().to_dict()
    forecasts, added, kept, added_ch = [], 0, 0, 0
    common = {"xi": params_cfg["xi"], "reg": params_cfg["reg"], "training_matches": int(len(training))}
    provenance = {"results_source": "wikipedia", "wikipedia_revid": wiki.revid,
                  "fixtures_sha256": run["sources"]["fixtures"]["sha256"], "run_id": stamp}
    for i, row in enumerate(window.itertuples()):
        key = fixture_key(row.kickoff_utc, row.home, row.away)
        p = [float(x) for x in champ_p[i]]
        existing = existing_rows[i]
        ev = evidence[(row.home, row.away)]
        schedule = ev.snapshot()
        mid = timing.match_id(CURRENT_SEASON, row.home, row.away)
        best_kickoff = ev.source_kickoff_utc or row.kickoff_utc.to_pydatetime()
        if existing is None:
            mh, ma = model._team_name(row.home), model._team_name(row.away)
            v2 = champion_payload_v2(
                model, params, mh, ma, p_1x2=p, registry_champion=registry["champion"],
                training_matches=len(training), training_sha256=data_hash, training_cutoff=as_of.date().isoformat(),
                newest_training_date=newest_training,
                recent_matches={row.home: int(recent_counts.get(row.home, 0)),
                                row.away: int(recent_counts.get(row.away, 0))},
                match_id=mid, season=CURRENT_SEASON, schedule=schedule,
                warnings=[f"timing basis {schedule['timing_basis']}"]
                if schedule["timing_basis"] in ("listing_window_assumption", "wikipedia_club_disagree") else [])
            ledger.record_prediction(
                fixture_key=key, predicted_at=now, kickoff_at=best_kickoff,
                p_home=p[0], p_draw=p[1], p_away=p[2], model_version=params["model_version"],
                expected_goals_home=detail[i]["expected_goals_home"],
                expected_goals_away=detail[i]["expected_goals_away"],
                code_sha=run["code_sha"], data_snapshot_hash=data_hash,
                extra={**common, "prior_only": prior_only[i], **provenance,
                       "top_scorelines": detail[i]["top_scorelines"], **v2})
            added += 1
            status = "recorded"
        else:
            kept += 1
            status = "already_in_ledger" if existing["fixture_key"] == key else \
                f"already_forecast_as {existing['fixture_key']}"
        ledger_key = key if existing is None else existing["fixture_key"]
        ledger.record_decision(run_id=stamp, decided_at=now, match_id=mid, fixture_key=ledger_key,
                               decision=status if status == "recorded" else "already_in_ledger",
                               reason="eligible", effective_kickoff_utc=gate[(row.home, row.away)].earliest_kickoff_utc,
                               timing_basis=schedule["timing_basis"])
        have = {c["model_id"] for c in ledger.challenger_predictions() if c["fixture_key"] == ledger_key}
        kickoff = datetime.fromisoformat(existing["kickoff_at"]) if existing else best_kickoff
        kickoff = min(kickoff, row.kickoff_utc.to_pydatetime(), best_kickoff)
        if existing is not None and challengers and set(registered) - have:
            # A challenger added after the champion forecast must not see more
            # information than the champion had (identical-information pairing).
            champ_n = json.loads(existing["payload_json"]).get("extra", {}).get("training_matches")
            if champ_n != int(len(training)):
                ledger.log_issue("warning", "challenger_not_recorded_information_changed",
                                 f"champion forecast used {champ_n} training matches, this run has "
                                 f"{len(training)}; challengers not recorded for this fixture",
                                 fixture_key=ledger_key, run_id=stamp, at=now)
                have = set(registered)
        for model_id, values in challengers.items():
            if model_id not in registered or model_id in have or now >= kickoff:
                continue
            q = [float(x) for x in values[i]]
            q = [x / sum(q) for x in q]
            ledger.record_challenger_prediction(
                model_id=model_id, fixture_key=ledger_key, predicted_at=now, kickoff_at=kickoff,
                p_home=q[0], p_draw=q[1], p_away=q[2], model_version=registered[model_id]["model_version"],
                code_sha=run["code_sha"], data_snapshot_hash=data_hash,
                extra={**({"elo_diff": float(challengers["_elo_diff"][i])} if "_elo_diff" in challengers else {}),
                       **(challengers.get(f"_{model_id}_meta") or [{}] * (i + 1))[i],
                       "training_matches": int(len(training)), **provenance,
                       **challenger_payload_v2(registered[model_id], training_matches=len(training),
                                               training_sha256=data_hash, training_cutoff=as_of.date().isoformat(),
                                               match_id=mid, schedule=schedule)})
            added_ch += 1
        forecasts.append({"fixture_key": key, "kickoff_utc": row.kickoff_utc.isoformat(),
                          "home": row.home, "away": row.away, "p_home": round(p[0], 4),
                          "p_draw": round(p[1], 4), "p_away": round(p[2], 4),
                          "prior_only": prior_only[i], "status": status,
                          "timing_basis": schedule["timing_basis"],
                          "earliest_plausible_kickoff_utc": schedule["earliest_plausible_kickoff_utc"]})
    run.update({"status": "ok", "training_matches": int(len(training)), "training_data_sha256": data_hash,
                "forecasts_recorded": added, "forecasts_already_in_ledger": kept,
                "challenger_forecasts_recorded": added_ch, "forecasts": forecasts})
    for f in forecasts:
        log.info("%s %s v %s H %.3f D %.3f A %.3f [%s]", f["kickoff_utc"][:16], f["home"], f["away"],
                 f["p_home"], f["p_draw"], f["p_away"], f["status"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
