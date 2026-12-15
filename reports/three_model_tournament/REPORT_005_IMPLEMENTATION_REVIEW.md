# REPORT_005 — Implementation review and numerical corrections

**Date:** 15 December 2026  
**Branch:** `research/three-model-math`  
**Scope:** Review the already-committed Model B/C implementations; improve numerical correctness and expected-goal reporting. No fixtures or matches were searched.

## 1. Canonical implementation

The canonical modules are:

- `experiments/three_model_math/bivariate_poisson.py`
- `experiments/three_model_math/diagonal_inflated_bp.py`
- Tests: `tests/three_model_math/test_bp_dibp_math.py`
- Design: `experiments/three_model_math/PREREGISTRATION.json`

The duplicate implementation created during this review under `experiments/three_model_tournament/` was removed. There is now one canonical implementation and one canonical test suite.

## 2. Review findings and fixes committed

### Model B — exact latent zero-rate handling

The previous PMF used a small epsilon in logarithms for zero latent rates. That approximated impossible events with tiny non-zero probabilities. The PMF now handles zero-rate cases explicitly and uses log-sum-exp accumulation.

The forecast previously reported expected goals calculated from the finite score grid. That under-reported the exact marginal means because the grid omits a small upper tail. It now reports the model's exact marginal means `lam` and `mu`; the omitted score-grid probability remains separately disclosed.

### Model C — exact mixture expected goals

The diagonal component is a normalized truncated-Poisson distribution over the configured score-grid support. Its finite-support mean is calculated directly. Forecast expected goals now use the exact mixture identities:

- Home: `(1 - delta) * lam + delta * q_mean`
- Away: `(1 - delta) * mu + delta * q_mean`

This avoids reporting truncated score-grid moments as if they were the model's expected goals. The BP tail remains separately reported.

## 3. Added tests

Three tests were added to the existing 12-test suite:

1. Exact PMF behavior when a latent rate is zero.
2. Model B expected goals remain exact when the score grid is truncated.
3. Model C expected goals match the analytic mixture means.

The earlier REPORT_004 result of **12 passed** applies to the earlier committed version. The current branch now contains 15 tests, but the three added tests and the post-review source changes have **not yet been executed in this session**. No new pass claim is made.

## 4. Safeguards and scope

- All changes remain on `research/three-model-math`.
- The frozen champion file is not present in the branch diff against `main`; no champion edit was made.
- No production registry or official prospective ledger writes.
- No match lookup, match selection, new forecast generation, or prospective ledger.
- No new historical backtest was run.
- No model is promoted or declared superior.

## 5. Next required checkpoint

Run the full 15-test suite against this exact branch head and record the raw command/output. Fix any failures and rerun. Only after that should implementation be considered technically verified. Historical evaluation remains separate and is not part of this construction-only task.
