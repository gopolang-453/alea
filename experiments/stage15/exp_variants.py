"""E15-06..E15-12: controlled DC variants on the champion's exact Stage 9 folds.

Folds: every distinct ``training_cutoff`` in results/stage9_mle/predictions.csv
(weekly, 2020-09-12 .. 2026-05-24); training = matches with Date < cutoff.
Selection window: development period (2020-21..2024-25, 1,900 fixtures).
Confirmation window: 2025-26 holdout (380), reported separately; the decision
rule is fixed in advance: a variant is eligible only if its development
log-loss gain over V00 has a week-block 95% CI entirely below 0, and then must
not be worse on the holdout.

Usage: python exp_variants.py V00 V01 ...   (writes results/stage15/variants/<id>.csv)
"""
import sys, time, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parents[2]))
import numpy as np, pandas as pd, harness as H

OUT = H.ROOT / "results/stage15/variants"
OUT.mkdir(parents=True, exist_ok=True)

DATA = H.join_odds(H.load_results(), H.load_footballdata())
COMMITTED = pd.read_csv(H.ROOT / "results/stage9_mle/predictions.csv", parse_dates=["date", "training_cutoff"])
AVAIL = pd.to_datetime(DATA.available_at, utc=True)
CUTOFFS = sorted(COMMITTED.training_cutoff.unique())


def shots_targets(train, alpha, col="HST"):
    """Pseudo-goals: (1-a)*goals + a*k*SOT, k = goals/SOT ratio in *training* rows only."""
    hc, ac = (col, "AST") if col == "HST" else ("HS", "AS")
    k = (train.FTHG.sum() + train.FTAG.sum()) / (train[hc].sum() + train[ac].sum())
    return ((1 - alpha) * train.FTHG + alpha * k * train[hc]).to_numpy(), \
           ((1 - alpha) * train.FTAG + alpha * k * train[ac]).to_numpy()


VARIANTS = {
    "V00": dict(desc="baseline champion objective (fast independent implementation)"),
    "V01": dict(desc="A04: decay weights normalised to mean 1 (effective reg constant over time)", weight_norm=True),
    "V02": dict(desc="A04: decay origin = fold cutoff instead of latest training match", origin="cutoff"),
    "V03": dict(desc="xi=0.0012 (slower decay)", xi=0.0012),
    "V04": dict(desc="xi=0.0025 (faster decay)", xi=0.0025),
    "V05": dict(desc="reg=0.3 (weaker shrinkage)", reg=0.3),
    "V06": dict(desc="reg=3 (stronger shrinkage)", reg=3.0),
    "V07": dict(desc="reg=0 (A02: unpenalised)", reg=0.0),
    "V08": dict(desc="shots-on-target blend alpha=0.3", shots=0.3),
    "V09": dict(desc="shots-on-target blend alpha=0.5", shots=0.5),
    "V10": dict(desc="shots-on-target blend alpha=0.7", shots=0.7),
    "V11": dict(desc="weight-normalised + reg=4 (A04 with matched strength)", weight_norm=True, reg=4.0),
    "V12": dict(desc="xi=0.0030", xi=0.0030),
    "V13": dict(desc="xi=0.0035", xi=0.0035),
    "V14": dict(desc="shots alpha=0.3 + xi=0.0025", shots=0.3, xi=0.0025),
    "V15": dict(desc="shots alpha=0.3 + reg=3", shots=0.3, reg=3.0),
    "V16": dict(desc="shots alpha=0.4 (all shots HS instead of HST)", shots=0.4, shot_col="HS"),
}


def run(vid):
    cfg = VARIANTS[vid]
    xi = cfg.get("xi", 0.0018); reg = cfg.get("reg", 1.0)
    rows = []; prev = None; t0 = time.time()
    for cut in CUTOFFS:
        cut = pd.Timestamp(cut)
        cut_utc = cut.tz_localize("UTC")
        tr = DATA[(DATA.Date < cut) & (AVAIL <= cut_utc)]
        te_keys = COMMITTED[COMMITTED.training_cutoff == cut]
        te = DATA.merge(te_keys[["date", "home_team", "away_team", "period"]].rename(
            columns={"date": "Date", "home_team": "HomeTeam", "away_team": "AwayTeam"}),
            on=["Date", "HomeTeam", "AwayTeam"], how="inner")
        kw = {}
        if cfg.get("weight_norm"): kw["weight_norm"] = True
        if cfg.get("origin") == "cutoff": kw["origin"] = cut
        if cfg.get("shots"):
            kw["home_goals"], kw["away_goals"] = shots_targets(tr, cfg["shots"], cfg.get("shot_col", "HST"))
        teams = sorted(set(tr.HomeTeam) | set(tr.AwayTeam))
        x0 = prev.extra["x"] if prev is not None and prev.teams == teams else None
        f = H.fit_dc(tr, xi=xi, reg=reg, x0=x0, **kw); prev = f
        lam, mu, po = H.rates(f, te.HomeTeam.tolist(), te.AwayTeam.tolist())
        P = H.score_probs(lam, mu, H.pair_rho(lam, mu, f.rho)); pr = H.outcome_probs(P)
        for k in range(len(te)):
            hg, ag = int(te.FTHG.iloc[k]), int(te.FTAG.iloc[k])
            rows.append({"period": te.period.iloc[k], "date": te.Date.iloc[k].date(), "home_team": te.HomeTeam.iloc[k],
                         "away_team": te.AwayTeam.iloc[k], "FTHG": hg, "FTAG": ag, "p_home": pr[k, 0], "p_draw": pr[k, 1],
                         "p_away": pr[k, 2], "lam": lam[k], "mu": mu[k], "rho": f.rho, "home_adv": f.home,
                         "p_exact": P[k, min(hg, 15), min(ag, 15)], "top_score": "%d-%d" % divmod(int(P[k].argmax()), 16),
                         "prior_only": bool(po[k]), "fit_success": f.success, "training_cutoff": cut.date()})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / f"{vid}.csv", index=False)
    meta = {"id": vid, **cfg, "xi": xi, "reg": reg, "n": len(df), "seconds": round(time.time() - t0, 1),
            "all_fits_success": bool(df.fit_success.all()), "store_fingerprint": DATA.attrs.get("store_fingerprint")}
    (OUT / f"{vid}.json").write_text(json.dumps(meta, indent=1, default=str))
    print(vid, meta["seconds"], "s", flush=True)


if __name__ == "__main__":
    for v in sys.argv[1:] or VARIANTS:
        run(v)
