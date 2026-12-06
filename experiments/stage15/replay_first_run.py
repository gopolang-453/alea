#!/usr/bin/env python3
"""Stage 15 / E15-01b: exact replay of the first prospective run (2026-11-24T14:36:11Z).

That run (code a9b812a / 1e75358, the source of the eight forecasts examined in Stage 14)
took current-season results from a local football-data.co.uk ``E0.csv`` rather than
Wikipedia. This script rebuilds its training frame with the code of commit 1e75358
(extracted to --code-dir), restricted to results dated <= 2026-11-23, with and without the
2019-20 date correction, checks the frame hash against the recorded
``3768d90f115ce4bdd4d39155b9d128033a10dbcbcfa97dbe43b12cea1cface50``, refits the frozen
champion on both frames and compares with the recorded ledger probabilities.

The odds CSV is read locally only; no odds or per-match third-party data is written.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

RECORDED = "3768d90f115ce4bdd4d39155b9d128033a10dbcbcfa97dbe43b12cea1cface50"
RUN_AT = "2026-11-24T14:36:11.901854+00:00"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--code-dir", required=True, help="checkout of commit 1e75358 (git archive)")
    ap.add_argument("--fd-csv", required=True, help="local football-data E0.csv for 2026-27")
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--historical-dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.code_dir)
    import scripts.fetch_openfootball as fof
    import scripts.run_prospective_forecast as r
    import alea_predictor_v2_4_1 as model

    now = datetime.fromisoformat(RUN_AT)
    raw = pd.read_csv(a.fd_csv, encoding="utf-8-sig")
    sub = raw[pd.to_datetime(raw.Date, dayfirst=True) <= "2026-11-23"]
    tmp = Path(a.out) / "_fd_subset.tmp.csv"
    Path(a.out).mkdir(parents=True, exist_ok=True)
    sub.to_csv(tmp, index=False)
    current = r.load_results_csv(tmp)
    tmp.unlink()

    frames = {}
    for corrected in (True, False):
        orig = fof._checked_match_date
        if not corrected:
            fof._checked_match_date = lambda raw_date, s, i, c: str(raw_date)
        try:
            tr = r.build_training(Path(a.historical_dir), current, now)
        finally:
            fof._checked_match_date = orig
        frames["corrected_dates" if corrected else "uncorrected_2019_20_dates"] = tr

    con = sqlite3.connect(a.ledger)
    con.row_factory = sqlite3.Row
    preds = [dict(x) for x in con.execute("SELECT * FROM predictions WHERE predicted_at=?", (RUN_AT,))]
    outc = {x["fixture_key"]: x["outcome"] for x in con.execute("SELECT * FROM outcomes")}
    as_of = pd.Timestamp(now.astimezone(r.LONDON).date())
    report = {"run_at_utc": RUN_AT, "recorded_training_sha256": RECORDED, "variants": {}, "forecasts": []}
    fitted = {}
    for name, tr in frames.items():
        h = hashlib.sha256(tr.to_csv(index=False).encode()).hexdigest()
        mt = tr.copy()
        for c in ("HomeTeam", "AwayTeam"):
            mt[c] = mt[c].map(model._team_name)
        params = model.fit_model(mt, xi=0.0018, reg=1.0, verbose=False, as_of_date=as_of)
        fitted[name] = params
        report["variants"][name] = {"sha256": h, "n": int(len(tr)), "matches_recorded_hash": h == RECORDED,
                                    "home_adv": params["home_adv"], "rho": params["rho"]}
    idx = {"H": 0, "D": 1, "A": 2}
    for p in sorted(preds, key=lambda x: x["fixture_key"]):
        _, home, away = p["fixture_key"].split("|")
        row = {"fixture_key": p["fixture_key"], "recorded": [p["p_home"], p["p_draw"], p["p_away"]],
               "outcome": outc.get(p["fixture_key"])}
        for name, params in fitted.items():
            q = np.asarray(model._predict_outcome_probs(params, model._team_name(home), model._team_name(away),
                                                        allow_new_teams=True)[:3], float)
            q = q / q.sum()
            row[name] = q.tolist()
            row[f"max_abs_diff_vs_recorded_{name}"] = float(np.max(np.abs(q - row["recorded"])))
        report["forecasts"].append(row)
    c, u = "corrected_dates", "uncorrected_2019_20_dates"
    d = np.array([np.subtract(f[c], f[u]) for f in report["forecasts"]])
    report["date_effect_corrected_minus_uncorrected_pp"] = {"mean_abs": float(np.abs(d).mean() * 100),
                                                            "max_abs": float(np.abs(d).max() * 100)}
    s = [f for f in report["forecasts"] if f["outcome"]]
    report["log_loss_settled"] = {n: float(-np.mean([np.log(f[n][idx[f["outcome"]]]) for f in s]))
                                  for n in ("recorded", c, u)}
    report["n_settled"] = len(s)
    (Path(a.out) / "replay_first_run.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "forecasts"}, indent=1))
    for f in report["forecasts"]:
        print(f["fixture_key"][:44].ljust(44), [round(x, 4) for x in f["recorded"]],
              "dC=%.1e dU=%.1e" % (f[f"max_abs_diff_vs_recorded_{c}"], f[f"max_abs_diff_vs_recorded_{u}"]),
              f["outcome"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
