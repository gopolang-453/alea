"""E15-23: settled prospective ledger forecasts vs market on the same fixtures (aggregates only)."""
import sys, sqlite3
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parents[2]))
import numpy as np, pandas as pd, harness as H
led = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/pl/ledger.sqlite")
con = sqlite3.connect(led)
p = pd.read_sql("SELECT p.fixture_key, p.predicted_at, p.kickoff_at, p.p_home, p.p_draw, p.p_away, o.home_goals, o.away_goals FROM predictions p JOIN outcomes o USING(fixture_key)", con)
ch = pd.read_sql("SELECT c.fixture_key, c.model_id, c.p_home, c.p_draw, c.p_away FROM challenger_predictions c JOIN outcomes o USING(fixture_key)", con)
fd = H.load_footballdata(["2026-27"])
p["date"] = p.fixture_key.str.split("|").str[0]; p["hk"] = p.fixture_key.str.split("|").str[1].map(H._canon); p["ak"] = p.fixture_key.str.split("|").str[2].map(H._canon)
fd["fd_date"] = fd.DateFD.dt.strftime("%Y-%m-%d")
m = p.merge(fd[["hk", "ak", "B365H", "B365D", "B365A", "B365CH", "B365CD", "B365CA", "FTHG", "FTAG", "fd_date"]], on=["hk", "ak"], how="left", validate="one_to_one")
assert m.B365H.notna().all(), m[m.B365H.isna()].fixture_key.tolist()
assert ((m.FTHG == m.home_goals) & (m.FTAG == m.away_goals)).all(), "ledger result differs from football-data"
y = H.outcome_index(m.home_goals, m.away_goals)
P = m[["p_home", "p_draw", "p_away"]].to_numpy()
E = H.devig(m[["B365H", "B365D", "B365A"]].to_numpy(), "shin"); C = H.devig(m[["B365CH", "B365CD", "B365CA"]].to_numpy(), "shin")
lp, le, lc = (H.per_match_losses(x, y)[0] for x in (P, E, C))
res = {"n_settled": len(m), "n_listed_date_differs_from_played_date": int((m.date != m.fd_date).sum()), "results_agree_with_football_data": True,
       "champion_ll": float(lp.mean()), "early_market_ll": float(le.mean()), "closing_market_ll": float(lc.mean()),
       "champion_minus_early": H.paired_ci(lp - le, pd.to_datetime(m.date).to_numpy()),
       "champion_minus_closing": H.paired_ci(lp - lc, pd.to_datetime(m.date).to_numpy()),
       "note": "only 2 ISO-week blocks: the block bootstrap is degenerate; use the IID intervals", "champion_minus_early_iid": H.paired_ci(lp - le, block=False), "champion_minus_closing_iid": H.paired_ci(lp - lc, block=False),
       "played_minus_listed_days": sorted((pd.to_datetime(m.fd_date) - pd.to_datetime(m.date)).dt.days.tolist()),
       "champion_argmax_correct": int((P.argmax(1) == y).sum()), "early_market_argmax_correct": int((E.argmax(1) == y).sum()),
       "min_p_actual_champion": float(P[np.arange(len(y)), y].min()), "mean_p_actual_champion": float(P[np.arange(len(y)), y].mean()),
       "mean_p_actual_early_market": float(E[np.arange(len(y)), y].mean()),
       "max_abs_prob_diff_champion_vs_early_market": float(np.abs(P - E).max()),
       "draws_observed": int((y == 1).sum())}
for mid, g in ch.groupby("model_id"):
    g = g.merge(m[["fixture_key", "home_goals", "away_goals", "date"]], on="fixture_key")
    yy = H.outcome_index(g.home_goals, g.away_goals)
    res[f"challenger_{mid}_ll"] = float(H.per_match_losses(g[["p_home", "p_draw", "p_away"]].to_numpy(), yy)[0].mean())
for k, v in res.items():
    print(k, v)
H.save_json(res, H.ROOT / "results/stage15/ledger_vs_market.json")
