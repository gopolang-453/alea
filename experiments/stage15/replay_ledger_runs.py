#!/usr/bin/env python3
"""Stage 15 / E15-01: exact replay of recorded prospective runs.

For every run in the public ledger, rebuild the champion's training frame from the
recorded sources (OpenFootball historical files, the OpenFootball 2026-27 fixture file
whose SHA-256 is recorded, and the recorded Wikipedia revision id), with and without the
2019-20 date correction, and compare the SHA-256 of the frame with the
``training_data_sha256`` / ``data_snapshot_hash`` recorded at forecast time.

If a reconstruction's hash matches, the frame is the exact information set the forecast
used, so the champion can be refitted on it and its probabilities compared with the ledger
to ~1e-12, and the 66-date experiment (ALEA-A01) can be run as an exact replay instead of a
reconstruction.

Never writes to the ledger. Usage:
    python experiments/stage15/replay_ledger_runs.py --ledger /path/to/ledger.sqlite \
        --runs-dir /path/to/runs --out results/stage15/replay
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

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import scripts.fetch_openfootball as fof  # noqa: E402
import scripts.run_prospective_forecast as rpf  # noqa: E402
from stages.stage1.live_sources import attach_kickoffs, load_wikipedia_snapshot  # noqa: E402

LONDON = rpf.LONDON


def build(now: datetime, wiki_path: Path, fixtures_path: Path, hist_dir: Path, corrected: bool):
    fixtures = rpf.load_fixtures(fixtures_path)
    wiki = load_wikipedia_snapshot(wiki_path)
    current = attach_kickoffs(wiki.results, fixtures)
    original = fof._checked_match_date
    if not corrected:
        # Raw upstream date, no repair: reproduces the pre-1e75358 parser behaviour.
        fof._checked_match_date = lambda raw, season, index, corrections: str(raw)
    try:
        training = rpf.build_training(hist_dir, current, now, require_past_kickoff=False)
    finally:
        fof._checked_match_date = original
    digest = hashlib.sha256(training.to_csv(index=False).encode()).hexdigest()
    return training, digest


def fit_and_predict(training: pd.DataFrame, now: datetime, pairs, xi=0.0018, reg=1.0):
    model = rpf.load_model_module("v2.4.1")
    mt = training.copy()
    for c in ("HomeTeam", "AwayTeam"):
        mt[c] = mt[c].map(model._team_name)
    as_of = pd.Timestamp(now.astimezone(LONDON).date())
    params = model.fit_model(mt, xi=xi, reg=reg, verbose=False, as_of_date=as_of)
    out = {}
    for key, home, away in pairs:
        mh, ma = model._team_name(home), model._team_name(away)
        p = np.asarray(model._predict_outcome_probs(params, mh, ma, allow_new_teams=True)[:3], float)
        pred = model.predict(params, mh, ma, allow_new_teams=True)
        out[key] = {"p": (p / p.sum()).tolist(), "xg": [pred["lambda_home"], pred["lambda_away"]]}
    return params, out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--runs-dir", action="append", required=True)
    ap.add_argument("--wiki-dir", default=str(ROOT / "data/replay"))
    ap.add_argument("--fixtures", default=str(ROOT / "data/replay/fixtures_2026-27.json"))
    ap.add_argument("--historical-dir", default=str(ROOT / "data/raw/openfootball"))
    ap.add_argument("--out", default=str(ROOT / "results/stage15/replay"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(a.ledger)
    con.row_factory = sqlite3.Row
    preds = [dict(r) for r in con.execute("SELECT * FROM predictions")]
    outcomes = {r["fixture_key"]: dict(r) for r in con.execute("SELECT * FROM outcomes")}

    runs = []
    for d in a.runs_dir:
        for f in sorted(Path(d).glob("run_*.json")):
            runs.append(json.loads(f.read_text()))
    report = {"generated_at": datetime.utcnow().isoformat() + "Z", "runs": []}
    for run in runs:
        recorded = run.get("training_data_sha256")
        revid = (run.get("sources") or {}).get("results", {}).get("revid")
        now = datetime.fromisoformat(run["run_at_utc"])
        made_here = [p for p in preds if p["predicted_at"] == run["run_at_utc"]]
        if revid is None and made_here:
            # The first run (24 Nov 14:36) predates source recording in run JSON; its
            # forecasts were made against Wikipedia revision 1387424026 (the only revision
            # between 23 Nov 22:06 and the 24 Nov 16:01 run, which records that revid).
            revid = 1387424026
        if revid is None:
            continue
        wiki_path = Path(a.wiki_dir) / f"wiki_{revid}.json"
        entry = {"run_id": run.get("run_id"), "run_at_utc": run["run_at_utc"], "code_sha": run.get("code_sha"),
                 "wikipedia_revid": revid, "recorded_training_sha256": recorded,
                 "recorded_training_matches": run.get("training_matches"), "variants": {}}
        frames = {}
        for corrected in (True, False):
            tr, h = build(now, wiki_path, Path(a.fixtures), Path(a.historical_dir), corrected)
            name = "corrected_dates" if corrected else "uncorrected_2019_20_dates"
            frames[name] = tr
            entry["variants"][name] = {"sha256": h, "n": int(len(tr)), "matches_recorded_hash": h == recorded}
        entry["exact_variant"] = next((k for k, v in entry["variants"].items() if v["matches_recorded_hash"]), None)
        if made_here:
            pairs = [(p["fixture_key"], *p["fixture_key"].split("|")[1:]) for p in made_here]
            fits = {}
            for name, tr in frames.items():
                params, res = fit_and_predict(tr, now, pairs)
                fits[name] = res
            rows = []
            for p in sorted(made_here, key=lambda r: r["fixture_key"]):
                k = p["fixture_key"]
                rec = [p["p_home"], p["p_draw"], p["p_away"]]
                row = {"fixture_key": k, "recorded": rec}
                for name in fits:
                    row[name] = fits[name][k]["p"]
                    row[f"max_abs_diff_vs_recorded_{name}"] = float(np.max(np.abs(np.subtract(fits[name][k]["p"], rec))))
                o = outcomes.get(k)
                row["outcome"] = o["outcome"] if o else None
                rows.append(row)
            entry["forecasts"] = rows
            c, u = "corrected_dates", "uncorrected_2019_20_dates"
            d = np.array([np.subtract(r[c], r[u]) for r in rows])
            entry["date_effect_corrected_minus_uncorrected_pp"] = {
                "mean_abs": float(np.mean(np.abs(d)) * 100), "max_abs": float(np.max(np.abs(d)) * 100)}
            settled = [r for r in rows if r["outcome"]]
            if settled:
                idx = {"H": 0, "D": 1, "A": 2}
                for name in ("recorded", c, u):
                    entry.setdefault("log_loss_settled", {})[name] = float(
                        -np.mean([np.log(r[name][idx[r["outcome"]]]) for r in settled]))
                entry["n_settled"] = len(settled)
        report["runs"].append(entry)
        print(json.dumps({k: v for k, v in entry.items() if k != "forecasts"}, indent=1))
    (out / "replay_report.json").write_text(json.dumps(report, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
