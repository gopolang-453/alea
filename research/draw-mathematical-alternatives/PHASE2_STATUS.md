# Research Phase 2 Status — Candidates A and B

**Date:** 2026-12-13  
**Branch:** `research/draw-mathematical-alternatives`

## Delivered in this phase

| Item | Status | Location |
|------|--------|----------|
| Candidate A implementation (Bivariate Poisson) | Done | `candidates/bivariate_poisson.py` |
| Candidate B implementation (Diagonal-inflated BP) | Done | `candidates/diagonal_inflated_bp.py` |
| Mathematical derivations | Done | `docs/MATHEMATICAL_DERIVATIONS.md` |
| Automated mathematical tests | Done | `tests/test_bivariate_poisson.py` |
| Experiment register | Done (skeleton) | `experiments/experiment_register.md` |
| Evaluation harness skeleton | Done | `experiments/eval_harness_skeleton.py` |
| Walk-forward comparison vs champion | **Not yet** | Requires historical data hooks |
| Final recommendation based on scores | **Not yet** | Awaits walk-forward results |

## Mathematical guarantees verified by tests

- Probability non-negativity
- Normalisation (grid + reported tail/residual)
- Marginal expectations (Candidate A)
- Covariance = shared rate (Candidate A)
- Boundary enforcement on λ_C and p
- Zero-shared-component reduces to independent Poisson
- Zero-inflation reduces to base bivariate Poisson
- Positive shared component increases P(draw) relative to independence (sanity)
- Diagonal inflation increases draw mass (sanity)
- Consistency between score-matrix sums and reported 1X2

## What remains

1. Connect the evaluation harness to the same chronological folds and λ estimates used by the frozen champion.
2. Run full walk-forward for Candidates A and B.
3. Produce paired confidence intervals and the comparison report.
4. Record results in the experiment register and issue a recommendation based solely on statistical evidence.

## Constraints still in force

- Champion SHA-256 `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a` is untouched.
- No experimental forecasts are written to the production ledger.
- The 30-match prospective sample is not used for tuning or selection.

*Phase 2 mathematical core is complete. Empirical comparison is the next step.*
