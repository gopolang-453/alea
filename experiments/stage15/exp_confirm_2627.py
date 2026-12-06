"""E15-19: untouched confirmation on 2026-27 matches to date (football-data rows, never used for any selection).
Walk-forward weekly from 2026-08-21; training uses all earlier matches (store 2019-20..2025-26 + earlier 2026-27 rows).
Compares V00 (champion objective) with V14 (shots alpha 0.3, xi 0.0025) and with early/closing market."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parents[2]))
import numpy as np, pandas as pd, harness as H

base = H.join_odds(H.load_results(), H.load_footballdata())
fd = H.load_footballdata(["2026-27"])
names = {H._canon(t): t for t in set(base.HomeTeam) | set(base.AwayTeam)}
new = pd.DataFrame({"Date": fd.DateFD, "Season": "2026-27", "HomeTeam": fd.hk.map(lambda k: names.get(k, k)),
                    "AwayTeam": fd.ak.map(lambda k: names.get(k, k)), "FTHG": fd.FTHG.astype(int), "FTAG": fd.FTAG.astype(int)})
for c in ["HST", "AST", "HS", "AS", "B365H", "B365D", "B365A", "B365CH", "B365CD", "B365CA", "AvgCH", "AvgCD", "AvgCA"]:
    new[c] = fd[c].to_numpy()
data = pd.concat([base, new], ignore_index=True).sort_values(["Date", "HomeTeam"]).reset_index(drop=True)
print("2026-27 rows", len(new), new.Date.min().date(), new.Date.max().date(), "new teams:", sorted(set(new.HomeTeam) - set(base.HomeTeam)))

def wf(xi, reg, shots):
    rows = []
    for t, idx in H.weekly_folds(data, pd.Timestamp("2026-08-21"), step_days=7):
        tr = data[data.Date < t]
        kw = {}
        if shots:
            k = (tr.FTHG.sum() + tr.FTAG.sum()) / (tr.HST.sum() + tr.AST.sum())
            kw = dict(home_goals=((1 - shots) * tr.FTHG + shots * k * tr.HST).to_numpy(),
                      away_goals=((1 - shots) * tr.FTAG + shots * k * tr.AST).to_numpy())
        f = H.fit_dc(tr, xi=xi, reg=reg, **kw)
        te = data.loc[idx]
        lam, mu, po = H.rates(f, te.HomeTeam.tolist(), te.AwayTeam.tolist())
        p = H.outcome_probs(H.score_probs(lam, mu, H.pair_rho(lam, mu, f.rho)))
        rows.append(pd.DataFrame(p, index=idx, columns=["h", "d", "a"]))
    return pd.concat(rows).sort_index()

v00 = wf(0.0018, 1.0, 0); v14 = wf(0.0025, 1.0, 0.3)
te = data.loc[v00.index]; y = H.outcome_index(te.FTHG, te.FTAG)
early = H.devig(te[["B365H", "B365D", "B365A"]].to_numpy(), "shin"); close = H.devig(te[["B365CH", "B365CD", "B365CA"]].to_numpy(), "shin")
L = {k: H.per_match_losses(v, y)[0] for k, v in {"V00": v00.to_numpy(), "V14": v14.to_numpy(), "early": early, "close": close}.items()}
res = {"n": len(te), "date_range": [str(te.Date.min().date()), str(te.Date.max().date())],
       "log_loss": {k: float(v.mean()) for k, v in L.items()},
       "V14_minus_V00": H.paired_ci(L["V14"] - L["V00"], te.Date.to_numpy()),
       "V00_minus_early": H.paired_ci(L["V00"] - L["early"], te.Date.to_numpy()),
       "V00_minus_close": H.paired_ci(L["V00"] - L["close"], te.Date.to_numpy()),
       "V14_minus_early": H.paired_ci(L["V14"] - L["early"], te.Date.to_numpy()),
       "summary_V00": H.summary(v00.to_numpy(), y), "summary_V14": H.summary(v14.to_numpy(), y)}
for k in ["V14_minus_V00", "V00_minus_early", "V00_minus_close", "V14_minus_early"]:
    g = res[k]; print(k, f"{g['mean']:+.4f} [{g['lo']:+.4f},{g['hi']:+.4f}]")
print(res["log_loss"])
H.save_json(res, H.ROOT / "results/stage15/confirm_2026_27.json")
