# ALEA three-model draw-engine work log — Progress 001

**Date:** 14 December 2026  
**Repository:** `gopolang-453/alea`  
**Working branch:** `research/three-model-draw-engine`  
**Base:** `main`  
**Scope:** Isolated development of two alternative score-probability models; production champion remains read-only.

## Executive status

This work has started on an isolated branch created from `main`. No production code, model registry, official forecast workflow, or production prospective-ledger record has been changed.

The first repository inspection confirms the frozen champion identity and shows that the previously cited alternative-model files cannot currently be found at the cited paths. Model B and Model C must therefore be implemented or located from verified source before any forecasts are generated.

## 1. Verified production baseline

Fetched directly from `main`:

- Champion module: `alea_predictor_v2_4_1.py`
- Required SHA-256: `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a`
- `SHA256SUMS.txt` contains the same digest for the champion module.
- `config/model_registry.json` identifies `alea-dc-v2.4.1` as the champion and sets `frozen: true`.
- Champion parameters in the registry: `xi=0.0018`, `reg=1.0`.

The production module was read only. It was not edited. No attempt was made to change the champion hash, parameters, registry status, or official forecasts.

## 2. Alternative-model source verification

The following paths, previously described as existing, were requested directly from branch `research/draw-mathematical-alternatives` and returned GitHub 404 / NOT_FOUND:

- `candidates/bivariate_poisson.py`
- `candidates/diagonal_inflated_bp.py`
- `tests/test_bivariate_poisson.py`
- `docs/MATHEMATICAL_DERIVATIONS.md`
- `docs/CORRECTNESS_REVIEW.md`
- `data/README.md`
- `experiments/eval_harness.py`
- `experiments/experiment_register.md`
- `PHASE3_STATUS.md`

The existing `main` setup report `reports/three_model_tournament/REPORT_000_SETUP.md` independently records that the two full generative models were absent at the time of its inspection. It distinguishes Stage 17 post-hoc probability adjustments from actual Bivariate Poisson generative models.

**Conclusion:** no complete Model B or Model C implementation has been verified. Earlier conversational descriptions of such implementations are not sufficient evidence. This work will not claim they exist until source files and tests are fetched and inspected successfully.

## 3. Work completed in this progress step

1. Inspected the three-model setup report and first live champion forecast report on `main`.
2. Verified the frozen champion digest in `SHA256SUMS.txt`.
3. Verified the champion registry entry and frozen flag.
4. Read the champion module header without modifying it.
5. Checked the previously cited alternative-model paths on `research/draw-mathematical-alternatives`; each returned 404.
6. Created isolated branch `research/three-model-draw-engine` from `main`.
7. Prepared this work log before implementing any model code.

## 4. Test and execution record

| Check | Result |
|---|---|
| Champion digest recorded in SHA256SUMS | Passed: exact required digest present |
| Registry champion version / frozen flag | Passed: v2.4.1 / true |
| Previously cited Model B source path | Not found (404) |
| Previously cited Model C source path | Not found (404) |
| Alternative model unit tests | Not run: test file not found |
| Historical model comparison | Not run: no verified alternative implementation |
| Production workflow dispatch | Not attempted |
| Production ledger writes | None |
| Champion code changes | None |

This GitHub-connected session can inspect and commit repository files, but it has not executed the Python project or its test suite. No runtime test is claimed as passed.

## 5. Five-step implementation plan

### Step 1 — Isolate and audit (completed)
Create this branch from `main`; verify the champion freeze; inspect existing model, data, and evaluation interfaces; record discrepancies and blockers.

### Step 2 — Implement Model B: Bivariate Poisson
Implement the joint score model with an explicit, documented parameterisation (including the shared component), valid parameter constraints, stable probability calculations, and a score-matrix interface. Define how its parameters are estimated without future-data leakage. Reuse champion pre-match expected-goal inputs for a controlled first comparison where mathematically appropriate; do not silently invent a shared-component estimate.

### Step 3 — Implement Model C: Diagonal-inflated Bivariate Poisson
Define and document the diagonal-inflation mechanism and its likelihood/normalisation. Implement fitting and prediction separately from Model B. Add numerical and edge-case tests. Do not simply multiply draw probabilities by an arbitrary constant.

### Step 4 — Build a fair historical evaluation
Use identical chronological folds, fixtures, information cutoffs, and input data for champion, Model B, and Model C. Separate a controlled score-distribution comparison using champion lambdas from any later experiment that independently estimates lambdas. Evaluate log-loss, multiclass Brier, RPS, draw calibration/reliability, and most-likely-outcome accuracy. Publish raw provenance and a report; do not promote a model based on a small sample.

### Step 5 — Prospective shadow tournament and handoff
Only after both alternatives pass tests and historical gates, preregister them as shadow models and generate predictions for the same eligible fixtures before kickoff into a separate append-only experimental ledger. Never write to or alter the official champion ledger. Publish the forecast and evaluation reports. If work stops earlier, update this log with exact completed work, test output, and the next agent's remaining tasks.

## 6. Acceptance and safety rules

- Champion SHA-256 must remain `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a`.
- Do not change `alea_predictor_v2_4_1.py`, its registry entry, or its parameters.
- Do not treat Stage 17 post-hoc adjustments as either requested generative model.
- Do not fabricate historical lambdas, predictions, test results, or model rankings.
- Record every experiment and its actual test output in a committed report.
- No prospective forecast may be created after kickoff or backfilled.
- No challenger may be promoted automatically; any promotion remains subject to the existing human-review and evidence rules.

## 7. Current handoff

**Completed:** Step 1 only.  
**Current branch:** `research/three-model-draw-engine`.  
**Remaining:** Steps 2–5.  
**Current model readiness:** Champion operational; Model B and Model C not yet verified or ready.  
**No new experimental predictions have been generated.**
