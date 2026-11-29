"""Pre-registered Elo home-advantage sensitivity on the Stage 9 candidate fixtures."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import scipy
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
HOME_ADVANTAGES = [25.0, 40.0, 50.0, 60.0, 75.0]
K_FACTOR = 20.0
BURN_IN = 380


def select_home_advantage_from_development(grid: dict[str, dict[str, Any]]) -> float:
    """Choose home advantage using development log loss only."""
    if not grid:
        raise ValueError("home-advantage grid must not be empty")
    return min((float(v) for v in grid), key=lambda v: (float(grid[str(v)]["development"]["log_loss"]), float(grid[str(v)]["development"]["brier"]), v))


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

    def feature_frames(home_advantage: float) -> tuple[pd.DataFrame, pd.DataFrame]:
        config = EloConfig(k_factor=K_FACTOR, home_advantage=home_advantage)
        row_features = pre_match_features(results, rows, elo=config)
        pool_features = pre_match_features(results, pool_base, elo=config)
        model_rows = rows.copy()
        model_pool = pool_base.copy()
        model_rows["elo_diff"] = row_features["elo_diff"].to_numpy()
        model_pool["elo_diff"] = pool_features["elo_diff"].to_numpy()
        return model_rows, model_pool

    # Verify the reconstructed feature itself before spending time fitting a grid.
    print("Reconstructing baseline Elo features at K=20", flush=True)
    baseline_rows, baseline_pool = feature_frames(50.0)
    feature_error = float(np.max(np.abs(
        baseline_rows["elo_diff"].to_numpy(dtype=float) - stored_features
    )))
    if feature_error > 1e-5:
        return {
            "experiment": "E3 Elo home-advantage sensitivity; K fixed at 20",
            "status": "BLOCKED_REPRODUCTION",
            "source": {"openfootball_commit": OPENFOOTBALL_COMMIT,
                       "repository_dev_commit": DEV_COMMIT,
                       "seasons": SEASONS, "store_fingerprint": fingerprint,
                       "source_rows": int(len(results))},
            "reproduction_gate": {
                "status": "FAIL",
                "feature_max_abs_error": feature_error,
                "required_max_abs_error": 1e-5,
                "reason": "Rebuilt K=20, HA=50 Elo features do not reproduce stored Stage 9 elo_diff values.",
            },
            "grid": {},
            "decision": "NO K-FACTOR RESULTS SCORED",
        }

    print("Fitting baseline Elo K=20", flush=True)
    baseline_prediction = _ordered_predictions(baseline_rows, baseline_pool, K_FACTOR)
    finite = np.all(np.isfinite(baseline_prediction), axis=1) & np.all(np.isfinite(stored), axis=1)
    if not finite.all():
        return {
            "experiment": "E3 Elo home-advantage sensitivity; K fixed at 20",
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
    probability_reproduction_warning = max_abs_error > 1e-5

    predictions["50.0"] = baseline_prediction
    grid["50.0"] = {"development": {}, "final_holdout": {}}
    for ha in HOME_ADVANTAGES:
        if ha == 50.0:
            continue
        print(f"Fitting Elo home advantage={ha}", flush=True)
        model_rows, model_pool = feature_frames(ha)
        predictions[str(ha)] = _ordered_predictions(model_rows, model_pool, K_FACTOR)
        grid[str(ha)] = {"development": {}, "final_holdout": {}}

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

    selected_ha = select_home_advantage_from_development(grid)
    selected = grid[str(selected_ha)]
    holdout_diff = selected["final_holdout"]["vs_champion"]
    accepted = (
        holdout_diff["log_loss_ci95"][1] < 0
        and holdout_diff["brier_diff"] <= 0
        and selected["development"]["vs_champion"]["log_loss_diff"] < 0
    )
    return {
        "experiment": "E3 Elo home-advantage sensitivity; K fixed at 20",
        "source": {
            "openfootball_commit": OPENFOOTBALL_COMMIT,
            "repository_dev_commit": DEV_COMMIT,
            "seasons": SEASONS,
            "store_fingerprint": fingerprint,
            "source_rows": int(len(results)),
        },
        "runtime": {"numpy": np.__version__, "pandas": pd.__version__, "scipy": scipy.__version__},
        "protocol": {
            "home_advantage_values": HOME_ADVANTAGES,
            "k_factor": K_FACTOR,
            "burn_in_matches_excluded_from_mapping_training": BURN_IN,
            "mapping": "prequential ordered logit, ridge 0.001",
            "selection": "minimum development log loss; Brier tie-break; holdout not used for selection",
            "promotion_rule": "holdout paired weekly-bootstrap log-loss CI upper < 0, holdout Brier diff <= 0, development log-loss diff < 0",
        },
        "reproduction_gate": {
            "status": "PASS_FEATURES_WITH_PROBABILITY_WARNING" if probability_reproduction_warning else "PASS",
            "baseline_home_advantage": 50.0,
            "feature_max_abs_error": feature_error,
            "probability_max_abs_error_vs_stored": max_abs_error,
            "probability_warning": probability_reproduction_warning,
            "probability_note": "Stored probability mapping differs; all K candidates below are refitted in this same pinned runtime." if probability_reproduction_warning else "Stored probability mapping reproduced.",
            "max_absolute_probability_difference_vs_stored_elo_candidate": max_abs_error,
            "fixtures": int(len(rows)),
        },
        "status": "COMPLETED",
        "selected_home_advantage_from_development": selected_ha,
        "selected_home_advantage_holdout_vs_champion": holdout_diff,
        "selected_home_advantage_decision": "ACCEPT" if accepted else "REJECT",
        "grid": grid,
        "notes": [
            "All home-advantage candidates use identical fixtures and cutoffs, with K fixed at 20.",
            "The K=20, HA=50 feature reproduction gate must pass before alternatives are scored.",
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
    print("Baseline reproduction:", report["reproduction_gate"])
    if report.get("status") != "COMPLETED":
        print("Experiment status:", report.get("status"))
        print("Decision:", report.get("decision"))
        return 0
    print("Selected home advantage:", report["selected_home_advantage_from_development"])
    print("Decision:", report["selected_home_advantage_decision"])
    print("Holdout comparison:", json.dumps(report["selected_home_advantage_holdout_vs_champion"], sort_keys=True))
    for value, result in report["grid"].items():
        print(f"HA={value}: dev LL={result['development']['log_loss']:.5f}, holdout LL={result['final_holdout']['log_loss']:.5f}, holdout dLL={result['final_holdout']['vs_champion']['log_loss_diff']:+.5f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
