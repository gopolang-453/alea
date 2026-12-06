"""E15-03 / E15-04 / E15-05: market timing, de-vig methods, bootstrap method.

Uses committed champion predictions (results/stage9_mle/predictions.csv) and
local football-data odds (never committed). Writes aggregates only.
"""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parents[2]))
import numpy as np, pandas as pd, harness as H

out = {}
d = H.load_results(); m = H.join_odds(d, H.load_footballdata())
c = pd.read_csv(H.ROOT / "results/stage9_mle/predictions.csv", parse_dates=["date"])
c = c.rename(columns={"date": "Date", "home_team": "HomeTeam", "away_team": "AwayTeam"})
m = m.merge(c[["Date", "HomeTeam", "AwayTeam", "p_home", "p_draw", "p_away", "period"]], on=["Date", "HomeTeam", "AwayTeam"], how="inner", validate="one_to_one")
y = H.outcome_index(m.FTHG, m.FTAG)
champ = m[["p_home", "p_draw", "p_away"]].to_numpy()
books = {"B365_early": ["B365H", "B365D", "B365A"], "B365_close": ["B365CH", "B365CD", "B365CA"],
         "Pinnacle_early": ["PSH", "PSD", "PSA"], "Pinnacle_close": ["PSCH", "PSCD", "PSCA"],
         "Avg_early": ["AvgH", "AvgD", "AvgA"], "Avg_close": ["AvgCH", "AvgCD", "AvgCA"]}
mk = m.Date >= "2023-08-01"
res = {}
for b, cols in books.items():
    for meth in ["proportional", "shin", "power", "odds_ratio"]:
        p = H.devig(m[cols].to_numpy(), meth)
        ok = mk.to_numpy() & np.isfinite(p).all(1)
        llm, _, _ = H.per_match_losses(p[ok], y[ok]); llc, _, _ = H.per_match_losses(champ[ok], y[ok])
        s = H.summary(p[ok], y[ok])
        res[f"{b}|{meth}"] = {"n": int(ok.sum()), "market_ll": s["log_loss"], "market_brier": s["brier"],
                              "market_ece_classwise": s["ece_classwise"], "mean_pD": s["mean_pD"],
                              "champion_ll_same_rows": float(llc.mean()),
                              "gap_block": H.paired_ci(llc - llm, m.Date[ok].to_numpy()),
                              "gap_iid": H.paired_ci(llc - llm, block=False)}
out["market_variants_2023_08_to_2026_05"] = res
# overround / margin
for b, cols in books.items():
    q = (1 / m.loc[mk, cols]).sum(1)
    out.setdefault("overround", {})[b] = {"mean": float(q.mean()), "min": float(q.min()), "max": float(q.max())}
# Shin vs proportional pairwise on the same book (does de-vig method matter?)
pw = {}
for b in ["B365_close", "Pinnacle_close", "B365_early"]:
    ps = H.devig(m[books[b]].to_numpy(), "shin"); pp = H.devig(m[books[b]].to_numpy(), "proportional")
    ok = mk.to_numpy() & np.isfinite(ps).all(1)
    a, _, _ = H.per_match_losses(ps[ok], y[ok]); bb, _, _ = H.per_match_losses(pp[ok], y[ok])
    pw[b] = H.paired_ci(a - bb, m.Date[ok].to_numpy())
    pw[b]["max_abs_prob_diff"] = float(np.abs(ps[ok] - pp[ok]).max())
out["shin_minus_proportional_ll"] = pw
# whole-data champion vs uniform/base rate as sanity
H.save_json(out, H.ROOT / "results/stage15/market_devig.json")
for k, v in res.items():
    g = v["gap_block"]; gi = v["gap_iid"]
    print(f"{k:28s} n={v['n']} mLL={v['market_ll']:.4f} cLL={v['champion_ll_same_rows']:.4f} gap={g['mean']:+.4f} block[{g['lo']:+.4f},{g['hi']:+.4f}] iid[{gi['lo']:+.4f},{gi['hi']:+.4f}] pD={v['mean_pD']:.3f}")
print(json.dumps(pw, indent=0)); print(out["overround"])
