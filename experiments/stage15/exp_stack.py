"""E15-13..E15-18: chronological post-hoc layers on top of a base model's OOS forecasts.

For every fold cutoff t, a multinomial-logistic layer is fitted ONLY on earlier
out-of-sample forecasts whose matches were played before t (never the
evaluated rows), then applied to fold t.  Layers:
  S1  temperature (one scalar on log-probabilities)
  S2  full linear recalibration (multinomial logistic on log p, with intercepts)
  S3  S2 + rest-day difference + 14-day congestion difference (PL fixtures only)
  S4  model + early (pre-closing) B365 market, Shin de-vig        [market blend]
  S5  early market alone, linearly recalibrated                   [control]
  S6  S4 with Avg early market
Rows are evaluated from the first cutoff with >= MIN_HIST prior OOS rows.
"""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parents[2]))
import numpy as np, pandas as pd, harness as H
from scipy.optimize import minimize

MIN_HIST = 380
L2 = 1e-3


def rest_features(all_matches: pd.DataFrame):
    """Days since previous PL match and PL matches in previous 14 days, per (date, team). Past only."""
    long = pd.concat([all_matches[["Date", "HomeTeam"]].rename(columns={"HomeTeam": "team"}),
                      all_matches[["Date", "AwayTeam"]].rename(columns={"AwayTeam": "team"})]).sort_values("Date")
    rest, cong = {}, {}
    for team, g in long.groupby("team"):
        ds = g.Date.to_numpy()
        for i, d in enumerate(ds):
            prev = ds[:i]
            r = (d - prev[-1]) / np.timedelta64(1, "D") if len(prev) else 14.0
            rest[(pd.Timestamp(d), team)] = min(float(r), 14.0)
            cong[(pd.Timestamp(d), team)] = float(((prev >= d - np.timedelta64(14, "D")) & (prev < d)).sum())
    return rest, cong


def design(df, layer):
    eps = 1e-12
    lp = np.log(np.clip(df[["p_home", "p_draw", "p_away"]].to_numpy(), eps, 1))
    if layer == "S1":
        return lp, "temp"
    X = [lp[:, [0]] - lp[:, [2]], lp[:, [1]] - 0.5 * (lp[:, [0]] + lp[:, [2]])]
    if layer == "S3":
        X += [df[["rest_diff"]].to_numpy() / 7.0, df[["cong_diff"]].to_numpy() / 2.0]
    if layer in ("S4", "S5", "S6"):
        cols = ["mk_h", "mk_d", "mk_a"] if layer != "S6" else ["av_h", "av_d", "av_a"]
        lm = np.log(np.clip(df[cols].to_numpy(), eps, 1))
        mk = [lm[:, [0]] - lm[:, [2]], lm[:, [1]] - 0.5 * (lm[:, [0]] + lm[:, [2]])]
        X = mk if layer == "S5" else X + mk
    return np.hstack(X), "mnl"


def fit_layer(X, y, kind):
    if kind == "temp":
        def f(a):
            z = a[0] * X; z -= z.max(1, keepdims=True)
            lp = z - np.log(np.exp(z).sum(1, keepdims=True))
            return -lp[np.arange(len(y)), y].mean()
        r = minimize(f, [1.0], method="L-BFGS-B", bounds=[(0.2, 5)])
        return r.x
    k = X.shape[1]
    def f(w):
        W = np.vstack([w[:k + 1], np.zeros(k + 1), w[k + 1:]])  # draw = reference class
        Z = np.hstack([np.ones((len(X), 1)), X]) @ W.T
        Z -= Z.max(1, keepdims=True)
        lp = Z - np.log(np.exp(Z).sum(1, keepdims=True))
        return -lp[np.arange(len(y)), y].mean() + L2 * np.sum(w ** 2)
    r = minimize(f, np.zeros(2 * (k + 1)), method="BFGS")
    return r.x


def apply_layer(X, w, kind):
    if kind == "temp":
        z = w[0] * X
    else:
        k = X.shape[1]
        W = np.vstack([w[:k + 1], np.zeros(k + 1), w[k + 1:]])
        z = np.hstack([np.ones((len(X), 1)), X]) @ W.T
    z -= z.max(1, keepdims=True)
    p = np.exp(z)
    return p / p.sum(1, keepdims=True)


def build(base_csv):
    df = pd.read_csv(base_csv, parse_dates=["date", "training_cutoff"])
    data = H.join_odds(H.load_results(), H.load_footballdata())
    rest, cong = rest_features(data)
    df["rest_diff"] = [rest[(d, h)] - rest[(d, a)] for d, h, a in zip(df.date, df.home_team, df.away_team)]
    df["cong_diff"] = [cong[(d, h)] - cong[(d, a)] for d, h, a in zip(df.date, df.home_team, df.away_team)]
    m = data[["Date", "HomeTeam", "AwayTeam", "B365H", "B365D", "B365A", "AvgH", "AvgD", "AvgA"]].rename(
        columns={"Date": "date", "HomeTeam": "home_team", "AwayTeam": "away_team"})
    df = df.merge(m, on=["date", "home_team", "away_team"], how="left", validate="one_to_one")
    df[["mk_h", "mk_d", "mk_a"]] = H.devig(df[["B365H", "B365D", "B365A"]].to_numpy(), "shin")
    df[["av_h", "av_d", "av_a"]] = H.devig(df[["AvgH", "AvgD", "AvgA"]].to_numpy(), "shin")
    df["y"] = H.outcome_index(df.FTHG, df.FTAG)
    return df.sort_values(["date", "home_team"]).reset_index(drop=True)


def run(base_csv, layers=("S1", "S2", "S3", "S4", "S5", "S6")):
    df = build(base_csv)
    out = {l: np.full((len(df), 3), np.nan) for l in layers}
    coefs = {l: [] for l in layers}
    for cut in sorted(df.training_cutoff.unique()):
        hist = df[df.date < cut]
        hist = hist.dropna(subset=["mk_h", "av_h"])
        if len(hist) < MIN_HIST:
            continue
        idx = df.index[df.training_cutoff == cut]
        for l in layers:
            X, kind = design(hist, l)
            w = fit_layer(X, hist.y.to_numpy(), kind)
            Xt, _ = design(df.loc[idx], l)
            out[l][idx] = apply_layer(Xt, w, kind)
            coefs[l].append([str(pd.Timestamp(cut).date())] + list(map(float, w)))
    for l in layers:
        df[[f"{l}_h", f"{l}_d", f"{l}_a"]] = out[l]
    return df, coefs


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "V00"
    df, coefs = run(H.ROOT / f"results/stage15/variants/{base}.csv")
    ev = df.dropna(subset=["S1_h"]).copy()
    res = {"base": base, "first_eval_date": str(ev.date.min().date()), "n_eval": len(ev)}
    for period, mask in {"development": ev.period == "development_walk_forward",
                         "holdout_2025_26": ev.period != "development_walk_forward"}.items():
        e = ev[mask]; y = e.y.to_numpy()
        pb = e[["p_home", "p_draw", "p_away"]].to_numpy(); lb, _, _ = H.per_match_losses(pb, y)
        r = {"n": len(e), "date_range": [str(e.date.min().date()), str(e.date.max().date())], "base": H.summary(pb, y)}
        mk = e[["mk_h", "mk_d", "mk_a"]].to_numpy(); lm, _, _ = H.per_match_losses(mk, y)
        r["raw_early_market_B365"] = H.summary(mk, y)
        for l in coefs:
            p = e[[f"{l}_h", f"{l}_d", f"{l}_a"]].to_numpy(); ll, _, _ = H.per_match_losses(p, y)
            r[l] = {"summary": H.summary(p, y), "vs_base": H.paired_ci(ll - lb, e.date.to_numpy()),
                    "vs_raw_early_market": H.paired_ci(ll - lm, e.date.to_numpy())}
        res[period] = r
        print(f"== {period} n={len(e)} {r['date_range']} base LL {r['base']['log_loss']:.5f} early-mkt {r['raw_early_market_B365']['log_loss']:.5f}")
        for l in coefs:
            g = r[l]["vs_base"]; gm = r[l]["vs_raw_early_market"]
            print(f"  {l} LL {r[l]['summary']['log_loss']:.5f} vs base {g['mean']:+.5f} [{g['lo']:+.5f},{g['hi']:+.5f}]  vs mkt {gm['mean']:+.5f} [{gm['lo']:+.5f},{gm['hi']:+.5f}] ECEcw {r[l]['summary']['ece_classwise']:.4f}")
    res["last_coefficients"] = {l: c[-1] for l, c in coefs.items()}
    H.save_json(res, H.ROOT / f"results/stage15/stack_{base}.json")
