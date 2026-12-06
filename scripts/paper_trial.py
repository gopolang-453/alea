#!/usr/bin/env python
"""Prospective paper-betting trial CLI (paper only; no real money).

  add-odds     record a timestamped odds snapshot (pre_decision or closing)
  decide       apply the pre-declared rule to a ledger forecast and a pre-decision snapshot
  settle       settle decisions whose fixtures have a result in the ledger
  report       aggregate ROI, drawdown, CLV with CIs

The store defaults to data/private/paper_trial.sqlite (git-ignored).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from stages.stage16 import paper_trial as PT  # noqa: E402
from stages.stage9.prospective_ledger import ProspectiveLedger  # noqa: E402

DEFAULT_STORE = ROOT / "data" / "private" / "paper_trial.sqlite"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--store", type=Path, default=DEFAULT_STORE)
    ap.add_argument("--rule", type=Path, default=PT.DEFAULT_RULE)
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("add-odds")
    o.add_argument("--fixture-key", required=True)
    o.add_argument("--observed-at", required=True, help="ISO timestamp with timezone")
    o.add_argument("--kind", choices=("pre_decision", "closing"), required=True)
    o.add_argument("--odds", nargs=3, type=float, required=True, metavar=("HOME", "DRAW", "AWAY"))
    o.add_argument("--source", required=True)
    o.add_argument("--bookmaker", required=True)
    d = sub.add_parser("decide")
    d.add_argument("--ledger", type=Path, required=True)
    d.add_argument("--fixture-key", required=True)
    d.add_argument("--kickoff-utc", required=True)
    d.add_argument("--odds-snapshot-id", type=int, required=True)
    d.add_argument("--decided-at", default=None, help="defaults to now (UTC)")
    s = sub.add_parser("settle")
    s.add_argument("--ledger", type=Path, required=True)
    s.add_argument("--closing-snapshot", action="append", default=[], metavar="FIXTURE_KEY=ID")
    sub.add_parser("report")
    a = ap.parse_args(argv)
    now = datetime.now(timezone.utc).isoformat()
    with PT.PaperTrialStore(a.store) as st:
        if a.cmd == "add-odds":
            print(st.add_odds(a.fixture_key, a.observed_at, a.kind, a.odds, source=a.source,
                              bookmaker=a.bookmaker, now=now))
        elif a.cmd == "decide":
            with ProspectiveLedger(a.ledger, read_only=True) as led:
                pred = led.get_prediction(a.fixture_key)
            if pred is None:
                print("no champion forecast for this fixture in the ledger", file=sys.stderr)
                return 1
            print(json.dumps(st.decide(fixture_key=a.fixture_key, prediction=pred, kickoff_utc=a.kickoff_utc,
                                       decided_at=a.decided_at or now, odds_snapshot_id=a.odds_snapshot_id,
                                       rule=PT.load_rule(a.rule)), indent=1))
        elif a.cmd == "settle":
            closing = dict(x.split("=", 1) for x in a.closing_snapshot)
            settled = {r["decision_id"] for r in st.con.execute("SELECT decision_id FROM settlements")}
            with ProspectiveLedger(a.ledger, read_only=True) as led:
                for dec in st.decisions():
                    if dec["id"] in settled:
                        continue
                    eff = led.effective_outcome(dec["fixture_key"])
                    if eff:
                        cid = closing.get(dec["fixture_key"])
                        pr = st.settle(dec["id"], eff[2], now, int(cid) if cid else None)
                        print(f"{dec['fixture_key']}: {eff[2]} profit {pr:+.2f}")
        else:
            print(json.dumps(st.report(), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
