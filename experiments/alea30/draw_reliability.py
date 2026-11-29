"""Draw-probability reliability diagnostics for ALEA Stage 9 prediction exports.

This is analysis-only: it never changes model probabilities or promotion status.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


def _wilson_interval(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float] | None:
    if total == 0:
        return None
    p = successes / total
    denominator = 1.0 + z * z / total
    centre = (p + z * z / (2.0 * total)) / denominator
    radius = z * np.sqrt((p * (1.0 - p) / total) + z * z / (4.0 * total * total)) / denominator
    return max(0.0, centre - radius), min(1.0, centre + radius)


def draw_reliability(
    predictions: pd.DataFrame,
    *,
    period: str | None = "final_holdout_2025-26",
    bins: int = 10,
) -> dict[str, Any]:
    """Summarise draw calibration for each H/D/A model triplet in one period."""
    if bins < 2 or bins > 100:
        raise ValueError("bins must be between 2 and 100")
    required = {"period", "actual"}
    missing = required - set(predictions.columns)
    if missing:
        raise ValueError(f"predictions missing columns: {sorted(missing)}")

    frame = predictions.copy() if period is None else predictions.loc[predictions["period"] == period].copy()
    if frame.empty:
        raise ValueError(f"no prediction rows found for period {period!r}")
    if not set(frame["actual"].dropna().unique()).issubset({"H", "D", "A"}):
        raise ValueError("actual outcomes must be H, D or A")

    models = sorted(
        column[:-2]
        for column in frame.columns
        if column.endswith("_D")
        and column[:-2] + "_H" in frame.columns
        and column[:-2] + "_A" in frame.columns
    )
    if not models:
        raise ValueError("no complete model probability triplets ending _H, _D and _A")

    edges = np.linspace(0.0, 1.0, bins + 1)
    output: dict[str, Any] = {
        "period": period,
        "n_matches": int(len(frame)),
        "bins": bins,
        "bin_edges": [round(float(x), 8) for x in edges],
        "models": {},
        "notes": [
            "Wilson intervals describe uncertainty in the observed draw frequency within each bin.",
            "Bins are fixed-width probability intervals; the final bin includes probability 1.0.",
            "This diagnostic does not fit a calibration mapping or alter predictions.",
        ],
    }
    observed = (frame["actual"].to_numpy() == "D").astype(int)

    for model in models:
        column = model + "_D"
        p = pd.to_numeric(frame[column], errors="coerce").to_numpy(dtype=float)
        if not np.all(np.isfinite(p)) or np.any((p < 0.0) | (p > 1.0)):
            raise ValueError(f"{column} must contain finite probabilities in [0, 1]")
        if not np.allclose(
            frame[[model + "_H", model + "_D", model + "_A"]].sum(axis=1).to_numpy(dtype=float),
            1.0,
            atol=2e-6,
            rtol=0.0,
        ):
            raise ValueError(f"{model} H/D/A probabilities must sum to 1 within 2e-6")

        # Right-edge convention: [0,.1), ..., [.9,1.0].
        index = np.minimum(np.floor(p * bins).astype(int), bins - 1)
        rows = []
        for b in range(bins):
            mask = index == b
            n = int(mask.sum())
            if n:
                draws = int(observed[mask].sum())
                interval = _wilson_interval(draws, n)
                mean_p = float(p[mask].mean())
                observed_rate = draws / n
                rows.append({
                    "bin": b,
                    "lower": float(edges[b]),
                    "upper": float(edges[b + 1]),
                    "n": n,
                    "mean_predicted_draw": mean_p,
                    "observed_draw_rate": observed_rate,
                    "calibration_gap_predicted_minus_observed": mean_p - observed_rate,
                    "observed_draw_rate_wilson_95": list(interval) if interval else None,
                })
            else:
                rows.append({
                    "bin": b,
                    "lower": float(edges[b]),
                    "upper": float(edges[b + 1]),
                    "n": 0,
                    "mean_predicted_draw": None,
                    "observed_draw_rate": None,
                    "calibration_gap_predicted_minus_observed": None,
                    "observed_draw_rate_wilson_95": None,
                })

        overall_mean = float(p.mean())
        actual_rate = float(observed.mean())
        output["models"][model] = {
            "n": int(len(frame)),
            "mean_predicted_draw": overall_mean,
            "observed_draw_rate": actual_rate,
            "aggregate_gap_predicted_minus_observed": overall_mean - actual_rate,
            "draw_brier_component": float(np.mean((p - observed) ** 2)),
            "reliability_weighted_absolute_gap": float(
                sum(row["n"] * abs(row["calibration_gap_predicted_minus_observed"])
                    for row in rows if row["n"]) / len(frame)
            ),
            "reliability_bins": rows,
        }
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--period", default="final_holdout_2025-26")
    parser.add_argument("--bins", type=int, default=10)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    data = pd.read_csv(args.predictions)
    report = draw_reliability(data, period=args.period, bins=args.bins)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Draw reliability report written: {args.out}")
    print(f"Period: {report['period']} | matches: {report['n_matches']} | models: {len(report['models'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
