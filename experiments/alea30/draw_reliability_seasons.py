"""Run draw-reliability diagnostics separately for every season in a Stage 9 export."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd

from experiments.alea30.draw_reliability import draw_reliability


def draw_reliability_by_season(predictions: pd.DataFrame, bins: int = 10) -> dict[str, Any]:
    if "season" not in predictions.columns:
        raise ValueError("predictions missing columns: ['season']")
    if predictions["season"].isna().any():
        raise ValueError("season values must not be missing")
    seasons: dict[str, Any] = {}
    for season, frame in predictions.groupby("season", sort=True):
        result = draw_reliability(frame, period=None, bins=bins)
        result["period_labels"] = sorted(str(x) for x in frame["period"].dropna().unique())
        seasons[str(season)] = result
    if not seasons:
        raise ValueError("no season rows found")
    return {
        "source_rows": int(len(predictions)),
        "season_count": len(seasons),
        "bins": bins,
        "seasons": seasons,
        "notes": [
            "These are diagnostics of stored prequential predictions, not refits.",
            "Season-level results may reflect different prediction periods; period_labels records the source labels.",
            "No probabilities are recalibrated and no model is promoted.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--bins", type=int, default=10)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    data = pd.read_csv(args.predictions)
    report = draw_reliability_by_season(data, bins=args.bins)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\\n", encoding="utf-8")
    print(f"Rows: {report['source_rows']} | seasons: {report['season_count']}")
    for season, entry in report["seasons"].items():
        champion = entry["models"].get("dc_champion", {})
        print(
            f"{season}: n={entry['n_matches']} "
            f"champion mean draw={champion.get('mean_predicted_draw', float('nan')):.4f} "
            f"observed={champion.get('observed_draw_rate', float('nan')):.4f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
