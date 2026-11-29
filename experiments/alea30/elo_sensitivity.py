"""Pre-registered Elo K-factor sensitivity on the Stage 9 candidate fixtures."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from scripts import fetch_openfootball
from scripts.run_stage9_candidate_evaluation import load_results
from stages.stage1.data_store import PersistentDataStore, ingest_results_frame
from stages.stage9.candidates import (
    EloConfig,
    OrderedLogit,
    paired_block_bootstrap,
    pre_match_features,
    prequential,
    scores,
)

OPENFOOTBALL_COMMIT = "e6744429ee395bc86f247348c6184bb08d4eb361"
DEV_COMMIT = "f13874be72583ca20bdeaaf1e0db17383fbcd45f"
SEASONS = ["2019-20", "2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]
K_FACTORS = [10.0, 15.0, 20.0, 25.0, 30.0, 40.0]
HOME_ADVANTAGE = 50.0
BURN_IN = 380


def select_k_from_development(grid: dict[str, dict[str, Any]]) -> float:
    """Choose K using development log loss only; holdout metrics are ignored."""
    if not grid:
        raise ValueError("K-factor grid must not be empty")
    return min(
        (float(k) for k in grid),
        key=lambda k: (float(grid[str(k)]["development"]["log_loss"]),
                       float(grid[str(k)]["development"]["brier"]), k),
    )


def _import_openfootball(database: Path, data_dir: Path) -> tuple[pd.DataFrame, str]:
    fetch_openfootball.BASE_URL = (
        "https://raw.githubusercontent.com/openfootball/football.json/" + OPENFOOTBALL_COMMIT
    )
    with PersistentDataStore(database) as store:
        for season in SEASONS:
            path, url = fetch_openfootball.fetch_season(season, data_dir / (season + ".json"))
            corrections: list[dict[str, Any]] = []
            frame = fetch_openfootball.parse_openfootball_file(path, season, corrections=corrections)
            ingest_results_frame(store, frame, source=url, available_offset_hours=36.0)
        fingerprint = store.fingerprint()
        results = store.snapshot(pd.Timestamp("2100-01-01", tz="UTC").to_pydatetime()).to_results_frame()
    results["Date"] = pd.to_datetime(results["Date"]).dt.normalize()
    results["available_at"] = pd.to_datetime(results["available_at"], utc=True)
    results["actual"] = np.where(
        results["FTHG"] > results["FTAG"], "H",
        np.where(results["FTHG"] == results["FTAG"], "D", "A"),
    )
    results = results.sort_values(["Date", "HomeTeam", "AwayTeam"]).reset_index(drop=True)
    return results, fingerprint


def _ordered_predictions(rows: pd.DataFrame, pool: pd.DataFrame, k_factor: float) -> np.ndarray:
    def fit_predict(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
        x = train["elo_diff"].to_numpy(dtype=float)
        labels = train["actual"].to_numpy()
        y = np.asarray([{"H": 0, "D": 1, "A": 2}[label] for label in labels], dtype=int)
        def loss(theta: np.ndarray) -> float:
            p = OrderedLogit._probs(theta, x)
            return float(-np.mean(np.log(np.clip(p[np.arange(len(y)), y], 1e-12, 1.0)))
                         + 0.001 * theta[0] ** 2)
        # First use the repository's exact optimizer settings for reproducibility.
        model = OrderedLogit(0.001)
        try:
            model.fit(x, labels)
        except RuntimeError:
            # SciPy can report an abnormal line search despite a finite, useful
            # iterate. Retry with explicit line-search/iteration limits.
            retry = minimize(
                loss, x0=np.array([0.5, -0.5, 0.0]), method="L-BFGS-B",
                options={"maxiter": 3000, "maxls": 50, "ftol": 1e-12, "gtol": 1e-8},
            )
            if not np.all(np.isfinite(retry.x)):
                raise RuntimeError(f"ordered logit retry failed for K={k_factor}")
            if not retry.success and np.linalg.norm(retry.jac, ord=np.inf) > 1e-5:
                retry2 = minimize(
                    loss, x0=retry.x, method="BFGS",
                    options={"maxiter": 3000, "gtol": 1e-8},
                )
                if not np.all(np.isfinite(retry2.x)) or (
                    not retry2.success and np.linalg.norm(retry2.jac, ord=np.inf) > 1e-5
                ):
                    raise RuntimeError(f"ordered logit retry did not converge for K={k_factor}")
                retry = retry2
            model.params = retry.x
        return model.predict(test["elo_diff"].to_numpy(dtype=float))
    return prequential(rows, fit_predict, min_training_rows=BURN_IN, training_pool=pool)


def run_experiment(
    candidate_path: Path,
    champion_path: Path,
    database: Path,
    data_dir: Path,
) -> dict[str, Any]:
    results, fingerprint = _import_openfootball(database, data_dir)
    candidate = pd.read_csv(candidate_path)
    champion = pd.read_csv(champion_path)
    candidate["Date"] = pd.to_datetime(candidate["Date"]).dt.normalize()
    champion["Date"] = pd.to_datetime(champion["date"]).dt.normalize()
    champion = champion.rename(columns={
        "home_team": "HomeTeam",
        "away_team": "AwayTeam",
    })
    keys = ["Date", "HomeTeam", "AwayTeam"]
    cutoff = champion[keys + ["prediction_cutoff_utc", "actual"]]
    rows = candidate.merge(cutoff, on=keys, how="left", validate="one_to_one")
    if rows["prediction_cutoff_utc"].isna().any():
        raise RuntimeError("some candidate fixtures have no matching champion prediction cutoff")
    if (rows["actual_x"] != rows["actual_y"]).any():
        raise RuntimeError("candidate and champion prediction exports disagree on outcomes")
    rows["actual"] = rows["actual_x"]
    rows["cutoff_utc"] = pd.to_datetime(rows["prediction_cutoff_utc"], utc=True)

    result_columns = keys + ["available_at", "FTHG", "FTAG"]
    rows = rows.merge(results[result_columns], on=keys, how="left", validate="one_to_one")
    if rows["available_at"].isna().any():
        raise RuntimeError("OpenFootball source is missing one or more candidate fixtures")
    rows = rows.rename(columns={"available_at": "result_available_at"})
    rows["result_available_at"] = pd.to_datetime(rows["result_available_at"], utc=True)
    if (rows["cutoff_utc"] >= rows["result_available_at"]).any():
        raise RuntimeError("a prediction cutoff is not before its own result availability")
    actual_from_source = np.where(
        rows["FTHG"] > rows["FTAG"], "H",
        np.where(rows["FTHG"] == rows["FTAG"], "D", "A"),
    )
    if not np.array_equal(rows["actual"].to_numpy(), actual_from_source):
        raise RuntimeError("OpenFootball outcomes disagree with stored prediction outcomes")

    pool_base = results.copy()
    pool_base["cutoff_utc"] = pool_base["Date"].dt.tz_localize("UTC")
    pool_base = pool_base.iloc[BURN_IN:].copy()
    pool_base = pool_base.rename(columns={"available_at": "result_available_at"})

    grid: dict[str, dict[str, Any]] = {}
    predictions: dict[str, np.ndarray] = {}
    stored_features = rows["elo_diff"].to_numpy(dtype=float)
    stored = rows[["elo_ordered_logit_H", "elo_ordered_logit_D", "elo_ordered_logit_A"]].to_numpy(dtype=float)

    def feature_frames(k: float) -> tuple[pd.DataFrame, pd.DataFrame]:
        config = EloConfig(k_factor=k, home_advantage=HOME_ADVANTAGE)
        row_features = pre_match_features(results, rows, elo=config)
        pool_features = pre_match_features(results, pool_base, elo=config)
        model_rows = rows.copy()
        model_pool = pool_base.copy()
        model_rows["elo_diff"] = row_features["elo_diff"].to_numpy()
        model_pool["elo_diff"] = pool_features["elo_diff"].to_numpy()
        return model_rows, model_pool

    # Verify the reconstructed feature itself before spending time fitting a grid.
    print("Reconstructing baseline Elo features at K=20", flush=True)
    baseline_rows, baseline_pool = feature_frames(20.0)
    feature_error = float(np.max(np.abs(
        baseline_rows["elo_diff"].to_numpy(dtype=float) - stored_features
    )))
    if feature_error > 1e-5:
        return {
            "experiment": "E1 Elo K-factor sensitivity; home advantage fixed at 50",
            "status": "BLOCKED_REPRODUCTION",
            "source": {"openfootball_commit": OPENFOOTBALL_COMMIT,
                       "repository_dev_commit": DEV_COMMIT,
                       "seasons": SEASONS, "store_fingerprint": fingerprint,
                       "source_rows": int(len(results))},
            "reproduction_gate": {
                "status": "FAIL",
                "feature_max_abs_error": feature_error,
                "required_max_abs_error": 1e-5,
                "reason": "Rebuilt K=20 Elo features do not reproduce stored Stage 9 elo_diff values.",
            },
            "grid": {},
            "decision": "NO K-FACTOR RESULTS SCORED",
        }

    print("Fitting baseline Elo K=20", flush=True)
    baseline_prediction = _ordered_predictions(baseline_rows, baseline_pool, 20.0)
    finite = np.all(np.isfinite(baseline_prediction), axis=1) & np.all(np.isfinite(stored), axis=1)
    if not finite.all():
        return {
            "experiment": "E1 Elo K-factor sensitivity; home advantage fixed at 50",
            "status": "BLOCKED_REPRODUCTION",
            "source": {"openfootball_commit": OPENFOOTBALL_COMMIT,
                       "repository_dev_commit": DEV_COMMIT,
                       "seasons": SEASONS, "store_fingerprint": fingerprint,
                       "source_rows": int(len(results))},
            "reproduction_gate": {
                "status": "FAIL", "feature_max_abs_error": feature_error,
                "reason": "K=20 baseline produced missing probabilities.",
            },
            "grid": {},
            "decision": "NO K-FACTOR RESULTS SCORED",
        }
    max_abs_error = float(np.max(np.abs(baseline_prediction - stored)))
    if max_abs_error > 1e-5:
        return {
            "experiment": "E1 Elo K-factor sensitivity; home advantage fixed at 50",
            "status": "BLOCKED_REPRODUCTION",
            "source": {"openfootball_commit": OPENFOOTBALL_COMMIT,
                       "repository_dev_commit": DEV_COMMIT,
                       "seasons": SEASONS, "store_fingerprint": fingerprint,
                       "source_rows": int(len(results))},
            "reproduction_gate": {
                "status": "FAIL",
                "feature_max_abs_error": feature_error,
                "probability_max_abs_error": max_abs_error,
                "required_max_abs_error": 1e-5,
                "reason": "K=20 ordered-logit probabilities do not reproduce stored Stage 9 predictions.",
            },
            "grid": {},
            "decision": "NO K-FACTOR RESULTS SCORED",
        }

    predictions["20.0"] = baseline_prediction
    grid["20.0"] = {"development": {}, "final_holdout": {}}
    for k in K_FACTORS:
        if k == 20.0:
            continue
        print(f"Fitting Elo K={k}", flush=True)
        model_rows, model_pool = feature_frames(k)
        predictions[str(k)] = _ordered_predictions(model_rows, model_pool, k)
        grid[str(k)] = {"development": {}, "final_holdout": {}}

    champion_p = rows[["dc_champion_H", "dc_champion_D", "dc_champion_A"]].to_numpy(dtype=float)
    outcomes = rows["actual"].to_numpy()
    dates = rows["Date"].to_numpy()
    development = ~rows["period"].astype(str).str.startswith("final_holdout").to_numpy()
    holdout = ~development
    for k, p in predictions.items():
        grid[k]["development"] = scores(p[development], outcomes[development])
        grid[k]["final_holdout"] = scores(p[holdout], outcomes[holdout])
        grid[k]["development"]["vs_champion"] = paired_block_bootstrap(
            p[development], champion_p[development], outcomes[development], dates[development]
        )
        grid[k]["final_holdout"]["vs_champion"] = paired_block_bootstrap(
            p[holdout], champion_p[holdout], outcomes[holdout], dates[holdout]
        )

    selected_k = select_k_from_development(grid)
    selected = grid[str(selected_k)]
    holdout_diff = selected["final_holdout"]["vs_champion"]
    accepted = (
        holdout_diff["log_loss_ci95"][1] < 0
        and holdout_diff["brier_diff"] <= 0
        and selected["development"]["vs_champion"]["log_loss_diff"] < 0
    )
    return {
        "experiment": "E1 Elo K-factor sensitivity; home advantage fixed at 50",
        "source": {
            "openfootball_commit": OPENFOOTBALL_COMMIT,
            "repository_dev_commit": DEV_COMMIT,
            "seasons": SEASONS,
            "store_fingerprint": fingerprint,
            "source_rows": int(len(results)),
        },
        "protocol": {
            "k_factors": K_FACTORS,
            "home_advantage": HOME_ADVANTAGE,
            "burn_in_matches_excluded_from_mapping_training": BURN_IN,
            "mapping": "prequential ordered logit, ridge 0.001",
            "selection": "minimum development log loss; Brier tie-break; holdout not used for selection",
            "promotion_rule": "holdout paired weekly-bootstrap log-loss CI upper < 0, holdout Brier diff <= 0, development log-loss diff < 0",
        },
        "reproduction_gate": {
            "status": "PASS",
            "baseline_k": 20.0,
            "feature_max_abs_error": feature_error,
            "max_absolute_probability_difference_vs_stored_elo_candidate": max_abs_error,
            "fixtures": int(len(rows)),
        },
        "status": "COMPLETED",
        "selected_k_from_development": selected_k,
        "selected_k_holdout_vs_champion": holdout_diff,
        "selected_k_decision": "ACCEPT" if accepted else "REJECT",
        "grid": grid,
        "notes": [
            "All K candidates use the same fixtures, prediction cutoffs, result availability policy and home advantage.",
            "The K=20 reproduction gate must pass before alternative K results are considered.",
            "The frozen Dixon-Coles champion is used only as a comparator and is not modified.",
            "This is a historical experiment; prospective validation is still required before any promotion.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-predictions", type=Path, required=True)
    parser.add_argument("--champion-predictions", type=Path, required=True)
    parser.add_argument("--database", type=Path, default=Path("/tmp/alea-elo.sqlite"))
    parser.add_argument("--data-dir", type=Path, default=Path("/tmp/alea-openfootball"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = run_experiment(args.candidate_predictions, args.champion_predictions, args.database, args.data_dir)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("K=20 reproduction:", report["reproduction_gate"])
    if report.get("status") != "COMPLETED":
        print("Experiment status:", report.get("status"))
        print("Decision:", report.get("decision"))
        return 0
    print("Selected K from development:", report["selected_k_from_development"])
    print("Selected K holdout decision:", report["selected_k_decision"])
    for k, result in report["grid"].items():
        print(
            f"K={k}: development LL={result['development']['log_loss']:.5f}, "
            f"holdout LL={result['final_holdout']['log_loss']:.5f}, "
            f"holdout dLL={result['final_holdout']['vs_champion']['log_loss_diff']:+.5f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
