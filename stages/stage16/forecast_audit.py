"""Independent audit of every champion forecast stored in the prospective ledger.

Recomputes each check from the stored score matrix rather than trusting the
pipeline's own summary fields. Read-only: opens the ledger with ``mode=ro``.

Checks per forecast that carries a score grid (payload schema v2):
  * H + D + A = 1                                  |err| <= 1e-9
  * grid sum + declared omitted tail = 1           |err| <= 1e-9
  * omitted tail mass small                        <= 1e-6
  * H/D/A equal the grid's lower/diag/upper sums   |err| <= 1e-6
  * grid marginal means equal stored lambda        |err| <= 1e-5
  * stored xG columns equal lambda (3 d.p.)        |err| <= 5e-4 + 1e-9
  * top-5 scorelines are the 5 largest grid cells, in order, probabilities within 1e-6
  * no negative cells
  * model module SHA-256 and parameters equal the frozen champion's
Checks for every row (champion and challengers): predicted_at < kickoff_at and
H + D + A = 1. Legacy rows without a grid are counted, not failed.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

CHAMPION_SHA256 = "4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a"
CHAMPION_PARAMS = {"xi": 0.0018, "reg": 1.0}
TOL_1X2 = 1e-9
TOL_GRID_SUM = 1e-9
TOL_TAIL = 1e-6
TOL_AGG = 1e-6
TOL_MEAN = 1e-5
TOL_XG_COL = 5e-4 + 1e-9
TOL_TOP = 1e-6


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def audit_row(row: Dict[str, Any]) -> List[str]:
    """Return a list of problems for one champion prediction row (empty = OK)."""
    problems: List[str] = []
    s = row["p_home"] + row["p_draw"] + row["p_away"]
    if abs(s - 1) > TOL_1X2:
        problems.append(f"1x2 sum {s!r}")
    if _ts(row["predicted_at"]) >= _ts(row["kickoff_at"]):
        problems.append("predicted at or after kickoff")
    extra = json.loads(row["payload_json"]).get("extra", {})
    dist = extra.get("distribution")
    if not dist or "score_grid" not in dist:
        return problems
    g = np.asarray(dist["score_grid"], dtype=float)
    if g.ndim != 2 or g.shape[0] != g.shape[1]:
        return problems + [f"grid shape {g.shape}"]
    if (g < 0).any():
        problems.append("negative grid cell")
    tail = float(dist.get("omitted_tail_mass", 0.0))
    if abs(g.sum() + tail - 1) > TOL_GRID_SUM:
        problems.append(f"grid sum {g.sum()!r} + tail {tail!r} != 1")
    if tail > TOL_TAIL or tail < 0:
        problems.append(f"omitted tail {tail!r}")
    agg = (np.tril(g, -1).sum(), np.trace(g), np.triu(g, 1).sum())
    for name, a, p in zip("HDA", agg, (row["p_home"], row["p_draw"], row["p_away"])):
        if abs(a - p) > TOL_AGG:
            problems.append(f"{name} {p!r} vs grid {a!r}")
    i = np.arange(g.shape[0])
    eh, ea = float((g.sum(1) * i).sum()), float((g.sum(0) * i).sum())
    par = extra.get("parameters", {})
    lh, la = par.get("lambda_home"), par.get("lambda_away")
    if lh is None or la is None:
        problems.append("lambda missing")
    else:
        if abs(eh - lh) > TOL_MEAN or abs(ea - la) > TOL_MEAN:
            problems.append(f"grid means ({eh:.6f},{ea:.6f}) vs lambda ({lh:.6f},{la:.6f})")
        for col, lam in (("expected_goals_home", lh), ("expected_goals_away", la)):
            if row.get(col) is not None and abs(row[col] - lam) > TOL_XG_COL:
                problems.append(f"{col} {row[col]} vs lambda {lam}")
    top = extra.get("top_scorelines") or []
    if len(top) < 5:
        problems.append("fewer than 5 top scorelines")
    else:
        flat = np.argsort(-g, axis=None, kind="stable")[:5]
        for k, (idx, t) in enumerate(zip(flat, top[:5])):
            a, b = divmod(int(idx), g.shape[1])
            cell = g[a, b]
            ta, tb = (int(x) for x in t["score"].split("-"))
            if abs(g[ta, tb] - t["probability"]) > TOL_TOP or abs(cell - g[ta, tb]) > TOL_TOP:
                problems.append(f"top-{k + 1} {t['score']} not the {k + 1}th largest cell")
    model = extra.get("model", {})
    if model.get("module_sha256") != CHAMPION_SHA256:
        problems.append(f"module sha {model.get('module_sha256')}")
    params = model.get("parameters", {})
    for k, v in CHAMPION_PARAMS.items():
        if params.get(k) != v:
            problems.append(f"parameter {k}={params.get(k)!r}")
    return problems


def audit_ledger(path: str | Path) -> Dict[str, Any]:
    uri = f"file:{Path(path).resolve()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    try:
        preds = [dict(r) for r in conn.execute("SELECT * FROM predictions ORDER BY fixture_key")]
        try:
            chall = [dict(r) for r in conn.execute("SELECT * FROM challenger_predictions")]
        except sqlite3.OperationalError:
            chall = []
    finally:
        conn.close()
    failures: Dict[str, List[str]] = {}
    with_grid = 0
    for r in preds:
        probs = audit_row(r)
        if '"score_grid"' in r["payload_json"]:
            with_grid += 1
        if probs:
            failures[r["fixture_key"]] = probs
    for c in chall:
        probs = []
        if abs(c["p_home"] + c["p_draw"] + c["p_away"] - 1) > TOL_1X2:
            probs.append("1x2 sum")
        if _ts(c["predicted_at"]) >= _ts(c["kickoff_at"]):
            probs.append("predicted at or after kickoff")
        if probs:
            failures[f"{c['model_id']}:{c['fixture_key']}"] = probs
    return {"ok": not failures, "champion_rows": len(preds), "champion_rows_with_grid": with_grid,
            "legacy_rows_without_grid": len(preds) - with_grid, "challenger_rows": len(chall),
            "failures": failures,
            "tolerances": {"1x2": TOL_1X2, "grid_sum": TOL_GRID_SUM, "tail": TOL_TAIL,
                           "aggregation": TOL_AGG, "mean_vs_lambda": TOL_MEAN, "xg_column": TOL_XG_COL,
                           "top5": TOL_TOP}}


def file_sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
