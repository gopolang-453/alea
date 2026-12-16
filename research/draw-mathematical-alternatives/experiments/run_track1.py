#!/usr/bin/env python3
"""Leakage-safe Track 1: champion lambdas, alternative joint score distributions.

The champion is imported read-only. Fits are performed once per chronological
14-day test block, with all training dates strictly earlier than the block.
Candidate dependence parameters are estimated only from previously completed
out-of-fold forecasts. No prospective ledger data is read or written.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize, minimize_scalar

import alea_predictor_v2_4_1 as champion
from candidates import BivariatePoisson, DiagonalInflatedBP
from experiments.eval_harness import summarise


def load_results(database: str) -> pd.DataFrame:
    conn = sqlite3.connect(database)
    try:
        rows = conn.execute(
            "SELECT payload_json FROM records WHERE kind='result'"
        ).fetchall()
    finally:
        conn.close()
    records = [json.loads(row[0]) for row in rows]
    frame = pd.DataFrame(records).rename(columns={
        "date": "Date", "home": "HomeTeam", "away": "AwayTeam",
        "fthg": "FTHG", "ftag": "FTAG",
    })
    frame["Date"] = pd.to_datetime(frame["Date"], errors="raise")
    return frame.sort_values(["Date", "HomeTeam", "AwayTeam"]).reset_index(drop=True)


def outcome_code(home_goals: int, away_goals: int) -> int:
    return 0 if home_goals > away_goals else 2 if home_goals < away_goals else 1


def _candidate_probs(lambda_h: float, lambda_a: float, kappa: float, model: str, p: float = 0.0) -> np.ndarray:
    shared = float(kappa * min(lambda_h, lambda_a))
    if model == "A":
        obj = BivariatePoisson(lambda_h, lambda_a, shared, max_goals=15)
    else:
        obj = DiagonalInflatedBP(lambda_h, lambda_a, shared, p=p, max_goals=15)
    out = obj.outcome_probs()
    probs = np.array([out["home"], out["draw"], out["away"]], dtype=float)
    total = probs.sum()
    if not np.isfinite(total) or total <= 0:
        raise FloatingPointError("candidate produced invalid 1X2 probability mass")
    return probs / total


def _fit_dependence(history: list[dict]) -> tuple[float, float]:
    """Fit kappa and p from prior out-of-fold score observations only."""
    if len(history) < 100:
        return 0.05, 0.05

    def nll_a(kappa: float) -> float:
        total = 0.0
        for r in history:
            shared = kappa * min(r["lambda_h"], r["lambda_a"])
            prob = BivariatePoisson(r["lambda_h"], r["lambda_a"], shared, max_goals=15).pmf(r["hg"], r["ag"])
            total -= np.log(max(prob, 1e-300))
        return total

    fit_a = minimize_scalar(nll_a, bounds=(0.0, 0.999), method="bounded")
    kappa_a = float(np.clip(fit_a.x if fit_a.success else 0.05, 0.0, 0.999))

    def nll_b(theta: np.ndarray) -> float:
        kappa, p = float(theta[0]), float(theta[1])
        total = 0.0
        for r in history:
            shared = kappa * min(r["lambda_h"], r["lambda_a"])
            prob = DiagonalInflatedBP(
                r["lambda_h"], r["lambda_a"], shared, p=p, max_goals=15
            ).pmf(r["hg"], r["ag"])
            total -= np.log(max(prob, 1e-300))
        return total

    fit_b = minimize(
        nll_b, np.array([kappa_a, 0.05]), method="L-BFGS-B",
        bounds=((0.0, 0.999), (0.0, 1.0)),
    )
    if fit_b.success and np.all(np.isfinite(fit_b.x)):
        kappa_b, p_b = map(float, fit_b.x)
    else:
        kappa_b, p_b = kappa_a, 0.05
    return kappa_a, float(np.clip(p_b, 0.0, 1.0))


def _paired_block_ci(rows: list[dict], key_a: str, key_b: str, seed: int = 20261216) -> dict:
    """Paired bootstrap by 14-day fold, preserving within-fold dependence."""
    fold_ids = sorted({r["fold"] for r in rows})
    grouped = {f: [r for r in rows if r["fold"] == f] for f in fold_ids}
    rng = np.random.default_rng(seed)
    diffs_log, diffs_brier = [], []
    for _ in range(1000):
        sampled = rng.choice(fold_ids, size=len(fold_ids), replace=True)
        sample = [r for f in sampled for r in grouped[int(f)]]
        if not sample:
            continue
        pa = np.array([r[key_a] for r in sample], dtype=float)
        pb = np.array([r[key_b] for r in sample], dtype=float)
        y = np.array([r["y"] for r in sample], dtype=int)
        onehot = np.eye(3)[y]
        la = -np.log(np.clip(pa[np.arange(len(y)), y], 1e-15, 1.0)).mean()
        lb = -np.log(np.clip(pb[np.arange(len(y)), y], 1e-15, 1.0)).mean()
        ba = np.mean(np.sum((pa - onehot) ** 2, axis=1))
        bb = np.mean(np.sum((pb - onehot) ** 2, axis=1))
        diffs_log.append(la - lb)
        diffs_brier.append(ba - bb)
    return {
        "log_loss_A_minus_B_ci95": np.quantile(diffs_log, [0.025, 0.975]).tolist(),
        "brier_A_minus_B_ci95": np.quantile(diffs_brier, [0.025, 0.975]).tolist(),
        "bootstrap_samples": 1000,
        "unit": "14-day chronological fold",
    }


def run(database: str, output: str, min_train_matches: int = 380, step_days: int = 14) -> dict:
    data = load_results(database)
    days = data["Date"].dt.normalize()
    unique_days = sorted(days.unique())
    if len(data) < min_train_matches + 1:
        raise ValueError("not enough historical matches for Track 1")

    first_idx = next(i for i, day in enumerate(unique_days) if int((days < day).sum()) >= min_train_matches)
    cut = pd.Timestamp(unique_days[first_idx])
    last = pd.Timestamp(days.max())
    prior_forecasts: list[dict] = []
    predictions: list[dict] = []
    fold_no = 0

    while cut <= last:
        end = cut + pd.Timedelta(days=step_days)
        train = data[days < cut]
        test = data[(days >= cut) & (days < end)]
        if not test.empty:
            assert train["Date"].dt.normalize().max() < test["Date"].dt.normalize().min()
            fold_no += 1
            params = champion.fit_model(
                train, xi=0.0018, reg=1.0, verbose=False, as_of_date=cut
            )
            kappa_a, p_b = _fit_dependence(prior_forecasts)
            # Candidate B uses its own kappa fit on the same past-only history.
            # Refit the two parameters jointly when sufficient history exists.
            kappa_b = kappa_a
            if len(prior_forecasts) >= 100:
                def nll_b(theta):
                    kappa, p = map(float, theta)
                    total = 0.0
                    for r in prior_forecasts:
                        shared = kappa * min(r["lambda_h"], r["lambda_a"])
                        pmf = DiagonalInflatedBP(
                            r["lambda_h"], r["lambda_a"], shared, p=p, max_goals=15
                        ).pmf(r["hg"], r["ag"])
                        total -= np.log(max(pmf, 1e-300))
                    return total
                # _fit_dependence already optimises p; use its p and the A kappa
                # as a stable initial point. A separate joint fit is performed below.
                opt = minimize(nll_b, np.array([kappa_a, p_b]), method="L-BFGS-B",
                               bounds=((0.0, 0.999), (0.0, 1.0)))
                if opt.success:
                    kappa_b, p_b = map(float, opt.x)

            fold_rows = []
            for row in test.itertuples(index=False):
                lam_h, lam_a, prior_only = champion._lam_mu(
                    params, row.HomeTeam, row.AwayTeam, allow_new_teams=True
                )
                champ_p = champion._predict_outcome_probs(
                    params, row.HomeTeam, row.AwayTeam, allow_new_teams=True
                )
                y = outcome_code(int(row.FTHG), int(row.FTAG))
                rec = {
                    "fold": fold_no, "cutoff": cut.date().isoformat(),
                    "date": pd.Timestamp(row.Date).date().isoformat(),
                    "season": str(row.Season), "home": row.HomeTeam, "away": row.AwayTeam,
                    "hg": int(row.FTHG), "ag": int(row.FTAG), "y": y,
                    "lambda_h": float(lam_h), "lambda_a": float(lam_a),
                    "champion": np.asarray(champ_p, dtype=float).tolist(),
                    "prior_only": bool(prior_only),
                    "kappa_A": kappa_a, "kappa_B": kappa_b, "p_B": p_b,
                }
                rec["candidate_A"] = _candidate_probs(lam_h, lam_a, kappa_a, "A")
                rec["candidate_B"] = _candidate_probs(lam_h, lam_a, kappa_b, "B", p_b)
                fold_rows.append(rec)
                predictions.append(rec)

            # Only after the fold has been scored do its outcomes enter future
            # dependence-parameter estimation.
            prior_forecasts.extend(fold_rows)
        cut = end

    if not predictions:
        raise RuntimeError("Track 1 produced no test predictions")
    y = np.array([r["y"] for r in predictions], dtype=int)
    metrics = {}
    for name in ("champion", "candidate_A", "candidate_B"):
        probs = np.array([r[name] for r in predictions], dtype=float)
        metrics[name] = summarise(y, probs)

    by_season = {}
    for season in sorted({r["season"] for r in predictions}):
        group = [r for r in predictions if r["season"] == season]
        yy = np.array([r["y"] for r in group], dtype=int)
        by_season[season] = {
            name: summarise(yy, np.array([r[name] for r in group], dtype=float))
            for name in ("champion", "candidate_A", "candidate_B")
        }

    ci_a = _paired_block_ci(predictions, "champion", "candidate_A")
    ci_b = _paired_block_ci(predictions, "champion", "candidate_B")
    report = {
        "protocol": {
            "track": "Track 1 — fixed frozen-champion expected goals",
            "training_cutoff": "strictly before test-block first date",
            "test_block_days": step_days,
            "minimum_training_matches": min_train_matches,
            "champion_xi": 0.0018,
            "champion_reg": 1.0,
            "dependence_parameter_estimation": "maximum likelihood on earlier out-of-fold predictions only; default kappa=0.05,p=0.05 until 100 prior forecasts",
            "prospective_ledger_used": False,
            "candidate_tuning_on_test_fold": False,
        },
        "n_predictions": len(predictions),
        "n_folds": fold_no,
        "metrics": metrics,
        "paired_block_bootstrap": {
            "champion_minus_candidate_A": ci_a,
            "champion_minus_candidate_B": ci_b,
        },
        "by_season": by_season,
        "candidate_parameter_last_fold": {
            "kappa_A": predictions[-1]["kappa_A"],
            "kappa_B": predictions[-1]["kappa_B"],
            "p_B": predictions[-1]["p_B"],
        },
    }
    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    csv_path = out.with_suffix(".predictions.csv")
    flat = []
    for r in predictions:
        item = {k: v for k, v in r.items() if k not in ("champion", "candidate_A", "candidate_B")}
        for name in ("champion", "candidate_A", "candidate_B"):
            for label, value in zip(("p_home", "p_draw", "p_away"), r[name]):
                item[f"{name}_{label}"] = float(value)
        flat.append(item)
    pd.DataFrame(flat).to_csv(csv_path, index=False)
    return report



class SQLiteResearchDataAdapter:
    """Concrete read-only adapter over the validated ALEA SQLite result store."""

    def __init__(self, database_path: str):
        self.database_path = str(database_path)

    def run_track1(
        self, output: str, min_train_matches: int = 380, step_days: int = 14
    ) -> dict:
        return run(
            self.database_path, output,
            min_train_matches=min_train_matches, step_days=step_days,
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--min-train-matches", type=int, default=380)
    parser.add_argument("--step-days", type=int, default=14)
    args = parser.parse_args()
    report = run(args.database, args.output, args.min_train_matches, args.step_days)
    print(json.dumps({
        "n_predictions": report["n_predictions"],
        "n_folds": report["n_folds"],
        "metrics": report["metrics"],
        "report": args.output,
        "predictions": str(Path(args.output).with_suffix(".predictions.csv")),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
