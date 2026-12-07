# Prospective trial with class-wise counts: official ledger (prospective-ledger c8db9b3)

Generated 2026-12-06T19:30:00+00:00. Ledger fingerprint `8505ed7b582d48a2`; 40 champion forecasts.

## Accounting

| State | Fixtures |
|---|---|
| pending | 10 |
| settled | 30 |

Timing verification of recorded forecasts against the kickoff of record: {'verified': 29, 'unverified': 11}.

## Champion (settled fixtures)

| Metric | Value | 95% CI |
|---|---|---|
| log_loss | 1.0452 | [+0.9138, +1.1652] |
| brier | 0.6302 | [+0.5355, +0.7155] |
| rps | 0.1888 | [+0.1564, +0.2246] |
| accuracy | 0.3333 | [+0.1667, +0.5000] |

CI method: iid_match (only 2 week blocks; between-week dependence not captured).

n = 30 in 2 week blocks. Recall H/D/A: H 0.82, D 0.00, A 0.14. Outcomes {'H': 11, 'D': 12, 'A': 7}, predicted {'H': 21, 'D': 0, 'A': 9}. ECE 0.068.

xG MAE (n=20): home 0.61, away 0.70, total goals 0.99.
Top scoreline (n=20): top-1 hit 0.25 (model expected 0.12), top-5 hit 0.70.
Exact-score log-loss: not available (no settled v2 rows yet).

### Class-wise counts (Stage 17)

| Class | Observed | Expected from forecasts | Most-likely picks |
|---|---|---|---|
| home | 11 | 12.8 | 21 |
| draw | 12 | 7.7 | 0 |
| away | 7 | 9.5 | 9 |

Draw count vs the forecasts' own P(D) (exact Poisson-binomial): P(X >= observed) = 0.060, two-sided 0.120. Draw alarm (two-sided < 0.01): not raised.

### Calibration

| Bin | n | Mean forecast | Observed |
|---|---|---|---|
| [0.0, 0.3) | 47 | 0.240 | 0.255 |
| [0.3, 0.4) | 22 | 0.351 | 0.409 |
| [0.4, 0.5) | 9 | 0.460 | 0.222 |
| [0.5, 0.6) | 9 | 0.547 | 0.444 |
| [0.6, 0.7) | 3 | 0.639 | 1.000 |

### By maximum probability

| Range | n | Accuracy | Log-loss |
|---|---|---|---|
| [0.0, 0.4) | 9 | 0.11 | 1.118 |
| [0.4, 0.5) | 9 | 0.22 | 1.152 |
| [0.5, 0.6) | 9 | 0.44 | 1.064 |
| [0.6, 1.0) | 3 | 1.00 | 0.448 |

Per-team log-loss is in the JSON file (1-4 matches per team; not interpretable on its own).

## Challengers (identical fixtures)

| Model | n | Log-loss | minus champion | 95% CI |
|---|---|---|---|---|
| dc_elo_equal_average | 30 | 1.0794 | +0.0343 | [+0.0109, +0.0563] |
| elo_ordered_logit | 30 | 1.1196 | +0.0744 | [+0.0255, +0.1215] |

## Market (football-data.co.uk B365, de-vigged, local file, aggregates only)

| Odds | n | Market log-loss | Champion minus market | 95% CI |
|---|---|---|---|---|
| early | 20 | 1.0373 | -0.0456 | [-0.1275, +0.0327] |
| closing | 20 | 1.0264 | -0.0347 | [-0.1117, +0.0432] |

football-data.co.uk early odds are collected on Fridays (weekend) / Tuesdays (midweek); ALEA forecasts were recorded earlier, so the market had more information. Closing odds are at kickoff. Aggregates only.

## Limitations

- A few dozen fixtures cannot separate models whose true log-loss differs by 0.005-0.02; about 920 paired fixtures are needed to detect 0.005 (Stage 15 power analysis). No superiority claim is made.
- Market odds come from a personal-use source and are never stored in the public ledger.
