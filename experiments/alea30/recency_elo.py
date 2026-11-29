"""Recency-aware Elo feature experiment with exponential regression toward the prior."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from experiments.alea30.elo_sensitivity import (
    BURN_IN, HOME_ADVANTAGE, OPENFOOTBALL_COMMIT, DEV_COMMIT,
    SEASONS, _import_openfootball, _ordered_predictions,
)
from stages.stage3.team_features import elo_ratings
from stages.stage9.candidates import paired_block_bootstrap, pre_match_features, scores

HALF_LIVES = [None, 365.0, 730.0, 1095.0]
K_FACTOR = 20.0


def recency_elo_features(
    results: pd.DataFrame,
    queries: pd.DataFrame,
    *,
    half_life_days: float | None,
    k_factor: float = K_FACTOR,
    home_advantage: float = HOME_ADVANTAGE,
    initial_rating: float = 1500.0,
) -> pd.DataFrame:
    if half_life_days is not None and (not np.isfinite(half_life_days) or half_life_days <= 0):
        raise ValueError("half_life_days must be positive and finite, or None")
    required_results = {"Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "available_at"}
    required_queries = {"Date", "HomeTeam", "AwayTeam", "cutoff_utc"}
    if required_results - set(results.columns):
        raise ValueError(f"results missing columns: {sorted(required_results - set(results.columns))}")
    if required_queries - set(queries.columns):
        raise ValueError(f"queries missing columns: {sorted(required_queries - set(queries.columns))}")

    res = results.copy()
    res["Date"] = pd.to_datetime(res["Date"]).dt.normalize()
    res["available_at"] = pd.to_datetime(res["available_at"], utc=True)
    res = res.sort_values(["Date", "HomeTeam", "AwayTeam"]).reset_index(drop=True)
    batches = [g for _, g in res.groupby("Date", sort=True)]
    batch_available = [g["available_at"].max() for g in batches]

    q = queries.copy()
    q["Date"] = pd.to_datetime(q["Date"]).dt.normalize()
    q["cutoff_utc"] = pd.to_datetime(q["cutoff_utc"], utc=True)
    order = q["cutoff_utc"].reset_index(drop=True).argsort(kind="stable").to_numpy()

    ratings: dict[str, float] = {}
    last_update: dict[str, pd.Timestamp] = {}
    next_batch = 0
    feature = np.empty(len(q), dtype=float)

    def rating_at(team: str, day: pd.Timestamp) -> float:
        value = ratings.get(team, initial_rating)
        previous = last_update.get(team)
        if previous is None or half_life_days is None:
            return float(value)
        elapsed = max(0.0, float((day - previous).days))
        decay = 0.5 ** (elapsed / half_life_days)
        return float(initial_rating + (value - initial_rating) * decay)

    for position in order:
        cutoff = q["cutoff_utc"].iloc[position]
        while next_batch < len(batches) and batch_available[next_batch] <= cutoff:
            batch = batches[next_batch]
            day = pd.Timestamp(batch["Date"].iloc[0]).normalize()
            base: dict[str, float] = {}
            deltas: dict[str, float] = {}
            for row in batch.itertuples(index=False):
                home, away = row.HomeTeam, row.AwayTeam
                rh = base.setdefault(home, rating_at(home, day))
                ra = base.setdefault(away, rating_at(away, day))
                expected_home = 1.0 / (1.0 + 10.0 ** (-((rh + home_advantage) - ra) / 400.0))
                hg, ag = int(row.FTHG), int(row.FTAG)
                actual_home = 1.0 if hg > ag else 0.5 if hg == ag else 0.0
                change = k_factor * (actual_home - expected_home)
                deltas[home] = deltas.get(home, 0.0) + change
                deltas[away] = deltas.get(away, 0.0) - change
            for team, delta in deltas.items():
                ratings[team] = base[team] + delta
                last_update[team] = day
            next_batch += 1

        row = q.iloc[position]
        fixture_day = row["Date"]
        feature[position] = (
            rating_at(row["HomeTeam"], fixture_day)
            + home_advantage
            - rating_at(row["AwayTeam"], fixture_day)
        )

    return pd.DataFrame({"elo_diff": feature}, index=queries.index)


def select_half_life_from_development(grid: dict[str, dict[str, Any]]) -> str:
    if not grid:
        raise ValueError("half-life grid must not be empty")
    return min(
        grid,
        key=lambda key: (
            float(grid[key]["development"]["log_loss"]),
            float(grid[key]["development"]["brier"]),
            float("inf") if key == "none" else float(key),
        ),
    )


def run_experiment(candidate_path: Path, champion_path: Path, database: Path, data_dir: Path) -> dict[str, Any]:
    results, fingerprint = _import_openfootball(database, data_dir)
    candidate = pd.read_csv(candidate_path)
    champion = pd.read_csv(champion_path)
    candidate["Date"] = pd.to_datetime(candidate["Date"]).dt.normalize()
    champion["Date"] = pd.to_datetime(champion["date"]).dt.normalize()
    champion = champion.rename(columns={"home_team": "HomeTeam", "away_team": "AwayTeam"})
    keys = ["Date", "HomeTeam", "AwayTeam"]
    cutoff = champion[keys + ["prediction_cutoff_utc", "actual"]]
    rows = candidate.merge(cutoff, on=keys, how="left", validate="one_to_one")
    if rows["prediction_cutoff_utc"].isna().any():
        raise RuntimeError("some candidate fixtures have no champion prediction cutoff")
    if (rows["actual_x"] != rows["actual_y"]).any():
        raise RuntimeError("candidate and champion outcomes disagree")
    rows["actual"] = rows["actual_x"]
    rows["cutoff_utc"] = pd.to_datetime(rows["prediction_cutoff_utc"], utc=True)
    rows = rows.merge(
        results[keys + ["available_at"]], on=keys, how="left", validate="one_to_one"
    )
    if rows["available_at"].isna().any():
        raise RuntimeError("OpenFootball source is missing candidate fixtures")
    rows = rows.rename(columns={"available_at": "result_available_at"})
    rows["result_available_at"] = pd.to_datetime(rows["result_available_at"], utc=True)
    if (rows["cutoff_utc"] >= rows["result_available_at"]).any():
        raise RuntimeError("prediction cutoff is not before result availability")

    pool = results.copy()
    pool["cutoff_utc"] = pool["Date"].dt.tz_localize("UTC")
    pool = pool.iloc[BURN_IN:].copy()
    pool = pool.rename(columns={"available_at": "result_available_at"})

    grid: dict[str, dict[str, Any]] = {}
    predictions: dict[str, np.ndarray] = {}
    stored_features = rows["elo_diff"].to_numpy(dtype=float)
    for half_life in HALF_LIVES:
        key = "none" if half_life is None else str(int(half_life))
        row_features = recency_elo_features(results, rows, half_life_days=half_life)
        pool_features = recency_elo_features(results, pool, half_life_days=half_life)
        if half_life is None:
            feature_error = float(np.max(np.abs(row_features["elo_diff"].to_numpy() - stored_features)))
            if feature_error > 1e-5:
                return {
                    "status": "BLOCKED_FEATURE_REPRODUCTION",
                    "feature_max_abs_error": feature_error,
                    "required_max_abs_error": 1e-5,
                    "decision": "NO RECENCY RESULTS SCORED",
                    "source_fingerprint": fingerprint,
                }
        model_rows = rows.copy()
        model_pool = pool.copy()
        model_rows["elo_diff"] = row_features["elo_diff"].to_numpy()
        model_pool["elo_diff"] = pool_features["elo_diff"].to_numpy()
        predictions[key] = _ordered_predictions(model_rows, model_pool, K_FACTOR)
        grid[key] = {"development": {}, "final_holdout": {}}

    champion_p = rows[["dc_champion_H", "dc_champion_D", "dc_champion_A"]].to_numpy(dtype=float)
    outcomes = rows["actual"].to_numpy()
    dates = rows["Date"].to_numpy()
    development = ~rows["period"].astype(str).str.startswith("final_holdout").to_numpy()
    holdout = ~development
    for key, p in predictions.items():
        grid[key]["development"] = scores(p[development], outcomes[development])
        grid[key]["final_holdout"] = scores(p[holdout], outcomes[holdout])
        grid[key]["development"]["vs_champion"] = paired_block_bootstrap(
            p[development], champion_p[development], outcomes[development], dates[development]
        )
        grid[key]["final_holdout"]["vs_champion"] = paired_block_bootstrap(
            p[holdout], champion_p[holdout], outcomes[holdout], dates[holdout]
        )

    selected = select_half_life_from_development(grid)
    comparison = grid[selected]["final_holdout"]["vs_champion"]
    dev_comparison = grid[selected]["development"]["vs_champion"]
    accepted = (
        comparison["log_loss_ci95"][1] < 0
        and comparison["brier_diff"] <= 0
        and dev_comparison["log_loss_diff"] < 0
    )
    return {
        "status": "COMPLETED",
        "experiment": "E2 recency-aware Elo; K fixed at 20 and home advantage fixed at 50",
        "source": {
            "openfootball_commit": OPENFOOTBALL_COMMIT,
            "repository_dev_commit": DEV_COMMIT,
            "seasons": SEASONS,
            "store_fingerprint": fingerprint,
            "source_rows": int(len(results)),
        },
        "protocol": {
            "half_life_days": HALF_LIVES,
            "decay": "rating deviation from 1500 is multiplied by 0.5 ** (elapsed_days / half_life_days)",
            "k_factor": K_FACTOR,
            "home_advantage": HOME_ADVANTAGE,
            "burn_in_matches_excluded_from_mapping_training": BURN_IN,
            "selection": "development log loss only; Brier tie-break; holdout not used for selection",
        },
        "baseline_feature_reproduction_max_abs_error": feature_error,
        "selected_half_life": selected,
        "selected_holdout_vs_champion": comparison,
        "selected_decision": "ACCEPT" if accepted else "REJECT",
        "grid": grid,
        "notes": [
            "All variants use identical fixtures, cutoffs, source results and K=20.",
            "The no-decay variant must reproduce stored Elo features before any candidate is scored.",
            "The frozen Dixon-Coles champion is unchanged.",
            "A historical result is not sufficient for promotion; prospective validation remains required.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-predictions", type=Path, required=True)
    parser.add_argument("--champion-predictions", type=Path, required=True)
    parser.add_argument("--database", type=Path, default=Path("/tmp/alea-recency.sqlite"))
    parser.add_argument("--data-dir", type=Path, default=Path("/tmp/alea-recency-data"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = run_experiment(args.candidate_predictions, args.champion_predictions, args.database, args.data_dir)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Experiment status:", report["status"])
    if report["status"] != "COMPLETED":
        print("Decision:", report["decision"])
        return 0
    print("Selected half-life:", report["selected_half_life"])
    print("Selected decision:", report["selected_decision"])
    print("Selected holdout comparison:", json.dumps(report["selected_holdout_vs_champion"], sort_keys=True))
    for key, result in report["grid"].items():
        print(
            f"Half-life={key}: dev LL={result['development']['log_loss']:.5f}, "
            f"holdout LL={result['final_holdout']['log_loss']:.5f}, "
            f"holdout dLL={result['final_holdout']['vs_champion']['log_loss_diff']:+.5f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
