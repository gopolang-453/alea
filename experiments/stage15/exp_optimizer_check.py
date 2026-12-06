"""E15-02 (ALEA-A07): is the champion's single-start L-BFGS-B (numeric gradient) at the optimum?
For selected folds, evaluate the champion's own objective at (a) champion's solution,
(b) analytic-gradient solution, (c) multi-start solutions. Read-only use of the champion."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parents[2]))
import numpy as np, pandas as pd, harness as H
import alea_predictor_v2_4_1 as dc
from scipy.stats import poisson

D = H.load_results()
def champ_obj(train, att, deff, home, rho, xi=0.0018, reg=1.0):
    teams = sorted(set(train.HomeTeam) | set(train.AwayTeam)); ix = {t: i for i, t in enumerate(teams)}
    hi = train.HomeTeam.map(ix).values; ai = train.AwayTeam.map(ix).values
    w = np.exp(-xi * (train.Date.max() - train.Date).dt.days.values)
    att = att - att.mean()
    lam = np.exp(att[hi] + deff[ai] + home); mu = np.exp(att[ai] + deff[hi])
    t = dc.tau_vec(train.FTHG.values, train.FTAG.values, lam, mu, rho)
    ll = w * (np.log(t) + poisson.logpmf(train.FTHG.values, lam) + poisson.logpmf(train.FTAG.values, mu))
    return float(-ll.sum() + reg * (np.sum(att ** 2) + np.sum((deff - deff.mean()) ** 2)))

out = []
cuts = sys.argv[1:] or ["2023-08-26", "2020-12-12", "2021-05-08", "2026-01-02", "2025-02-22", "2024-03-02"]
rng = np.random.default_rng(7)
for c in cuts:
    tr = D[D.Date < c][["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]].reset_index(drop=True)
    p = dc.fit_model(tr, as_of_date=c, verbose=False)
    teams = p["teams"]
    ca = np.array([p["attack"][t] for t in teams]); cd = np.array([p["defence"][t] for t in teams])
    f = H.fit_dc(tr)
    starts = []
    for s in range(5):
        x0 = np.concatenate([rng.normal(0, .3, 2 * len(teams)), [rng.uniform(0, .5), rng.uniform(-.2, .1)]])
        g = H.fit_dc(tr, x0=x0); starts.append(champ_obj(tr, g.att, g.deff, g.home, g.rho))
    r = {"cutoff": c, "n_train": len(tr), "champion_obj": champ_obj(tr, ca, cd, p["home_adv"], p["rho"]),
         "analytic_obj": champ_obj(tr, f.att, f.deff, f.home, f.rho), "multistart_objs": starts,
         "max_abs_attack_diff": float(np.abs(ca - f.att).max()), "max_abs_def_diff": float(np.abs(cd - f.deff).max()),
         "rho_champion": p["rho"], "rho_analytic": f.rho, "home_champion": p["home_adv"], "home_analytic": f.home}
    r["champion_minus_best"] = r["champion_obj"] - min([r["analytic_obj"]] + starts)
    out.append(r); print(json.dumps({k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items() if k != "multistart_objs"}), flush=True)
H.save_json(out, H.ROOT / "results/stage15/optimizer_check.json")
