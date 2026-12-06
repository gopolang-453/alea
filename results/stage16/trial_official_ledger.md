# Prospective trial: official ledger (prospective-ledger 76cf1c4)

Generated 2026-12-06T18:00:00+00:00. Ledger fingerprint `b186a18b42d3f218`; 30 champion forecasts.

## Accounting

| State | Fixtures |
|---|---|
| awaiting_scheduled_run | 8 |
| pending | 10 |
| settled | 20 |

Timing verification of recorded forecasts against the kickoff of record: {'verified': 28, 'unverified': 2}.

## Champion (settled fixtures)

| Metric | Value | 95% CI |
|---|---|---|
| log_loss | 0.9917 | [+0.8473, +1.1330] |
| brier | 0.5925 | [+0.4864, +0.6942] |
| rps | 0.1820 | [+0.1484, +0.2204] |
| accuracy | 0.4000 | [+0.2000, +0.6000] |

CI method: iid_match (only 2 week blocks; between-week dependence not captured).

n = 20 in 2 week blocks. Recall H/D/A: H 0.88, D 0.00, A 0.20. Outcomes {'H': 8, 'D': 7, 'A': 5}, predicted {'H': 15, 'D': 0, 'A': 5}. ECE 0.069.

xG MAE (n=10): home 0.31, away 0.54, total goals 0.77.
Top scoreline (n=10): top-1 hit 0.30 (model expected 0.12), top-5 hit 0.90.
Exact-score log-loss: not available (no settled v2 rows yet).

### Calibration

| Bin | n | Mean forecast | Observed |
|---|---|---|---|
| [0.0, 0.3) | 32 | 0.244 | 0.219 |
| [0.3, 0.4) | 14 | 0.354 | 0.429 |
| [0.4, 0.5) | 7 | 0.465 | 0.286 |
| [0.5, 0.6) | 5 | 0.539 | 0.600 |
| [0.6, 0.7) | 2 | 0.640 | 1.000 |

### By maximum probability

| Range | n | Accuracy | Log-loss |
|---|---|---|---|
| [0.0, 0.4) | 6 | 0.17 | 1.074 |
| [0.4, 0.5) | 7 | 0.29 | 1.124 |
| [0.5, 0.6) | 5 | 0.60 | 0.926 |
| [0.6, 1.0) | 2 | 1.00 | 0.447 |

Per-team log-loss is in the JSON file (1-4 matches per team; not interpretable on its own).

## Challengers (identical fixtures)

| Model | n | Log-loss | minus champion | 95% CI |
|---|---|---|---|---|
| dc_elo_equal_average | 20 | 1.0184 | +0.0267 | [+0.0052, +0.0476] |
| elo_ordered_logit | 20 | 1.0485 | +0.0568 | [+0.0133, +0.0998] |

## Market (football-data.co.uk B365, de-vigged, local file, aggregates only)

| Odds | n | Market log-loss | Champion minus market | 95% CI |
|---|---|---|---|---|
| early | 20 | 1.0373 | -0.0456 | [-0.1275, +0.0327] |
| closing | 20 | 1.0264 | -0.0347 | [-0.1117, +0.0432] |

football-data.co.uk early odds are collected on Fridays (weekend) / Tuesdays (midweek); ALEA forecasts were recorded earlier, so the market had more information. Closing odds are at kickoff. Aggregates only.

## Limitations

- A few dozen fixtures cannot separate models whose true log-loss differs by 0.005-0.02; about 920 paired fixtures are needed to detect 0.005 (Stage 15 power analysis). No superiority claim is made.
- Market odds come from a personal-use source and are never stored in the public ledger.
