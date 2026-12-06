"""E15-22 (ALEA-A02): does the champion's default tune_params ever select reg=0? Champion used read-only."""
import sys, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parents[2]))
import pandas as pd, numpy as np, harness as H
import alea_predictor_v2_4_1 as dc
D = H.load_results()[["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]]
out = []
for cut in sys.argv[1:] or ["2020-09-12", "2021-08-13", "2022-08-05", "2023-08-11", "2024-08-16", "2025-08-15", "2026-01-02"]:
    tr = D[D.Date < cut].reset_index(drop=True); t = time.time()
    bx, br, res, failed = dc.tune_params(tr, verbose=False, as_of_date=cut)
    r0 = sorted([r for r in res if r[1] == 0.0], key=lambda r: r[2])
    best = sorted(res, key=lambda r: r[2])
    rec = {"cutoff": cut, "n_train": len(tr), "selected_xi": bx, "selected_reg": br, "best3": best[:3],
           "best_reg0": r0[0] if r0 else None, "worst": best[-1], "n_failed": len(failed), "failed": failed, "seconds": round(time.time() - t)}
    out.append(rec); print(json.dumps(rec, default=float), flush=True)
H.save_json(out, H.ROOT / "results/stage15/tune_reg0.json")
