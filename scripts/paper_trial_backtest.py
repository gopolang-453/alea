#!/usr/bin/env python
"""Historical paper-betting backtest of the pre-declared rule (Stage 16, section 9).

Joins the 2,280 Stage 9 champion predictions (results/stage15/repro_v241) to
football-data.co.uk B365 odds held privately in data/private/odds/. Writes
aggregates only; no odds are written to the repository.

This is not evidence that ALEA can make money:
* xi was chosen on the development seasons (partly in-sample);
* early odds are collected Tue/Fri, not at a recorded ALEA decision time;
* one bookmaker; limits and stake acceptance are ignored.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from stages.stage1.data_store import canonical_team  # noqa: E402
from stages.stage16 import paper_trial as PT  # noqa: E402


def load_odds(odds_dir: Path) -> pd.DataFrame:
    frames = []
    for f in sorted(odds_dir.glob("E0_*.csv")):
        d = pd.read_csv(f, encoding="utf-8-sig")
        d = d.dropna(subset=["HomeTeam", "AwayTeam"]).copy()
        d["date"] = pd.to_datetime(d["Date"], dayfirst=True).dt.strftime("%Y-%m-%d")
        d["home"] = d.HomeTeam.map(canonical_team)
        d["away"] = d.AwayTeam.map(canonical_team)
        frames.append(d[["date", "home", "away", "FTR", "B365H", "B365D", "B365A", "B365CH", "B365CD", "B365CA"]])
    return pd.concat(frames, ignore_index=True)


def join(preds_csv: Path, odds_dir: Path) -> pd.DataFrame:
    p = pd.read_csv(preds_csv)
    p["home"] = p.home_team.map(canonical_team)
    p["away"] = p.away_team.map(canonical_team)
    m = p.merge(load_odds(odds_dir), on=["date", "home", "away"], how="left", validate="one_to_one")
    return m


def simulate(m: pd.DataFrame, min_edge: float) -> dict:
    rows, skipped = [], 0
    for r in m.itertuples():
        o = (r.B365H, r.B365D, r.B365A)
        if any(pd.isna(x) for x in o):
            skipped += 1
            continue
        s = PT.select_bet((r.p_home, r.p_draw, r.p_away), o, min_edge)
        if s["selection"] is None:
            continue
        rows.append({"date": r.date, "selection": s["selection"], "odds": s["odds"], "ev": s["best_ev"],
                     "profit": PT.profit(s["selection"], s["odds"], r.actual),
                     **PT.closing_columns(s["selection"], (r.B365CH, r.B365CD, r.B365CA))})
    bets = pd.DataFrame(rows)
    out = PT.bet_metrics(bets) if len(bets) else {"n_bets": 0}
    out["fixtures"] = int(len(m))
    out["fixtures_without_odds"] = skipped
    out["bet_share"] = out["n_bets"] / max(1, len(m) - skipped)
    if len(bets):
        out["mean_claimed_ev"] = float(bets.ev.mean())
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--predictions", type=Path, default=ROOT / "results/stage15/repro_v241/predictions.csv")
    ap.add_argument("--odds-dir", type=Path, default=ROOT / "data/private/odds")
    ap.add_argument("--rule", type=Path, default=PT.DEFAULT_RULE)
    ap.add_argument("--ledger", type=Path, default=None,
                    help="optional prospective ledger copy; its settled fixtures are scored and labelled INVALID "
                         "for betting (the odds were not observed at a recorded decision time)")
    ap.add_argument("--out", type=Path, default=ROOT / "results/stage16/paper_backtest")
    a = ap.parse_args(argv)
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print("refusing to read personal-use odds in CI", file=sys.stderr)
        return 2
    rule = PT.load_rule(a.rule)
    m = join(a.predictions, a.odds_dir)
    samples = {"all_2280": m, "holdout_2025_26": m[m.period != "development_walk_forward"],
               "development_2020_25": m[m.period == "development_walk_forward"]}
    res = {"rule_id": rule["rule_id"], "rule_sha256": rule["_sha256"], "declared_min_edge": rule["min_edge"],
           "known_biases": rule["historical_backtest"]["known_biases"], "samples": {}}
    for name, d in samples.items():
        res["samples"][name] = {f"{e:.2f}": simulate(d, e) for e in rule["reported_sensitivity_grid"]}
    if a.ledger:
        from stages.stage9.prospective_ledger import ProspectiveLedger
        with ProspectiveLedger(a.ledger, read_only=True) as led:
            rows = []
            for pr in led.predictions():
                eff = led.effective_outcome(pr["fixture_key"])
                if not eff:
                    continue
                o = {"outcome": eff[2]}
                d, h, aw = pr["fixture_key"].split("|")
                rows.append({"date": d, "home_team": h, "away_team": aw, "p_home": pr["p_home"],
                             "p_draw": pr["p_draw"], "p_away": pr["p_away"], "actual": o["outcome"],
                             "period": "prospective"})
        if rows:
            pp = pd.DataFrame(rows)
            pp["home"], pp["away"] = pp.home_team.map(canonical_team), pp.away_team.map(canonical_team)
            od = load_odds(a.odds_dir)
            od = od[od.date >= "2026-07-01"].drop(columns="date")  # ledger dates are listing dates; join on teams
            mm = pp.merge(od, on=["home", "away"], how="left", validate="one_to_one")
            res["prospective_invalid_timing"] = {
                "label": "INVALID AS A BETTING TEST: odds were collected after the forecasts, not at a recorded "
                         "decision time; reported only for completeness",
                **{f"{e:.2f}": simulate(mm, e) for e in rule["reported_sensitivity_grid"]}}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.with_suffix(".json").write_text(json.dumps(res, indent=2) + "\n")
    a.out.with_suffix(".md").write_text(render(res))
    print(render(res))
    return 0


def _ci(x):
    return f"[{x[0]:+.3f}, {x[1]:+.3f}]" if x else "n/a"


def render(res: dict) -> str:
    L = ["# Paper-betting backtest of the pre-declared rule", "",
         f"Rule `{res['rule_id']}` (sha256 `{res['rule_sha256'][:16]}`), pre-declared minimum edge "
         f"{res['declared_min_edge']:.2f}. Flat 1-unit stakes, one bet per fixture, B365 early odds (raw), "
         "CLV against B365 closing. Aggregates only; odds are personal-use data and are not committed.", "",
         "Known biases:"] + [f"- {b}" for b in res["known_biases"]] + [""]
    L += ["'Mean claimed EV' is the model's own EV of the bets it chose. Picking the largest of three noisy edges "
          "(often long-odds away prices) inflates it: a winner's-curse effect. The realised ROI is the evidence.", ""]
    samples = dict(res["samples"])
    if "prospective_invalid_timing" in res:
        g = dict(res["prospective_invalid_timing"])
        L += [f"Prospective ledger: {g.pop('label')}.", ""]
        samples["prospective_ledger (INVALID timing)"] = g
    for name, grid in samples.items():
        L += [f"## {name}", "",
              "| Min edge | Bets | Bet share | ROI | 95% CI | Max DD (units) | Mean claimed EV | CLV raw | Beat close | CLV de-vig EV | H/D/A bets |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for e, r in grid.items():
            if not r.get("n_bets"):
                L.append(f"| {e} | 0 | | | | | | | | | |")
                continue
            bs = r["by_selection"]
            mark = " (declared)" if float(e) == res["declared_min_edge"] else ""
            L.append(f"| {e}{mark} | {r['n_bets']} | {r['bet_share']:.2f} | {r['roi']:+.3f} | {_ci(r['roi_ci95'])} | "
                     f"{r['max_drawdown_units']:.1f} | {r['mean_claimed_ev']:+.3f} | {r.get('clv_raw_mean', float('nan')):+.3f} | "
                     f"{r.get('beat_closing_share', float('nan')):.2f} | {r.get('clv_devig_ev_mean', float('nan')):+.3f} | "
                     f"{bs['H']['n']}/{bs['D']['n']}/{bs['A']['n']} |")
        L.append("")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
