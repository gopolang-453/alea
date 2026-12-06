# ALEA baseline reproduction report (Stage 15)

The original benchmark outputs (`results/stage9_mle/`, `results/stage9_market/`) were **preserved unchanged**. Every rerun was written to `results/stage15/`.

## 1. Commands

```bash
. .venv/bin/activate
python scripts/run_stage9_mle_backtest.py --model v2.4.1 --holdout-season 2025-26 --min-train-matches 380 --step-days 7 --output-dir results/stage15/repro_v241   # logs/repro_v241.log
python scripts/run_stage9_mle_backtest.py --model dev    --holdout-season 2025-26 --min-train-matches 380 --step-days 7 --output-dir results/stage15/repro_dev    # logs/repro_dev.log
python experiments/stage15/exp_baseline_tables.py   # -> results/stage15/baseline_tables.json
python experiments/stage15/exp_market_devig.py      # -> results/stage15/market_devig.json
```

## 2. Results

| Item | Committed | Reproduced | Difference |
|---|---|---|---|
| Champion forecasts (2,280) | `results/stage9_mle/predictions.csv` | `repro_v241/predictions.csv` | **max 0.0 (bit-exact)**; identical training hashes |
| Champion development LL (1,900) | 0.97963 | 0.97963 | 0 |
| Champion holdout LL (380) | 1.02735 | 1.02735 | 0 |
| Holdout with temperature (reported, not applied) | 1.0271 | 1.0271 | 0 |
| Dev model alea-dc-dev | — | max probability difference vs champion 1.04e-4 | LL identical to 5 dp |
| Champion − B365 closing (Shin), 1,140 fixtures | +0.0222 [+0.0122, +0.0317] | +0.0222 | exact (same seed) |
| Independent harness V00 vs champion | — | max 1.2e-4, median 3e-6 | — |

## 3. Baseline tables (from `baseline_tables.json`)

| Window | n | Champion LL | Brier | Accuracy | B365 closing LL | B365 early LL |
|---|---:|---:|---:|---:|---:|---:|
| Development 2020-09-12 to 2025-05-25 | 1,900 | 0.9796 | 0.5821 | 0.539 | 0.9521 | 0.9579 |
| Holdout 2025-26 | 380 | 1.0274 | 0.6164 | 0.474 | 1.0137 | 1.0194 |
| 2026-27 to 3 Dec (untouched; V00 harness) | 130 | 1.0240 | — | — | 1.0245 | 1.0273 |

Development recall for home/draw/away was 0.77 / 0.00 / 0.61. Draw recall is also 0 for the market.

Goals (development): mean absolute error 0.975 home and 0.924 away; exact-score log-loss 3.006; the top-scoreline hit rate is 10.8%.

## 4. Verdict

The baseline is **fully reproducible from a clean checkout**, given the store and the local odds files. Every published champion number was confirmed. No baseline output was overwritten.
