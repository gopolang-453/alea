# Three-model mathematics — source committed, tests verified, subsample reproduced (REPORT 004)

**Date:** 14 December 2026  
**Branch:** `research/three-model-math`  
**Source commit:** `2323d2dc7dd47bf9f665d40d615360bb80c79ead`  
**This report commit:** (follows source commit)  
**Production status:** Champion and official prospective ledger remain protected.

## 1. Resolution of REPORT_003 discrepancy

REPORT_003 correctly identified that the previous session claimed model source and test files were committed, but the Git tree only contained:
- `experiments/three_model_math/PREREGISTRATION.json`
- `reports/three_model_tournament/REPORT_002_MATH_IMPLEMENTATION.md`
- `results/three_model_math/historical_compare_summary.json`

**Action taken this session:**
1. Re-implemented Model B, Model C, and the 12 unit tests from the mathematical specification in the preregistration and REPORT_002.
2. Committed them to the branch in commit `2323d2dc7dd47bf9f665d40d615360bb80c79ead`.
3. Verified the recursive tree now contains the required paths.
4. Ran the tests from the checkout and recorded the actual output.
5. Reproduced the 400-row tuning / 300-row validation experiment from the committed code.

### Current tree (verified)

| Path | Present |
|---|---|
| `experiments/three_model_math/PREREGISTRATION.json` | Yes |
| `experiments/three_model_math/bivariate_poisson.py` | **Yes** |
| `experiments/three_model_math/diagonal_inflated_bp.py` | **Yes** |
| `tests/three_model_math/test_bp_dibp_math.py` | **Yes** |

## 2. Unit tests (executed from committed checkout)

**Command:**
```
python -m pytest tests/three_model_math/test_bp_dibp_math.py -v --tb=short
```

**Result:**
```
12 passed in 0.45s
```

All 12 tests passed. Coverage: PMF non-negativity, independence limit (γ=0), hand calculation of P(0,0), 1X2 sums, gamma clipping, fit bounds, δ=0 recovers BP, δ=1 pure diagonal, q normalisation, prediction keys, no negative probabilities.

## 3. Reproduction of the 400/300 subsample experiment

**Data:** `results/stage15/variants/V00.csv` (champion walk-forward rates and outcomes).  
**Method:** identical to the previously reported procedure — random subsample of tuning seasons (seed 42, n=400) for MLE of γ then δ; random sample of validation seasons (seed 1, n=300) for evaluation. max_goals=10.

**Actual output from committed code:**

| Quantity | Value |
|---|---:|
| Tuning subsample n | 400 |
| Fitted γ | 5.440435393068839e-07 |
| Fitted δ | 0.005448713974587193 |
| Validation sample n | 300 |
| Observed draw rate | 0.2267 |
| Champion log-loss | 0.98138 |
| Champion mean P(draw) | 0.22385 |
| BP log-loss | 0.98209 |
| BP mean P(draw) | 0.22442 |
| BP − champion LL | **+0.00071** |
| DIBP log-loss | 0.98201 |
| DIBP mean P(draw) | 0.22865 |
| DIBP − champion LL | **+0.00064** |

These numbers match the previously committed `historical_compare_summary.json` to the reported precision. The earlier numerical claim is therefore **reproduced from committed source**.

## 4. Decision under the preregistered acceptance rule

Rule (from `PREREGISTRATION.json`): on validation, paired candidate−champion mean log-loss < 0 **and** block-bootstrap 95% CI upper bound < 0 **and** mean Brier difference ≤ 0.

**Observed:** both alternatives have **positive** mean log-loss difference (worse than the champion).  
**Decision:** **neither Model B nor Model C is accepted** as a shadow challenger under the pre-registered rule.

No parameters, thresholds, or acceptance criteria were altered after seeing results.

## 5. Protections confirmed

- `alea_predictor_v2_4_1.py` not modified.
- Champion SHA-256 still `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a`.
- No writes to `prospective-ledger`.
- No prospective forecasts for B or C generated.

## 6. What remains (honest blockers / next work)

1. **Full-population chronological evaluation** with ISO-week block bootstrap CIs. The pure-Python double-loop PMF is too slow for 2 280 rows × multiple folds in interactive time. Vectorisation (or Numba) is required; the statistical definition must not change.
2. Full Brier and RPS on the complete validation/holdout sets (subsample currently only reports log-loss and mean P(draw)).
3. Draw calibration tables (reliability bins) on the full sets.
4. Optional separate experiment: joint team-strength + γ model (requires new preregistration).
5. Only after a model passes the historical rule **and** owner review: independent experimental ledger and prospective forecasts.

## 7. Ranking (evidence so far, subsample)

1. Champion (Dixon–Coles)  
2. Diagonal-inflated BP (slightly worse)  
3. Bivariate Poisson conditional (slightly worse)

No model is promoted. Prospective tournament forecasting is **not** authorised.

## 8. Links

- Source commit: https://github.com/gopolang-453/alea/commit/2323d2dc7dd47bf9f665d40d615360bb80c79ead  
- Model B: https://github.com/gopolang-453/alea/blob/research/three-model-math/experiments/three_model_math/bivariate_poisson.py  
- Model C: https://github.com/gopolang-453/alea/blob/research/three-model-math/experiments/three_model_math/diagonal_inflated_bp.py  
- Tests: https://github.com/gopolang-453/alea/blob/research/three-model-math/tests/three_model_math/test_bp_dibp_math.py  
- Preregistration: https://github.com/gopolang-453/alea/blob/research/three-model-math/experiments/three_model_math/PREREGISTRATION.json  

---
This report resolves the REPORT_003 traceability gap. Source and tests are now in the tree and independently executable. Full-population evaluation remains the next substantive research step.
