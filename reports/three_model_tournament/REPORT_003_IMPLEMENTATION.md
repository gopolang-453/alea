# REPORT_003 — Mathematical implementation and unit-test specification

**Date:** 15 December 2026  
**Branch:** `research/three-model-math`  
**Scope:** Implement Models B and C only. No match search, forecasts, historical tournament, or production changes.

## Design decision

Both challengers are conditional score-distribution models. They accept the frozen champion's pre-match expected home and away goal means (`mu_home`, `mu_away`) and replace only the score-distribution layer. They do not independently refit team attack/defence strengths. This limitation must be preserved in every later comparison.

### Model B — Bivariate Poisson

Independent latent counts (X\sim Pois(\alpha)), (Y\sim Pois(\beta)), (Z\sim Pois(\gamma)); goals are (H=X+Z), (A=Y+Z). For champion marginal means, (alpha=\mu_H-\gamma), (eta=\mu_A-\gamma), and (0\leq\gamma\leq\min(\mu_H,\mu_A)). A single shared gamma is estimated by weighted conditional maximum likelihood on the training observations supplied to the fit function.

### Model C — Diagonal-inflated Bivariate Poisson

The joint distribution is ((1-\delta)BP(h,a)+\delta Pois(h;\theta)1[h=a]), with (0\leq\delta\leq0.95), (\theta\geq0), and gamma constrained as above. Gamma, delta and theta are estimated by weighted conditional maximum likelihood. This is a normalized mixture. Its marginal expected goals are **not** the original champion means: (E[H]=(1-\delta)\mu_H+\delta\theta), (E[A]=(1-\delta)\mu_A+\delta\theta). Forecast output must report these adjusted means. No claim of preserved means is made.

## Numerical and reporting safeguards

- PMFs are evaluated with log-sum-exp arithmetic.
- Score grids are not renormalized. Forecasts adaptively extend the grid until a union-bound on omitted probability mass is at most (10^{-10}); the bound is returned with each forecast.
- 1X2 probabilities are sums over the finite grid; the omitted mass is disclosed rather than allocated to an outcome.
- Model B's covariance is gamma and its marginals are Poisson with the supplied means.
- The implementation rejects invalid rates, gamma, delta, non-integer or negative scores.
- No integration with the live forecast pipeline and no experimental ledger are included in this construction-only stage.

## Files introduced

- `experiments/three_model_tournament/score_distributions.py`
- `tests/test_three_model_score_distributions.py`

## Validation status

The test module covers the independent-Poisson limit, a closed-form zero-zero probability, BP normalization/marginal means/covariance, gamma constraints, diagonal-mixture normalization and changed means, increased diagonal mass, disclosed tail mass, and constrained fitting outputs.

**Important:** writing tests is not the same as executing them. This report must be updated with the actual command, environment, test count, pass/fail output, and any fixes once tests have been run. No test pass is claimed in this report.

## Explicitly deferred

- Recovering/reconstructing the historical database.
- Walk-forward backtesting or model ranking.
- Any match selection, upcoming fixture lookup, prediction or prospective ledger write.
- Production integration, champion modification, and model promotion.

The next construction checkpoint is to execute the new unit tests in the repository's supported Python environment, correct any failures, and add numerical edge-case coverage before any historical work begins.
