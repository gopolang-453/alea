"""E15-01b: baseline reproduction tables (champion v2.4.1 committed predictions, dev model rerun, market) on identical fixtures."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parents[2]))
import numpy as np, pandas as pd, harness as H

R = H.ROOT / "results"
champ = pd.read_csv(R / "stage9_mle/predictions.csv", parse_dates=["date"])
dev = pd.read_csv(R / "stage15/repro_dev/predictions.csv", parse_dates=["date"])
v00 = pd.read_csv(R / "stage15/variants/V00.csv", parse_dates=["date"])
data = H.join_odds(H.load_results(), H.load_footballdata()).rename(columns={"Date": "date", "HomeTeam": "home_team", "AwayTeam": "away_team"})
k = ["date", "home_team", "away_team"]
m = champ.merge(dev[k + ["p_home", "p_draw", "p_away"]], on=k, suffixes=("", "_dev"), validate="one_to_one") \
         .merge(v00[k + ["lam", "mu", "p_exact", "top_score", "FTHG", "FTAG"]], on=k, validate="one_to_one") \
         .merge(data[k + ["B365CH", "B365CD", "B365CA", "B365H", "B365D", "B365A"]], on=k, validate="one_to_one")
m[["mc_h", "mc_d", "mc_a"]] = H.devig(m[["B365CH", "B365CD", "B365CA"]].to_numpy(), "shin")
m[["me_h", "me_d", "me_a"]] = H.devig(m[["B365H", "B365D", "B365A"]].to_numpy(), "shin")
y = H.outcome_index(m.FTHG, m.FTAG)
out = {}
sets = {"development_2020_21_to_2024_25": m.period == "development_walk_forward", "holdout_2025_26": m.period != "development_walk_forward",
        "market_overlap_2023_08_to_2026_05": m.date >= "2023-08-01"}
models = {"champion_v2.4.1": ["p_home", "p_draw", "p_away"], "dev_alea-dc-dev": ["p_home_dev", "p_draw_dev", "p_away_dev"],
          "market_B365_closing_shin": ["mc_h", "mc_d", "mc_a"], "market_B365_early_shin": ["me_h", "me_d", "me_a"]}
for s, mask in sets.items():
    e = m[mask]; ye = y[mask.to_numpy()]
    r = {"n": len(e), "date_range": [str(e.date.min().date()), str(e.date.max().date())], "missing_market": int(e.B365CH.isna().sum())}
    base = H.per_match_losses(e[models["champion_v2.4.1"]].to_numpy(), ye)[0]
    for name, cols in models.items():
        p = e[cols].to_numpy(); s_ = H.summary(p, ye); ll = H.per_match_losses(p, ye)[0]
        s_["ll_ci_week_block"] = H.paired_ci(ll, e.date.to_numpy())  # CI of the mean log-loss itself
        if name != "champion_v2.4.1":
            s_["minus_champion"] = H.paired_ci(ll - base, e.date.to_numpy())
        r[name] = s_
    r["champion_goals"] = {"mae_home": float((e.lam - e.FTHG).abs().mean()), "mae_away": float((e.mu - e.FTAG).abs().mean()),
                           "rmse_total": float(np.sqrt(((e.lam + e.mu - e.FTHG - e.FTAG) ** 2).mean())),
                           "mean_pred_total": float((e.lam + e.mu).mean()), "mean_obs_total": float((e.FTHG + e.FTAG).mean()),
                           "dispersion_home": float(((e.FTHG - e.lam) ** 2 / e.lam).mean()), "dispersion_away": float(((e.FTAG - e.mu) ** 2 / e.mu).mean()),
                           "exact_score_log_loss": float(-np.log(e.p_exact).mean()),
                           "exact_score_top_pick_hit_rate": float((e.top_score == e.FTHG.astype(str) + "-" + e.FTAG.astype(str)).mean()),
                           "mean_p_actual_score": float(e.p_exact.mean())}
    out[s] = r
    print("==", s, r["n"], r["date_range"])
    for name in models:
        q = r[name]; d = q.get("minus_champion")
        print(f"  {name:26s} LL {q['log_loss']:.4f} Brier {q['brier']:.4f} acc {q['accuracy']:.3f} H/D/A recall {q['home_recall']:.2f}/{q['draw_recall']:.2f}/{q['away_recall']:.2f} draws_pred {q['draw_predicted_n']} pD {q['mean_pD']:.3f} obsD {q['obs_draw_rate']:.3f} ECEcw {q['ece_classwise']:.4f}" + (f"  vs champ {d['mean']:+.4f} [{d['lo']:+.4f},{d['hi']:+.4f}]" if d else ""))
    print("  goals", json.dumps({k_: round(v, 4) for k_, v in r["champion_goals"].items()}))
H.save_json(out, R / "stage15/baseline_tables.json")
