"""E17: draw-calibration challengers (pre-registered in E17_PREREGISTRATION.json, commit ed02d3b).

Post-hoc on the champion's stored Stage 9 walk-forward rates (V00): no refit,
no change to the frozen champion. Deterministic; bootstrap seed 20261207.

  python experiments/stage17/e17_draw.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "stage15"))
import harness as H  # noqa: E402
from stages.stage17 import calibration as C  # noqa: E402

PRE = json.loads((HERE / "E17_PREREGISTRATION.json").read_text())
LEVEL = 0.9875            # Bonferroni over 4 candidates
OUT = ROOT / "results" / "stage17"
SEASONS = ["2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]


def season_of(d):
    y = d.year if d.month >= 7 else d.year - 1
    return f"{y}-{str(y + 1)[2:]}"


def rho_fixed_probs(df, rho_star):
    lam, mu = df.lam.to_numpy(), df.mu.to_numpy()
    rho = df.rho.to_numpy() if rho_star == "fitted" else np.full(len(df), float(rho_star))
    return H.outcome_probs(H.score_probs(lam, mu, H.pair_rho(lam, mu, rho)))


def walk_forward(df, champ, y, fit_apply):
    """Fit on all earlier seasons, apply to season s. NaN for the first season."""
    out = np.full_like(champ, np.nan); params = {}
    for i, s in enumerate(SEASONS[1:], start=1):
        tr = df.season.isin(SEASONS[:i]).to_numpy(); te = (df.season == s).to_numpy()
        q, par = fit_apply(champ[tr], y[tr], champ[te])
        out[te] = q; params[s] = par
    return out, params


def main():
    df = pd.read_csv(ROOT / "results/stage15/variants/V00.csv", parse_dates=["date"])
    df = df.sort_values(["date", "home_team"]).reset_index(drop=True)
    df["season"] = df.date.map(season_of)
    y = H.outcome_index(df.FTHG, df.FTAG)
    champ = df[["p_home", "p_draw", "p_away"]].to_numpy()
    # sanity: stored rates + stored rho reproduce the stored champion
    assert np.max(np.abs(rho_fixed_probs(df, "fitted") - champ)) < 1e-6

    split = PRE["split"]
    sel = {"tuning": df.season.isin(split["tuning_or_fitting"]).to_numpy(),
           "validation": df.season.isin(split["validation"]).to_numpy(),
           "reported_not_confirmatory": df.season.isin(split["reported_not_confirmatory"]).to_numpy()}

    cands, meta = {}, {}
    # A: fixed rho, selected on tuning seasons
    grid = []
    for r in PRE["candidates"]["A_rho_fixed"]["grid"]["rho_star"]:
        p = rho_fixed_probs(df, r)
        grid.append({"rho_star": r, "tuning_ll": float(C.log_loss(p[sel["tuning"]], y[sel["tuning"]]).mean()),
                     "tuning_mean_pD": float(p[sel["tuning"], 1].mean())})
    best = min(grid, key=lambda g: g["tuning_ll"])
    cands["A_rho_fixed"] = rho_fixed_probs(df, best["rho_star"])
    meta["A_rho_fixed"] = {"grid": grid, "selected": best,
                           "fitted_rho_summary": {"mean": float(df.rho.mean()), "min": float(df.rho.min()),
                                                  "max": float(df.rho.max())}}
    # B, C, D: walk-forward on earlier seasons
    def fa_shift(ptr, ytr, pte):
        c = C.fit_draw_shift(ptr, ytr); return C.draw_shift(pte, c), {"c": c}

    def fa_platt(ptr, ytr, pte):
        a, b = C.fit_draw_platt(ptr, ytr); return C.draw_platt(pte, a, b), {"a": a, "b": b}

    def fa_floor(ptr, ytr, pte):
        f = float((ytr == 1).mean()); return C.draw_floor(pte, f), {"f": f}

    for name, fa in (("B_draw_shift", fa_shift), ("C_draw_platt", fa_platt), ("D_draw_floor", fa_floor)):
        cands[name], meta[name] = walk_forward(df, champ, y, fa)
        meta[name] = {"walk_forward_params": meta[name]}

    lb, bb, rb = H.per_match_losses(champ, y)
    res = {"experiment_id": PRE["experiment_id"], "preregistration_commit": "ed02d3b",
           "interval_level": LEVEL, "candidates": {}, "champion": {}}
    for wname, m in sel.items():
        res["champion"][wname] = H.summary(champ[m], y[m])
        res["champion"][wname]["draw_calibration"] = C.calibration_intercept_slope(champ[m, 1], y[m] == 1)
    for name, p in cands.items():
        entry = {**meta[name], "windows": {}}
        for wname, m in sel.items():
            mm = m & ~np.isnan(p[:, 0])
            if not mm.any():
                entry["windows"][wname] = {"n": 0, "note": "no walk-forward fit for 2020-21"}
                continue
            lc, bc, rc = H.per_match_losses(p[mm], y[mm])
            dates = df.date[mm].to_numpy()
            entry["windows"][wname] = {
                "n": int(mm.sum()), "summary": H.summary(p[mm], y[mm]),
                "draw_calibration": C.calibration_intercept_slope(p[mm, 1], y[mm] == 1),
                "ll_diff": C.block_ci(lc - lb[mm], dates, LEVEL),
                "ll_diff_95": C.block_ci(lc - lb[mm], dates, 0.95),
                "brier_diff": C.block_ci(bc - bb[mm], dates, LEVEL),
                "rps_diff": C.block_ci(rc - rb[mm], dates, LEVEL)}
        v = entry["windows"]["validation"]
        ok = v["ll_diff"]["mean"] < 0 and v["ll_diff"]["hi"] < 0 and v["brier_diff"]["mean"] <= 0
        if name == "A_rho_fixed":
            ok = ok and best["rho_star"] != "fitted"
        entry["decision"] = "ACCEPT as shadow challenger" if ok else "REJECT (retain as research)"
        res["candidates"][name] = entry
    res["acceptance_rule"] = PRE["acceptance_rule"]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "e17_draw_calibration.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({k: {"decision": e["decision"],
                          **{w: (None if not x.get("n") else
                                 {"n": x["n"], "ll": [round(x["ll_diff"][q], 5) for q in ("mean", "lo", "hi")],
                                  "brier": round(x["brier_diff"]["mean"], 5),
                                  "mean_pD": round(x["summary"]["mean_pD"], 4),
                                  "obs": round(x["summary"]["obs_draw_rate"], 4)})
                             for w, x in e["windows"].items()}}
                      for k, e in res["candidates"].items()}, indent=1))
    print("A selected", best)


if __name__ == "__main__":
    main()
