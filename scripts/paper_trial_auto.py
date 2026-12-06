#!/usr/bin/env python
"""Automated paper-trial step (paper only; no real money, no bookmaker account).

Run after the prospective forecast in the same workflow run:

1. load the odds (``--odds-json`` file, or The Odds API using ``ODDS_API_KEY``);
2. for every champion forecast that has no decision yet and whose kickoff is
   still in the future: store a ``pre_decision`` snapshot (provider timestamp)
   and apply the pre-declared rule (``config/paper_trial_rule.json``) at
   decision time = now. Forecasts without a matching price get no decision,
   and the reason is reported, so the decision count stays auditable;
3. store a ``closing`` snapshot for decided fixtures if the price was observed
   within the closing window before kickoff;
4. settle decisions whose fixtures have a result in the ledger (closing =
   latest closing snapshot, if any);
5. write an aggregate-only report (no raw odds) to ``--report``.

Exit codes: 0 ok, 4 blocked (no key and no odds file); any other failure raises.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from stages.stage16 import odds_capture as OC  # noqa: E402
from stages.stage16 import paper_trial as PT  # noqa: E402
from stages.stage9.prospective_ledger import ProspectiveLedger, split_fixture_key  # noqa: E402

BLOCKED = 4


def run(*, ledger_path: Path, store_path: Path, odds: dict, now: pd.Timestamp, rule_path: Path = PT.DEFAULT_RULE,
        closing_window_minutes: float = 90.0) -> dict:
    rule = PT.load_rule(rule_path)
    with ProspectiveLedger(ledger_path, read_only=True) as led:
        preds = led.predictions()
        outcomes = {p["fixture_key"]: led.effective_outcome(p["fixture_key"]) for p in preds}
    forecasts = []
    for p in preds:
        _, home, away = split_fixture_key(p["fixture_key"])
        forecasts.append({**p, "home": home, "away": away})
    prices = OC.parse(odds)
    m = OC.match_to_forecasts(prices, forecasts)
    rep = {"run_at": now.isoformat(), "rule_id": rule["rule_id"], "rule_sha256": rule["_sha256"],
           "odds_source": OC.SOURCE, "odds_fetched_at": odds.get("fetched_at"),
           "events_in_feed": len(odds.get("events", [])), "prices_parsed": len(prices),
           "unmatched_prices": m["skipped"], "decisions_made": [], "no_decision": {}, "closing_captured": [],
           "settled": []}
    fetched = pd.Timestamp(odds["fetched_at"])
    with PT.PaperTrialStore(store_path) as st:
        decided = {d["fixture_key"]: d for d in st.decisions() if d["rule_id"] == rule["rule_id"]}
        for f in forecasts:
            key = f["fixture_key"]
            price = m["matched"].get(key)
            ko = pd.Timestamp(f["kickoff_at"]).tz_convert("UTC")
            if price is not None:
                ko = min(ko, price.commence_utc)
            if key in decided:
                if price is not None and ko - pd.Timedelta(minutes=closing_window_minutes) <= price.observed_at < ko:
                    sid = st.add_odds(key, price.observed_at.isoformat(), "closing", price.odds,
                                      source=OC.SOURCE, bookmaker=price.bookmaker, now=fetched.isoformat())
                    rep["closing_captured"].append({"fixture_key": key, "snapshot_id": sid})
                continue
            if outcomes.get(key) is not None or ko <= now:
                rep["no_decision"][key] = "kickoff passed before any decision-time price was captured"
                continue
            if price is None:
                rep["no_decision"][key] = "no matching timestamped price in this run"
                continue
            sid = st.add_odds(key, price.observed_at.isoformat(), "pre_decision", price.odds,
                              source=OC.SOURCE, bookmaker=price.bookmaker, now=fetched.isoformat())
            dec_at = max(now, fetched)
            s = st.decide(fixture_key=key, prediction=f, kickoff_utc=ko.isoformat(), decided_at=dec_at.isoformat(),
                          odds_snapshot_id=sid, rule=rule)
            rep["decisions_made"].append({"fixture_key": key, "bet": s["selection"] is not None,
                                          "best_ev": round(s["best_ev"], 4)})
        settled = {r["decision_id"] for r in st.con.execute("SELECT decision_id FROM settlements")}
        for d in st.decisions():
            if d["id"] in settled:
                continue
            eff = outcomes.get(d["fixture_key"])
            if eff is None:
                continue
            c = st.con.execute("SELECT id FROM odds_snapshots WHERE fixture_key=? AND kind='closing' "
                               "ORDER BY observed_at DESC LIMIT 1", (d["fixture_key"],)).fetchone()
            settle_at = max(now, pd.Timestamp(d["kickoff_utc"]) + pd.Timedelta(hours=2))
            st.settle(d["id"], eff[2], settle_at.isoformat(), c["id"] if c else None)
            rep["settled"].append(d["fixture_key"])
        rep["store"] = st.report()
    return rep


def verify_append_only(before: Path, after: Path) -> list:
    """Every row present before must be present, unchanged, after. Returns problems."""
    import sqlite3
    problems = []
    b, a = sqlite3.connect(before), sqlite3.connect(after)
    try:
        for t in ("odds_snapshots", "decisions", "settlements"):
            old = b.execute(f"SELECT * FROM {t} ORDER BY id").fetchall()
            new = a.execute(f"SELECT * FROM {t} ORDER BY id LIMIT ?", (len(old),)).fetchall()
            if old != new:
                problems.append(f"{t}: pre-existing rows changed or removed")
    finally:
        b.close(); a.close()
    return problems


def public_summary(rep: dict) -> dict:
    """Aggregates only: no odds, no per-fixture prices (source terms forbid redistribution)."""
    st = rep.get("store", {})
    return {"status": rep.get("status"), "run_at": rep.get("run_at"), "rule_id": rep.get("rule_id"),
            "rule_sha256": rep.get("rule_sha256"), "odds_source": rep.get("odds_source"),
            "decisions_this_run": len(rep.get("decisions_made", [])),
            "forecasts_without_decision_this_run": len(rep.get("no_decision", {})),
            "closing_captured_this_run": len(rep.get("closing_captured", [])),
            "settled_this_run": len(rep.get("settled", [])),
            "store_totals": {k: st.get(k) for k in ("decisions", "no_bet", "bets_unsettled")},
            "metrics": st.get("metrics"),
            "note": "paper only; no real money. Raw odds stay in the encrypted private store."}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ledger", type=Path, required=True)
    ap.add_argument("--store", type=Path, default=ROOT / "data" / "private" / "paper_trial.sqlite")
    ap.add_argument("--odds-json", type=Path, help="saved Odds API response (tests / offline); else fetch")
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--now", default=None)
    ap.add_argument("--public-summary", type=Path, default=None)
    ap.add_argument("--verify-before", type=Path, default=None,
                    help="only check that --store preserves every row of this earlier copy, then exit")
    a = ap.parse_args(argv)
    if a.verify_before:
        problems = verify_append_only(a.verify_before, a.store)
        print(json.dumps({"ok": not problems, "problems": problems}))
        return 0 if not problems else 1
    now = pd.Timestamp(a.now) if a.now else pd.Timestamp(datetime.now(timezone.utc))
    try:
        odds = json.loads(a.odds_json.read_text()) if a.odds_json else OC.fetch()
    except OC.OddsCaptureError as exc:
        a.report.parent.mkdir(parents=True, exist_ok=True)
        a.report.write_text(json.dumps({"status": "BLOCKED", "reason": str(exc), "run_at": now.isoformat()}, indent=1))
        print(f"paper trial BLOCKED: {exc}", file=sys.stderr)
        return BLOCKED
    rep = run(ledger_path=a.ledger, store_path=a.store, odds=odds, now=now)
    rep["status"] = "ok"
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(rep, indent=1, default=str))
    if a.public_summary:
        a.public_summary.parent.mkdir(parents=True, exist_ok=True)
        a.public_summary.write_text(json.dumps(public_summary(rep), indent=1, default=str))
    print(json.dumps({k: rep[k] for k in ("status", "prices_parsed")} |
                     {"decisions": len(rep["decisions_made"]), "settled": len(rep["settled"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
