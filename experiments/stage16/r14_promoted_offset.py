"""E16-R14: promoted-team prediction-time offset (pre-registered in R14_PREREGISTRATION.json).

Post-hoc on the champion's stored Stage 9 walk-forward rates (V00): no refit,
no change to the frozen champion. Reproducible: deterministic grid, fixed seed.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "stage15"))
import harness as H  # noqa: E402

PRE = json.loads((HERE / "R14_PREREGISTRATION.json").read_text())
PROMOTED = json.loads((ROOT / "results/stage16/promoted_team_audit.json").read_text())["promoted"]


def season_of(d: pd.Timestamp) -> str:
    y = d.year if d.month >= 7 else d.year - 1
    return f"{y}-{str(y + 1)[2:]}"


def promoted_state(df: pd.DataFrame):
    """Per match: (home_promoted, home_n_played, away_promoted, away_n_played), using only earlier dates."""
    df = df.sort_values(["date", "home_team"]).reset_index(drop=True)
    df["season"] = df.date.map(season_of)
    played = {}
    out = np.zeros((len(df), 4))
    for d, g in df.groupby("date", sort=True):
        for i in g.index:  # same-day matches do not see each other
            s = df.at[i, "season"]
            for j, team in ((0, df.at[i, "home_team"]), (2, df.at[i, "away_team"])):
                out[i, j] = float(team in PROMOTED.get(s, []))
                out[i, j + 1] = played.get((s, team), 0)
        for i in g.index:
            s = df.at[i, "season"]
            for team in (df.at[i, "home_team"], df.at[i, "away_team"]):
                played[(s, team)] = played.get((s, team), 0) + 1
    return df, out


def adjusted_probs(df, st, delta, K):
    wh = st[:, 0] * np.maximum(0.0, 1.0 - st[:, 1] / K)
    wa = st[:, 2] * np.maximum(0.0, 1.0 - st[:, 3] / K)
    lam = df.lam.to_numpy() * np.exp(-delta * wh + delta * wa)
    mu = df.mu.to_numpy() * np.exp(-delta * wa + delta * wh)
    rho = H.pair_rho(lam, mu, df.rho.to_numpy())
    P = H.score_probs(lam, mu, rho)
    return H.outcome_probs(P), P, lam, mu


def main():
    base = pd.read_csv(ROOT / "results/stage15/variants/V00.csv", parse_dates=["date"])
    df, st = promoted_state(base)
    y = H.outcome_index(df.FTHG, df.FTAG)
    champ = df[["p_home", "p_draw", "p_away"]].to_numpy()
    # sanity: delta=0 reproduces the stored champion probabilities
    p0, _, _, _ = adjusted_probs(df, st, 0.0, 10)
    assert np.max(np.abs(p0 - champ)) < 1e-6, np.max(np.abs(p0 - champ))

    split = PRE["split"]
    sel = {k: df.season.isin(split[k]).to_numpy() for k in ("tuning", "validation", "reported_not_confirmatory")}
    grid = []
    for delta in PRE["candidate"]["grid"]["delta"]:
        for K in PRE["candidate"]["grid"]["K"]:
            p, *_ = adjusted_probs(df, st, delta, K)
            ll, _, _ = H.per_match_losses(p, y)
            grid.append({"delta": delta, "K": K, "tuning_ll": float(ll[sel["tuning"]].mean())})
    best = min(grid, key=lambda g: (g["tuning_ll"], g["delta"]))
    p, P, lam, mu = adjusted_probs(df, st, best["delta"], best["K"])
    lc, bc, rc = H.per_match_losses(p, y)
    lb, bb, rb = H.per_match_losses(champ, y)
    promoted_match = (st[:, 0] + st[:, 2]) > 0
    res = {"experiment_id": PRE["experiment_id"], "grid": grid, "selected": best, "windows": {}}
    for name, m in sel.items():
        dates = df.date[m].to_numpy()
        w = {"n": int(m.sum()), "champion": H.summary(champ[m], y[m]), "candidate": H.summary(p[m], y[m]),
             "ll_diff": H.paired_ci(lc[m] - lb[m], dates), "brier_diff": H.paired_ci(bc[m] - bb[m], dates),
             "rps_diff": H.paired_ci(rc[m] - rb[m], dates)}
        pm = m & promoted_match
        w["promoted_matches"] = {"n": int(pm.sum()), "ll_diff": H.paired_ci(lc[pm] - lb[pm], df.date[pm].to_numpy())}
        res["windows"][name] = w
    v = res["windows"]["validation"]
    accepted = v["ll_diff"]["mean"] < 0 and v["ll_diff"]["hi"] < 0 and v["brier_diff"]["mean"] <= 0
    res["acceptance_rule"] = PRE["acceptance_rule"]
    res["decision"] = ("ACCEPT as shadow challenger" if accepted and best["delta"] > 0
                       else "REJECT (retain as research)")
    out = ROOT / "results/stage16/r14_promoted_offset.json"
    out.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({"selected": best, "decision": res["decision"],
                      **{k: {"n": w["n"], "ll_diff": [round(w["ll_diff"][x], 5) for x in ("mean", "lo", "hi")],
                             "brier": round(w["brier_diff"]["mean"], 5),
                             "promoted_n": w["promoted_matches"]["n"],
                             "promoted_ll": [round(w["promoted_matches"]["ll_diff"][x], 5) for x in ("mean", "lo", "hi")]}
                         for k, w in res["windows"].items()}}, indent=1))


if __name__ == "__main__":
    main()
