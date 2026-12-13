# Research Phase 3 Status

**Date:** 2026-12-13  
**Branch:** `research/draw-mathematical-alternatives`

## Completed

| Deliverable | Location |
|-------------|----------|
| Correctness review of Candidates A & B | `docs/CORRECTNESS_REVIEW.md` |
| RPS ordinal justification | `docs/RPS_ORDERING.md` |
| Hardened Candidate A (residual, margins, stability) | `candidates/bivariate_poisson.py` |
| Hardened Candidate B (negative-Q rejection, true margins) | `candidates/diagonal_inflated_bp.py` |
| Research data-adapter interface (read-only) | `data/README.md` |
| Two-track evaluation harness | `experiments/eval_harness.py` |
| Metric suite (log-loss, Brier, RPS, draw-Brier, calibration-ready) | same |
| Experiment register updated | `experiments/experiment_register.md` |

## Explicitly not completed (environment limitation)

| Item | Reason |
|------|--------|
| Concrete historical data adapter | Raw match files and champion λ caches are not present in this execution environment |
| Track 1 numerical results | Depends on the data adapter |
| Track 2 numerical results | Depends on the data adapter + independent strength estimator |
| Full paired bootstrap comparison report | Depends on the above |

The mathematical core, correctness guarantees, evaluation design and metric definitions are finished. The remaining work is data engineering that must be performed in an environment that already holds the historical files used by the champion’s previous audits.

## Constraints still respected

- Champion SHA-256 `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a` untouched.
- No writes to the prospective production ledger.
- 30-match prospective sample not used for any estimation or selection.

## Recommendation at this stage

1. Keep the champion in production.
2. Connect a read-only ResearchDataAdapter that reproduces the champion’s historical folds and λ values.
3. Run Track 1 first (isolates the effect of the joint distribution).
4. Only if Track 1 shows a clear proper-score improvement should Track 2 (full re-estimation) be prioritised.
5. Any promotion discussion still requires ≥ 300 settled prospective fixtures and human review.

*Phase 3 mathematical and design work is complete. Empirical numbers await local data.*
