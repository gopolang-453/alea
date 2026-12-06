"""Score variant prediction files against a baseline on identical fixtures (dev and holdout separately)."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parents[2]))
import numpy as np, pandas as pd, harness as H
from scipy.stats import poisson

D = H.ROOT / "results/stage15/variants"
def load(v):
    df = pd.read_csv(D / f"{v}.csv", parse_dates=["date"]) if (D / f"{v}.csv").exists() else pd.read_csv(v, parse_dates=["date"])
    return df.sort_values(["date", "home_team"]).reset_index(drop=True)

def xg_err(df):
    if "lam" not in df: return None
    return {"mae_home_goals": float((df.lam - df.FTHG).abs().mean()), "mae_away_goals": float((df.lam*0 + df.mu - df.FTAG).abs().mean()),
            "mean_pred_total": float((df.lam + df.mu).mean()), "mean_obs_total": float((df.FTHG + df.FTAG).mean()),
            "exact_score_ll": float(-np.log(np.clip(df.p_exact, 1e-15, 1)).mean()),
            "exact_score_top_hit": float((df.top_score == df.FTHG.astype(str) + "-" + df.FTAG.astype(str)).mean())}

def compare(base, cand, sel):
    out = {}
    for name, mask in sel.items():
        b = base[mask(base)]; c = cand[mask(cand)]
        k = ["date", "home_team", "away_team"]
        m = b.merge(c, on=k, suffixes=("_b", "_c"), validate="one_to_one")
        y = H.outcome_index(m.FTHG_b, m.FTAG_b)
        pb = m[["p_home_b", "p_draw_b", "p_away_b"]].to_numpy(); pc = m[["p_home_c", "p_draw_c", "p_away_c"]].to_numpy()
        lb, bb, rb = H.per_match_losses(pb, y); lc, bc, rc = H.per_match_losses(pc, y)
        out[name] = {"n": len(m), "base": H.summary(pb, y), "cand": H.summary(pc, y),
                     "ll_diff": H.paired_ci(lc - lb, m.date.to_numpy()), "brier_diff": H.paired_ci(bc - bb, m.date.to_numpy())}
    return out

SEL = {"development": lambda d: d.period == "development_walk_forward",
       "holdout_2025_26": lambda d: d.period != "development_walk_forward"}

if __name__ == "__main__":
    base = sys.argv[1]; cands = sys.argv[2:]
    B = load(base); res = {}
    for v in cands:
        C = load(v); r = compare(B, C, SEL); r["xg_cand"] = {k: xg_err(C[f(C)]) for k, f in SEL.items()}
        res[v] = r
        meta = json.loads((D / f"{v}.json").read_text()) if (D / f"{v}.json").exists() else {}
        for p in SEL:
            g = r[p]["ll_diff"]
            print(f"{v:5s} {p:16s} n={r[p]['n']} LL {r[p]['cand']['log_loss']:.5f} vs {r[p]['base']['log_loss']:.5f} diff {g['mean']:+.5f} [{g['lo']:+.5f},{g['hi']:+.5f}]  {meta.get('desc','')[:60] if p=='development' else ''}")
    H.save_json(res, H.ROOT / f"results/stage15/eval_{base}_vs_{'_'.join(Path(c).stem for c in cands)[:80]}.json")
