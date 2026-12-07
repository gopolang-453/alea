"""E17 descriptive audit: class-wise calibration of the frozen champion.

Historical: the 2,280 Stage 9 walk-forward predictions (V00). Prospective: the
settled champion forecasts in a ledger file (read-only). Descriptive only: no
fitting or selection uses the prospective rows.

  python experiments/stage17/draw_audit.py --ledger path/to/ledger.sqlite
"""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from stages.stage17 import calibration as C  # noqa: E402

CLASSES = ("home", "draw", "away")


def audit(probs, y):
    probs = np.asarray(probs, float); y = np.asarray(y)
    pred = probs.argmax(1)
    out = {"n": int(len(y)), "classes": {}}
    for k, name in enumerate(CLASSES):
        o = (y == k)
        lo, hi = C.wilson(int(o.sum()), len(y))
        out["classes"][name] = {
            "observed": int(o.sum()), "observed_rate": float(o.mean()), "observed_rate_ci95": [lo, hi],
            "expected": float(probs[:, k].sum()),
            "recall": float((pred[o] == k).mean()) if o.any() else None,
            "predicted_as_argmax": int((pred == k).sum()),
            "calibration": C.calibration_intercept_slope(probs[:, k], o),
            "reliability": C.reliability_table(probs[:, k], o,
                                               edges=(0, .2, .23, .26, .29, .32, 1.0) if k == 1
                                               else (0, .2, .3, .4, .5, .6, 1.0))}
    out["draw_count_test"] = C.poisson_binomial_tail(probs[:, 1], int((y == 1).sum()))
    acc = int((pred == y).sum()); lo, hi = C.wilson(acc, len(y))
    out["accuracy"] = {"correct": acc, "rate": acc / len(y), "wilson95": [lo, hi]}
    out["max_p_draw"] = float(probs[:, 1].max())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--out", default=str(ROOT / "results/stage17/draw_audit.json"))
    a = ap.parse_args()
    v = pd.read_csv(ROOT / "results/stage15/variants/V00.csv", parse_dates=["date"])
    yv = np.where(v.FTHG > v.FTAG, 0, np.where(v.FTHG == v.FTAG, 1, 2))
    pv = v[["p_home", "p_draw", "p_away"]].to_numpy()
    season = v.date.map(lambda d: f"{(d.year if d.month >= 7 else d.year - 1)}")
    res = {"historical_all": audit(pv, yv), "historical_by_season": {}}
    for s in sorted(season.unique()):
        m = (season == s).to_numpy()
        r = audit(pv[m], yv[m])
        res["historical_by_season"][f"{s}-{str(int(s) + 1)[2:]}"] = {
            "n": r["n"], "mean_pD": float(pv[m, 1].mean()), "draw_rate": r["classes"]["draw"]["observed_rate"],
            "draw_test": r["draw_count_test"], "draw_argmax": r["classes"]["draw"]["predicted_as_argmax"]}
    con = sqlite3.connect(f"file:{a.ledger}?mode=ro", uri=True)
    q = pd.read_sql("select p.fixture_key, p.p_home, p.p_draw, p.p_away, o.outcome from predictions p "
                    "join outcomes o using (fixture_key) order by p.fixture_key", con)
    fp = con.execute("select count(*) from predictions").fetchone()[0]
    yp = q.outcome.map({"H": 0, "D": 1, "A": 2}).to_numpy()
    res["prospective"] = {**audit(q[["p_home", "p_draw", "p_away"]].to_numpy(), yp),
                          "ledger_predictions_total": int(fp),
                          "note": "descriptive only; not used for fitting, selection or acceptance"}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=1, default=float))
    for key in ("historical_all", "prospective"):
        r = res[key]; d = r["classes"]["draw"]
        print(key, "n", r["n"], "draws", d["observed"], "expected %.1f" % d["expected"],
              "P(>=obs) %.4f" % r["draw_count_test"]["p_at_least"], "argmaxD", d["predicted_as_argmax"],
              "slope %.2f±%.2f" % (d["calibration"]["slope"], d["calibration"]["slope_se"]),
              "acc", r["accuracy"])
    for s, r in res["historical_by_season"].items():
        print(s, r["n"], "pD %.3f obs %.3f" % (r["mean_pD"], r["draw_rate"]), "P(>=) %.3f" % r["draw_test"]["p_at_least"])


if __name__ == "__main__":
    main()
