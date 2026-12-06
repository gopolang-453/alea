# ALEA mathematical audit (Stage 15)

Subject: the frozen champion `alea_predictor_v2_4_1.py` (SHA-256 `4cfc6108…f022a`). Evidence comes from code reading, independent reimplementation (`experiments/stage15/harness.py`), optimiser checks (E15-02), the existing exact-market tests (`tests/test_06_score_grid.py`, `test_15_exact_score_probabilities.py`, `test_stage2_exact_markets.py`) and the Stage 15 experiments.

## 1. Model as implemented

For a match between home team \(i\) and away team \(j\):

\[ \lambda = \exp(a_i - d_j + h),\qquad \mu = \exp(a_j - d_i), \]
\[ P(X=x, Y=y) = \tau_\rho(x,y;\lambda,\mu)\,\mathrm{Pois}(x;\lambda)\,\mathrm{Pois}(y;\mu), \]

with the Dixon–Coles factor \(\tau\) equal to \(1-\lambda\mu\rho\), \(1+\lambda\rho\), \(1+\mu\rho\) and \(1-\rho\) on the scorelines 0-0, 0-1, 1-0 and 1-1, and 1 elsewhere. The sign convention follows the code's `tau()`. The fitted objective is

\[ -\sum_m w_m \log P(x_m,y_m) + r\Big(\sum_i a_i^2 + \sum_i (d_i-\bar d)^2\Big),\qquad w_m = e^{-\xi\,\Delta_m}, \]

where \(\Delta_m\) is the age in days relative to the newest training match. The constraint \(\sum a_i = 0\) is imposed by centring. \(\rho\) is reparameterised through a logistic map onto the interval that keeps every \(\tau\) factor positive for **every** team pairing (`rho_valid_interval`), and is capped at ±0.3.

## 2. Verdicts

| Component | Check | Verdict |
|---|---|---|
| τ correction and sign | Matches Dixon & Coles (1997) eq. 4.2. The four corrections \(d_{00}+d_{01}+d_{10}+d_{11}\) sum to exactly 0, so the distribution stays normalised. | **Correct** |
| Validity of ρ | Logistic reparameterisation inside the joint feasible interval, so no negative cell probability is possible for any pairing. This fixes the v2.2 defect. | **Correct** |
| 1X2 / O/U / BTTS | Closed form: Skellam plus the DC corrections, and Poisson(λ+μ) plus corrections. No truncation. Tests agree with a 150-goal grid to about 1e-15. | **Correct** |
| Scoreline grid | 0..15. The grid is not renormalised, and the omitted tail is reported. | **Correct** |
| Identifiability | Attack values are centred and the defence mean acts as the unshrunk intercept, so there are 2n+1 effective parameters. | **Correct** |
| Shrinkage | Ridge on attack and on centred defence. reg=0 is permitted by the API and is harmful (V07, E15-22) → ALEA-A02 | **Correct when r>0.** The r=0 path is unsafe. Production and dev are guarded, and the frozen champion grid is documented. |
| Time decay origin | \(\Delta\) is measured from the newest training match, not from the fold cutoff. A constant shift in the origin multiplies every weight by the same factor, which is equivalent to rescaling r. V02 shows a measured effect of ≈0 (+0.00000 dev) → ALEA-A04 | **Mathematically imperfect, empirically immaterial**; closed |
| Weight scale | Weights are not normalised, so the effective balance between likelihood and penalty drifts with sample size (V01, V11) | Immaterial (V01 +0.0004, n.s.) |
| Optimiser | L-BFGS-B with a numerical gradient and a single start. Against analytic gradients and 5 random starts on 6 folds, the objective gap was 0.000000 → ALEA-A07 | **Converges to the optimum**; not a defect |
| Goal model adequacy | Development dispersion (var/mean) of residual counts is 1.05 home and 1.09 away (holdout 0.87/0.90). Predicted total goals are 2.85 against an observed 2.92. | Poisson adequate; negative binomial not warranted |
| Draw probability | Dev mean pD 0.233 against an observed 0.228. Resolution is ordered but narrow (`ALEA_CALIBRATION_REPORT.md`). | Consistent |
| Default tuning (`tune_params`) | Selects reg=0 at 3 of 7 season-start cutoffs, and ξ swings between 0 and 0.005 (E15-22) → ALEA-A02 | **Defective in the tuned-backtest path**; production uses fixed ξ and r and is unaffected |

## 3. Is Dixon–Coles implemented correctly?

**Yes.** The likelihood, the τ correction, the parameter constraints, the market probabilities and the optimisation are mathematically correct. They are independently reproduced: the champion's Stage 9 run is bit-exact on rerun, and an independent analytic-gradient implementation matches 2,280 forecasts within 1.2e-4. The defects found are confined to the following:

1. the unpenalised (r=0) and automatically tuned paths (ALEA-A02);
2. the decay-origin convention (ALEA-A04), whose effect was measured to be zero.

## 4. Are the team ratings reliable?

They are reliable for teams with a season or more of Premier League history at r=1. They are **fragile for newly promoted teams early in a season**, where only shrinkage keeps them bounded. With r=0, Nottingham Forest (14 Aug 2022) and Burnley (23 Aug 2025) received λ up to 12.2. The model has no information about promoted teams beyond prior Premier League seasons, if any, and shrinkage toward the mean. A Championship-strength prior would be the principled fix, but it needs second-tier data (blocked; see the data pipeline audit). Rating stability across folds is limited by the information content of goals alone. Shots add a small amount (V14, about −0.004 log-loss).

## 5. Shin de-vigging (market side)

Shin's method was implemented in `scripts/compare_vs_market.py` and reimplemented in `experiments/stage15/exp_market_devig.py`. The Shin z parameter is solved by bisection so that the implied probabilities sum to 1, and the result was checked against proportional, power and odds-ratio de-vigging. It is **correctly implemented**, but **not demonstrably better**: the methods differ by at most 0.0008 log-loss (E15-04).
