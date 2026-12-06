# ALEA statistical reliability report (Stage 15)

Code: `experiments/stage15/exp_power.py`, `harness.paired_ci`. Output: `results/stage15/power.json`.

## 1. Dependence structure and choice of bootstrap (ALEA-A03)

Fixtures in the same matchweek share information, both in team form and in the model fit date. The appropriate resampling unit is therefore the ISO week, and every Stage 15 interval is a **paired ISO-week block bootstrap** (2,000 resamples).

| Comparison | Variance inflation from blocking (design effect) |
|---|---:|
| V14 − V00 log-loss differences (2,280 fixtures) | 0.95 |
| Champion − closing market differences (1,140) | 0.93 |
| Champion absolute log-loss (2,280) | 0.83 |

The design effect is below 1: within-week correlation is slightly **negative**, so IID intervals are marginally conservative here. Block and IID intervals were compared for every published comparison and gave **no change in any conclusion**. The committed market comparison (`scripts/compare_vs_market.py`) and the reliability module already used block resampling. Only the frozen champion's `paired_bootstrap_ci` helper is IID, and it is not used for any reported comparison.

There is no universal significance threshold. Each decision below is stated with its own interval and its own pre-declared rule.

## 2. Per-match variability

| Quantity | Mean | SD per match |
|---|---:|---:|
| Champion log-loss | 0.9876 | 0.475 |
| Champion − closing market | +0.0222 | 0.183 |
| V14 − V00 | −0.0041 | 0.056 |

## 3. Sample size needed for 80% power (two-sided α=0.05, design effect applied)

| True difference | Champion vs market | Model variant vs champion |
|---:|---:|---:|
| 0.002 | 61,235 | 5,769 |
| 0.005 | 9,798 | 923 |
| 0.010 | 2,450 | 231 |
| 0.020 | 613 | 58 |

Implications:

* The historical champion-to-market gap of 0.022 is measurable on about 600 fixtures, and it was measured: on 1,140 fixtures the CI is [+0.012, +0.032].
* To show that a model has **closed** the gap to within 0.005 requires about 10,000 fixtures, or 26 Premier League seasons. Statements that ALEA is "as good as the market" cannot be supported statistically in any realistic horizon. Only "significantly worse" or "not distinguishable at δ" can be.
* A variant with a true gain of 0.004–0.005 (the V14 effect size) needs about 900–1,500 paired fixtures, or 2.5–4 seasons of prospective forecasts.

## 4. The live ledger

| Settled forecasts | Minimum detectable gap (80% power) |
|---:|---:|
| 20 (now) | 0.114 |
| 300 (registry promotion threshold) | 0.030 |

With 20 settled forecasts, the champion's log-loss of 0.9917, against 1.0374 for the early market, carries **no evidential weight**: the IID CI is [−0.128, +0.037]. The block bootstrap is degenerate with two weeks. The Stage 14 instruction not to call the model defective because plausible outcomes lost is statistically enforced here. The smallest probability the champion assigned to an actual result was 0.228, so no settled result was an extreme surprise.

## 5. Reliability verdict

* The historical evaluation is reliable: walk-forward, leak-checked (`ALEA_TEMPORAL_LEAKAGE_REPORT.md`), bit-exactly reproducible, and based on 2,280 forecasts with block-bootstrap intervals.
* The prospective record is genuine (`ALEA_PREDICTION_LEDGER_AUDIT.md`) but statistically uninformative until several hundred fixtures have settled.
* The registry's 300-fixture promotion threshold detects only differences of about 0.03 or larger. It is a minimum, not a sufficient condition, for any change of the size seen in Stage 15.
