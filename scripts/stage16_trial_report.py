#!/usr/bin/env python3
"""Prospective-trial accounting and metrics (Stage 16, sections 7-8).

Reads a ledger (read-only) and optionally Wikipedia club-season kickoff
evidence and a LOCAL football-data.co.uk CSV for market comparison. Writes
aggregate JSON + Markdown only (no per-match odds). Never writes the ledger.

  python scripts/stage16_trial_report.py --ledger results/prospective/ledger.sqlite \
      --fixtures-json data/raw/live/of_2026-27.json --club-schedules-snapshot clubs.json \
      [--market-csv data/private/odds/E0_2627.csv] --out results/stage16/trial
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from stages.stage1.data_store import canonical_team  # noqa: E402
from stages.stage1.live_sources import load_openfootball_fixtures  # noqa: E402
from stages.stage16 import fixture_timing as timing, metrics as M  # noqa: E402
from stages.stage16.club_schedules import load_club_snapshots  # noqa: E402
from stages.stage16.payload import payload_version  # noqa: E402
from stages.stage17 import calibration as CAL  # noqa: E402
from stages.stage9.prospective_ledger import ProspectiveLedger, match_identity  # noqa: E402

SEASON = "2026-27"


def market_probs(csv: Path):
    """Proportionally de-vigged B365 early and closing 1X2 by (home, away)."""
    d = pd.read_csv(csv, encoding="utf-8-sig")
    out = {}
    for r in d.itertuples():
        key = (canonical_team(r.HomeTeam), canonical_team(r.AwayTeam))
        entry = {}
        for name, cols in (("early", ("B365H", "B365D", "B365A")), ("closing", ("B365CH", "B365CD", "B365CA"))):
            if all(hasattr(r, c) and pd.notna(getattr(r, c)) for c in cols):
                inv = np.array([1 / float(getattr(r, c)) for c in cols])
                entry[name] = inv / inv.sum()
                entry[f"{name}_overround"] = float(inv.sum() - 1)
        out[key] = entry
    return out


def build(ledger_path: Path, fixtures_json: Path, club_snapshot: Path | None, now: datetime,
          trial_start: datetime, market_csv: Path | None) -> dict:
    fixtures = load_openfootball_fixtures(fixtures_json)
    pages = load_club_snapshots(club_snapshot) if club_snapshot else []
    evidence, _ = timing.build_evidence(fixtures, pages, now=now)
    with ProspectiveLedger(ledger_path, read_only=True) as led:
        preds = led.predictions()
        by_match = {match_identity(p["fixture_key"])[1:]: p for p in preds}
        decisions = led.decisions()
        accounting, settled = [], []
        horizon = now + timedelta(days=7)
        for (home, away), ev in sorted(evidence.items()):
            ko = ev.played_kickoff_utc or ev.source_kickoff_utc or ev.listing_kickoff_utc
            pred = by_match.get((home, away))
            in_trial = pred is not None or (ko is not None and trial_start <= ko <= horizon)
            if not in_trial:
                continue
            row = {"match": f"{home} v {away}", "kickoff_best_utc": ko.isoformat() if ko else None,
                   "evidence_status": ev.status}
            if pred is None:
                mine = [d for d in decisions if d["match_id"] == timing.match_id(SEASON, home, away)]
                if mine:
                    row.update(state="not_forecast", reason=mine[-1]["reason"])
                elif ko is not None and ko > now:
                    row.update(state="awaiting_scheduled_run",
                               reason="kickoff after this report; next scheduled run will decide")
                else:
                    row.update(state="missed", reason="no forecast and no decision record (pre-Stage-16 run "
                                                      "or the match fell between runs)")
            else:
                st = led.fixture_status(pred["fixture_key"], now)
                verdict = timing.timing_verdict(datetime.fromisoformat(pred["predicted_at"]), ev)
                row.update(state=st.status, fixture_key=pred["fixture_key"], reason=st.reason,
                           timing=verdict["verdict"], lead_hours=verdict.get("lead_hours"),
                           payload_version=payload_version(json.loads(pred["payload_json"])))
                if st.scorable:
                    settled.append((pred, st))
            accounting.append(row)
        counts = pd.Series([r["state"] for r in accounting]).value_counts().to_dict()
        result = {"generated_at": now.isoformat(), "ledger_fingerprint": led.fingerprint(),
                  "champion_forecasts": len(preds), "trial_start": trial_start.isoformat(),
                  "accounting_counts": {k: int(v) for k, v in counts.items()}, "accounting": accounting,
                  "timing": {k: int(v) for k, v in pd.Series([r.get("timing") for r in accounting
                                                              if r.get("timing")]).value_counts().items()}}
        if not settled:
            result["metrics"] = {"note": "no settled forecasts"}
            return result
        outcomes = [st.outcome for _, st in settled]
        dates = [p["kickoff_at"][:10] for p, _ in settled]
        P = np.array([[p["p_home"], p["p_draw"], p["p_away"]] for p, _ in settled])
        homes = [match_identity(p["fixture_key"])[1] for p, _ in settled]
        aways = [match_identity(p["fixture_key"])[2] for p, _ in settled]
        champ = M.scores(P, outcomes, dates)
        champ["ece"] = M.ece(P, outcomes)
        champ["reliability"] = M.reliability(P, outcomes)
        champ["by_max_probability"] = M.by_max_probability(P, outcomes)
        champ["by_team"] = M.by_team(P, outcomes, homes, aways)
        champ["class_calibration"] = class_calibration(P, outcomes)
        score_rows = []
        for p, st in settled:
            extra = json.loads(p["payload_json"]).get("extra", {})
            score_rows.append({"home_goals": st.home_goals, "away_goals": st.away_goals,
                               "expected_goals_home": p["expected_goals_home"],
                               "expected_goals_away": p["expected_goals_away"],
                               "top_scorelines": extra.get("top_scorelines"),
                               "score_grid": (extra.get("distribution") or {}).get("score_grid")})
        champ["scores"] = M.score_metrics(score_rows)
        champ["scores"]["note"] = ("xG and top scorelines are stored for rows recorded after Stage 13; the exact-"
                                   "score log-loss needs the v2 score grid (rows recorded from Stage 16 on). "
                                   "Values for older rows are NOT back-filled.")
        result["metrics"] = {"champion": champ, "competition": "Premier League 2026-27 (only competition)"}
        keys = [p["fixture_key"] for p, _ in settled]
        ch = {}
        for c in led.challenger_predictions():
            ch.setdefault(c["model_id"], {})[c["fixture_key"]] = c
        comps = {}
        for model_id, rows in ch.items():
            idx = [i for i, k in enumerate(keys) if k in rows]
            if not idx:
                continue
            Q = np.array([[rows[keys[i]]["p_home"], rows[keys[i]]["p_draw"], rows[keys[i]]["p_away"]] for i in idx])
            sub_o = [outcomes[i] for i in idx]
            sub_d = [dates[i] for i in idx]
            comps[model_id] = {"scores": M.scores(Q, sub_o, sub_d),
                               "minus_champion": M.paired_difference(Q, P[idx], sub_o, sub_d)}
        result["metrics"]["challengers"] = comps
        if market_csv:
            mk = market_probs(market_csv)
            mres = {}
            for name in ("early", "closing"):
                idx = [i for i in range(len(keys)) if name in mk.get((homes[i], aways[i]), {})]
                if not idx:
                    continue
                Q = np.array([mk[(homes[i], aways[i])][name] for i in idx])
                sub_o, sub_d = [outcomes[i] for i in idx], [dates[i] for i in idx]
                mres[name] = {"scores": M.scores(Q, sub_o, sub_d),
                              "champion_minus_market": M.paired_difference(P[idx], Q, sub_o, sub_d),
                              "mean_overround": float(np.mean([mk[(homes[i], aways[i])][f"{name}_overround"]
                                                               for i in idx]))}
            mres["timing_caveat"] = ("football-data.co.uk early odds are collected on Fridays (weekend) / "
                                     "Tuesdays (midweek); ALEA forecasts were recorded earlier, so the market "
                                     "had more information. Closing odds are at kickoff. Aggregates only.")
            result["metrics"]["market"] = mres
    return result


DRAW_ALARM_P = 0.01   # Stage 17 monitoring rule (docs/STAGE17_DRAW_MONITORING.md); a flag to investigate, never an automatic model change


def class_calibration(P, outcomes) -> dict:
    """Stage 17: observed vs expected count per class, and the exact Poisson-binomial
    test of the observed draw count against the forecasts' own P(D)."""
    y = M.labels_to_index(outcomes)
    out = {}
    for k, name in enumerate(("home", "draw", "away")):
        o = np.asarray(y) == k
        out[name] = {"observed": int(o.sum()), "expected": float(P[:, k].sum()),
                     "observed_rate_wilson95": list(CAL.wilson(int(o.sum()), len(o))),
                     "predicted_as_argmax": int((P.argmax(1) == k).sum())}
    t = CAL.poisson_binomial_tail(P[:, 1], out["draw"]["observed"])
    out["draw_count_test"] = t
    out["draw_alarm"] = bool(t["two_sided"] < DRAW_ALARM_P)
    return out


def fmt_ci(ci):
    return "n/a" if ci is None else f"[{ci[0]:+.4f}, {ci[1]:+.4f}]"


def render(res: dict, title: str) -> str:
    L = [f"# {title}", "", f"Generated {res['generated_at']}. Ledger fingerprint `{res['ledger_fingerprint'][:16]}`; "
         f"{res['champion_forecasts']} champion forecasts.", "", "## Accounting", "",
         "| State | Fixtures |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in sorted(res["accounting_counts"].items())]
    L += ["", f"Timing verification of recorded forecasts against the kickoff of record: {res['timing']}.", ""]
    m = res.get("metrics", {})
    if "champion" not in m:
        return "\n".join(L + ["No settled forecasts."]) + "\n"
    c = m["champion"]
    L += ["## Champion (settled fixtures)", "", "| Metric | Value | 95% CI |", "|---|---|---|"]
    for k in ("log_loss", "brier", "rps", "accuracy"):
        L.append(f"| {k} | {c[k]:.4f} | {fmt_ci(c[k + '_ci95'])} |")
    L += [f"", f"CI method: {c['ci_method']}.", f"", f"n = {c['n']} in {c['n_week_blocks']} week blocks. Recall H/D/A: "
          + ", ".join(f"{k} {'n/a' if v is None else f'{v:.2f}'}" for k, v in c["recall"].items())
          + f". Outcomes {c['outcome_counts']}, predicted {c['predicted_counts']}. ECE {c['ece']:.3f}.", ""]
    s = c["scores"]
    if "xg_mae" in s:
        L.append(f"xG MAE (n={s['xg_mae']['n']}): home {s['xg_mae']['home']:.2f}, away {s['xg_mae']['away']:.2f}, "
                 f"total goals {s['xg_mae']['total_goals']:.2f}.")
    if "top_scoreline" in s:
        t = s["top_scoreline"]
        L.append(f"Top scoreline (n={t['n']}): top-1 hit {t['top1_hit_rate']:.2f} (model expected "
                 f"{t['top1_expected_rate']:.2f}), top-5 hit {t['top5_hit_rate']:.2f}.")
    L.append(f"Exact-score log-loss: {s.get('exact_score_log_loss', 'not available (no settled v2 rows yet)')}.")
    cc = c.get("class_calibration")
    if cc:
        t = cc["draw_count_test"]
        L += ["", "### Class-wise counts (Stage 17)", "", "| Class | Observed | Expected from forecasts | Most-likely picks |",
              "|---|---|---|---|"]
        L += [f"| {k} | {cc[k]['observed']} | {cc[k]['expected']:.1f} | {cc[k]['predicted_as_argmax']} |"
              for k in ("home", "draw", "away")]
        L += ["", f"Draw count vs the forecasts' own P(D) (exact Poisson-binomial): P(X >= observed) = "
                  f"{t['p_at_least']:.3f}, two-sided {t['two_sided']:.3f}. Draw alarm (two-sided < {DRAW_ALARM_P}): "
                  f"{'RAISED - investigate' if cc['draw_alarm'] else 'not raised'}."]
    L += ["", "### Calibration", "", "| Bin | n | Mean forecast | Observed |", "|---|---|---|---|"]
    for r in c["reliability"]:
        if r["n"]:
            L.append(f"| {r['bin']} | {r['n']} | {r['mean_forecast']:.3f} | {r['observed_rate']:.3f} |")
    L += ["", "### By maximum probability", "", "| Range | n | Accuracy | Log-loss |", "|---|---|---|---|"]
    for r in c["by_max_probability"]:
        L.append(f"| {r['max_probability']} | {r['n']} | {r['accuracy']:.2f} | {r['log_loss']:.3f} |")
    L += ["", "Per-team log-loss is in the JSON file (1-4 matches per team; not interpretable on its own).", ""]
    if m.get("challengers"):
        L += ["## Challengers (identical fixtures)", "", "| Model | n | Log-loss | minus champion | 95% CI |",
              "|---|---|---|---|---|"]
        for k, v in m["challengers"].items():
            d = v["minus_champion"]["log_loss"]
            L.append(f"| {k} | {v['scores']['n']} | {v['scores']['log_loss']:.4f} | {d['mean']:+.4f} | "
                     f"{fmt_ci(d['ci95'])} |")
        L.append("")
    if m.get("market"):
        L += ["## Market (football-data.co.uk B365, de-vigged, local file, aggregates only)", "",
              "| Odds | n | Market log-loss | Champion minus market | 95% CI |", "|---|---|---|---|---|"]
        for k in ("early", "closing"):
            if k in m["market"]:
                v = m["market"][k]
                d = v["champion_minus_market"]["log_loss"]
                L.append(f"| {k} | {v['scores']['n']} | {v['scores']['log_loss']:.4f} | {d['mean']:+.4f} | "
                         f"{fmt_ci(d['ci95'])} |")
        L += ["", m["market"]["timing_caveat"], ""]
    L += ["## Limitations", "",
          "- A few dozen fixtures cannot separate models whose true log-loss differs by 0.005-0.02; about 920 "
          "paired fixtures are needed to detect 0.005 (Stage 15 power analysis). No superiority claim is made.",
          "- Market odds come from a personal-use source and are never stored in the public ledger."]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--fixtures-json", required=True)
    ap.add_argument("--club-schedules-snapshot", default=None)
    ap.add_argument("--market-csv", default=None)
    ap.add_argument("--now", default=None)
    ap.add_argument("--trial-start", default="2026-11-27T00:00:00+00:00")
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="ALEA prospective trial report")
    a = ap.parse_args(argv)
    if a.market_csv and os.environ.get("GITHUB_ACTIONS") == "true":
        raise SystemExit("--market-csv is a local personal-use file and is refused in GitHub Actions")
    now = datetime.fromisoformat(a.now) if a.now else datetime.now(timezone.utc)
    res = build(Path(a.ledger), Path(a.fixtures_json),
                Path(a.club_schedules_snapshot) if a.club_schedules_snapshot else None, now,
                datetime.fromisoformat(a.trial_start), Path(a.market_csv) if a.market_csv else None)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    out.with_suffix(".md").write_text(render(res, a.title))
    print(json.dumps({k: res[k] for k in ("accounting_counts", "timing")}, indent=1))


if __name__ == "__main__":
    main()
