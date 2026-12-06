"""E15-20: statistical reliability — design effect of ISO-week blocks and fixtures needed for given effects."""
import sys, sqlite3, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parents[2]))
import numpy as np, pandas as pd, harness as H
from scipy.stats import norm

def load(v):
    return pd.read_csv(H.ROOT / f"results/stage15/variants/{v}.csv", parse_dates=["date"]).sort_values(["date", "home_team"]).reset_index(drop=True)
a, b = load("V00"), load("V14")
y = H.outcome_index(a.FTHG, a.FTAG)
la = H.per_match_losses(a[["p_home", "p_draw", "p_away"]].to_numpy(), y)[0]
lb = H.per_match_losses(b[["p_home", "p_draw", "p_away"]].to_numpy(), y)[0]
data = H.join_odds(H.load_results(), H.load_footballdata())
m = a.merge(data[["Date", "HomeTeam", "AwayTeam", "B365CH", "B365CD", "B365CA"]].rename(columns={"Date": "date", "HomeTeam": "home_team", "AwayTeam": "away_team"}), on=["date", "home_team", "away_team"])
m = m[m.date >= "2023-08-01"]
ym = H.outcome_index(m.FTHG, m.FTAG)
lc = H.per_match_losses(m[["p_home", "p_draw", "p_away"]].to_numpy(), ym)[0]
lm = H.per_match_losses(H.devig(m[["B365CH", "B365CD", "B365CA"]].to_numpy(), "shin"), ym)[0]

def design_effect(diff, dates, samples=4000):
    blk = H.paired_ci(diff, dates, samples=samples); iid = H.paired_ci(diff, block=False, samples=samples)
    return ((blk["hi"] - blk["lo"]) / (iid["hi"] - iid["lo"])) ** 2

def n_needed(sd, deff, delta, alpha=0.05, power=0.8):
    return int(np.ceil(((norm.ppf(1 - alpha / 2) + norm.ppf(power)) * sd / delta) ** 2 * deff))

out = {}
for name, diff, dates in [("model_variant_V14_minus_V00", lb - la, a.date), ("champion_minus_closing_market", lc - lm, m.date),
                          ("champion_absolute_log_loss", la, a.date)]:
    sd = float(np.std(diff, ddof=1)); de = design_effect(np.asarray(diff), np.asarray(dates))
    r = {"n_observed": int(len(diff)), "mean": float(np.mean(diff)), "sd_per_match": sd, "iso_week_design_effect": de,
         "n_for_80pct_power": {str(d): n_needed(sd, de, d) for d in (0.002, 0.005, 0.01, 0.02)}}
    if "absolute" in name:
        r["n_for_ci_halfwidth"] = {str(h): int(np.ceil((1.96 * sd / h) ** 2 * de)) for h in (0.01, 0.02, 0.05)}
    out[name] = r
    print(name, json.dumps(r))
# what a 20-forecast ledger can and cannot show
sd = out["champion_minus_closing_market"]["sd_per_match"]
out["ledger_20_settled_min_detectable_gap"] = float((norm.ppf(.975) + norm.ppf(.8)) * sd / np.sqrt(20))
out["ledger_300_settled_min_detectable_gap"] = float((norm.ppf(.975) + norm.ppf(.8)) * sd / np.sqrt(300))
print({k: v for k, v in out.items() if k.startswith("ledger")})
H.save_json(out, H.ROOT / "results/stage15/power.json")
