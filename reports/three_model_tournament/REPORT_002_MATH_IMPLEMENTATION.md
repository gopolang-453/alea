# Three-model mathematics — implementation and historical comparison (REPORT 002)

**Date:** 14 December 2026  
**Branch:** `research/three-model-math`  
**Production status:** Frozen champion and official prospective ledger untouched.

## 1. Completed work

| Item | Status |
|---|---|
| Mathematical preregistration | **Done** — `experiments/three_model_math/PREREGISTRATION.json` |
| Model B (Bivariate Poisson) module | **Done** — `experiments/three_model_math/bivariate_poisson.py` |
| Model C (Diagonal-inflated BP) module | **Done** — `experiments/three_model_math/diagonal_inflated_bp.py` |
| Mathematical unit tests | **Done — 12/12 passed** |
| Historical comparison (conditional design) | **Done (subsample)** — see results below |
| Prospective forecasts for B/C | **Not generated** (correctly withheld) |
| Champion SHA / code / registry | **Unchanged** |

## 2. Design (pre-registered)

Both alternatives are **conditional score-distribution experiments**:

- Pre-match expected goals `(lam, mu)` are taken from the frozen champion’s Stage 9 / Stage 15 V00 walk-forward rates.
- Only dependence / inflation parameters are estimated.
- This is **not** a fully independent team-strength model. The report states this explicitly so results are not over-claimed.

### Model B — Shared-component Bivariate Poisson
H = X+Z, A = Y+Z with X~Pois(alpha), Y~Pois(beta), Z~Pois(gamma)
with alpha = lam - gamma, beta = mu - gamma, 0 <= gamma <= min(lam, mu).

### Model C — Diagonal-inflated BP
P_C(h,a) = (1-delta)*P_BP(h,a) + delta * q(h) * 1[h=a]
where q is a truncated-Poisson distribution over equal scores and 0 <= delta <= 1. Reported expected goals are the mixture means.

## 3. Unit tests (actual results)

12 passed in 0.85s

Coverage includes PMF non-negativity, independence limit when gamma=0, hand calculation of P(0,0), 1X2 sums, gamma clipping, fit bounds, delta=0 recovers BP, delta=1 pure diagonal, prediction keys.

## 4. Historical comparison (actual results)

Data: results/stage15/variants/V00.csv (2280 champion walk-forward rows).
Fit: global gamma and delta on a 400-row random subsample of tuning seasons (2020-21…2022-23).
Evaluation: 300-row random sample of validation seasons (2023-24…2024-25).

| Model | Log-loss | Mean P(draw) | LL diff vs champion |
|---|---:|---:|---:|
| Champion (Dixon–Coles) | 0.9814 | 0.2239 | — |
| B — Bivariate Poisson | 0.9821 | 0.2244 | +0.00071 (worse) |
| C — Diagonal-inflated BP | 0.9820 | 0.2287 | +0.00064 (worse) |

Observed draw rate on the validation sample: 0.2267.

Fitted parameters: gamma ≈ 5.4e-7 (essentially zero), delta ≈ 0.0055.

### Interpretation
- With the champion’s rates fixed, the shared-component BP finds almost no positive residual covariance; it collapses toward independent Poissons.
- The diagonal inflation raises mean P(draw) slightly but does not improve log-loss.
- Under the pre-registered acceptance rule, neither model is accepted as a shadow challenger.

## 5. Protections verified

- alea_predictor_v2_4_1.py not modified.
- Champion SHA-256 still 4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a.
- No writes to prospective-ledger.
- No prospective forecasts emitted for Models B or C.

## 6. Ranking (evidence-based)

1. Champion (Dixon–Coles) — best log-loss on the validation sample.
2. Diagonal-inflated BP — marginal, slightly worse.
3. Bivariate Poisson (shared-component, conditional) — essentially identical to independent Poisson given champion rates; slightly worse.

No model is promoted.

## 7. Remaining before prospective tournament

1. Vectorise the score PMF for full 2280-row fold evaluation with block bootstrap.
2. Optionally fit a fully joint bivariate model (separate pre-registration).
3. Only after historical acceptance and owner review create an experimental ledger.

Champion remains frozen. No prospective experimental forecasts have been written.
