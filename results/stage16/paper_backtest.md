# Paper-betting backtest of the pre-declared rule

Rule `alea_paper_rule_v1` (sha256 `3a13f7cf17fbe81f`), pre-declared minimum edge 0.05. Flat 1-unit stakes, one bet per fixture, B365 early odds (raw), CLV against B365 closing. Aggregates only; odds are personal-use data and are not committed.

Known biases:
- xi=0.0018 was selected on development seasons, so development-period bets are partly in-sample
- football-data.co.uk early odds are collected Tue/Fri, usually after the information cutoff the model used (the market knows more), which is conservative for the model but not a real decision-time record
- historical odds are a single bookmaker; limits, availability and stake acceptance are ignored

'Mean claimed EV' is the model's own EV of the bets it chose. Picking the largest of three noisy edges (often long-odds away prices) inflates it: a winner's-curse effect. The realised ROI is the evidence.

Prospective ledger: INVALID AS A BETTING TEST: odds were collected after the forecasts, not at a recorded decision time; reported only for completeness.

## all_2280

| Min edge | Bets | Bet share | ROI | 95% CI | Max DD (units) | Mean claimed EV | CLV raw | Beat close | CLV de-vig EV | H/D/A bets |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.00 | 1937 | 0.85 | -0.078 | [-0.154, -0.001] | 193.7 | +0.203 | +0.013 | 0.45 | -0.040 | 718/157/1062 |
| 0.02 | 1777 | 0.78 | -0.083 | [-0.167, +0.005] | 198.0 | +0.220 | +0.014 | 0.45 | -0.039 | 648/133/996 |
| 0.05 (declared) | 1552 | 0.68 | -0.064 | [-0.154, +0.036] | 155.6 | +0.247 | +0.014 | 0.45 | -0.039 | 547/105/900 |
| 0.10 | 1202 | 0.53 | -0.097 | [-0.205, +0.013] | 181.5 | +0.297 | +0.014 | 0.45 | -0.039 | 409/64/729 |

## holdout_2025_26

| Min edge | Bets | Bet share | ROI | 95% CI | Max DD (units) | Mean claimed EV | CLV raw | Beat close | CLV de-vig EV | H/D/A bets |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.00 | 314 | 0.83 | -0.078 | [-0.268, +0.126] | 50.7 | +0.195 | +0.018 | 0.52 | -0.036 | 113/28/173 |
| 0.02 | 291 | 0.77 | -0.106 | [-0.306, +0.111] | 56.0 | +0.210 | +0.017 | 0.52 | -0.036 | 105/23/163 |
| 0.05 (declared) | 250 | 0.66 | -0.101 | [-0.332, +0.157] | 53.9 | +0.239 | +0.019 | 0.52 | -0.035 | 82/17/151 |
| 0.10 | 189 | 0.50 | -0.114 | [-0.385, +0.182] | 50.2 | +0.293 | +0.021 | 0.52 | -0.034 | 57/10/122 |

## development_2020_25

| Min edge | Bets | Bet share | ROI | 95% CI | Max DD (units) | Mean claimed EV | CLV raw | Beat close | CLV de-vig EV | H/D/A bets |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.00 | 1623 | 0.85 | -0.078 | [-0.161, +0.011] | 169.9 | +0.204 | +0.012 | 0.44 | -0.040 | 605/129/889 |
| 0.02 | 1486 | 0.78 | -0.078 | [-0.165, +0.016] | 171.0 | +0.222 | +0.013 | 0.44 | -0.040 | 543/110/833 |
| 0.05 (declared) | 1302 | 0.69 | -0.057 | [-0.150, +0.047] | 141.2 | +0.248 | +0.013 | 0.44 | -0.039 | 465/88/749 |
| 0.10 | 1013 | 0.53 | -0.094 | [-0.206, +0.026] | 161.5 | +0.298 | +0.013 | 0.44 | -0.040 | 352/54/607 |

## prospective_ledger (INVALID timing)

| Min edge | Bets | Bet share | ROI | 95% CI | Max DD (units) | Mean claimed EV | CLV raw | Beat close | CLV de-vig EV | H/D/A bets |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.00 | 18 | 0.90 | +0.043 | [-0.646, +0.793] | 7.2 | +0.242 | +0.030 | 0.67 | -0.026 | 7/2/9 |
| 0.02 | 18 | 0.90 | +0.043 | [-0.646, +0.793] | 7.2 | +0.242 | +0.030 | 0.67 | -0.026 | 7/2/9 |
| 0.05 (declared) | 13 | 0.65 | +0.146 | [-0.750, +1.204] | 5.2 | +0.321 | +0.037 | 0.69 | -0.018 | 4/0/9 |
| 0.10 | 11 | 0.55 | +0.355 | [-0.705, +1.491] | 3.5 | +0.368 | +0.048 | 0.73 | -0.006 | 4/0/7 |

