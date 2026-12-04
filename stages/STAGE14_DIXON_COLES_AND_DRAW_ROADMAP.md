# ALEA Stage 14 — Forecast failure diagnosis and model verification

**Prepared:** 2 December 2026  
**Baseline:** frozen champion `alea-dc-v2.4.1`

This stage is a general forensic investigation of the eight incorrect settled forecasts from 28 November 2026. It is not a draw-only project and does not authorise changing the champion.

The detailed task specification, evidence and agent handoff instructions are in:
[`docs/FORECAST_FAILURE_DIAGNOSIS_2026-12-02.md`](../docs/FORECAST_FAILURE_DIAGNOSIS_2026-12-02.md).

## Purpose

Determine whether forecast errors came from:
1. Incorrect, incomplete or stale input data.
2. Training cutoff, fitted parameters or likelihood mathematics.
3. Prediction-code implementation or data flow.
4. Limitations of the model's assumptions or missing information.
5. Ordinary probabilistic variation where the process was correct.

Do not assume one cause explains all eight misses.

## Existing stage map — preserve stages 0–13

| Stage | Scope | Current position | Remaining work |
|---|---|---|---|
| 0 | Baseline | Frozen champion exists | Preserve hashes and outputs |
| 1 | Data ingestion/fixtures | Implemented | Verify historical inputs, fixture identity and timestamps |
| 2 | Dixon–Coles engine | Implemented with tests | Independently verify equations and production parity |
| 3 | Elo/form | Evaluated, not adopted | Revisit only if evidence justifies it |
| 4 | xG | Blocked by timestamped/licensed data | Keep disabled until compliant data is available |
| 5 | Player/injury/lineup | Not integrated | Keep disabled until reliable pre-match data is available |
| 6 | Context | Partial/blocking dependency | Verify availability time and licensing |
| 7 | Ensemble | Not accepted | Require evidence of out-of-sample gain |
| 8 | Calibration | Existing evaluation | Diagnose only after inputs and implementation are verified |
| 9 | Evaluation | Walk-forward and prospective ledger exist | Do not launch a broad backtest during initial diagnosis |
| 10 | Registry/promotion | Controls exist | Keep human review and sample-size gates |
| 11 | Prediction service | Implemented; deployment not established | Verify service output and deployment |
| 12 | Reliability/security | Some controls exist | Retain operational checks |
| 13 | Release acceptance | Not complete | Apply release gates after repairs |
| **14** | **Forecast failure diagnosis** | **In progress** | **Exact replay, root-cause classification and minimal fixes** |

## Stage 14 checklist

### 14.1 Preserve and recover
- [ ] Freeze champion, ledger, code and data hashes.
- [ ] Recover the original code/data snapshot and fitted parameters for each failed fixture.
- [ ] Record which forecasts can be exactly replayed.
- [ ] Mark missing evidence as not reproducible; never reconstruct it from post-match information.

### 14.2 Audit data and cutoffs
- [ ] Verify fixture identity, date, home/away orientation and final score.
- [ ] Verify all training rows, duplicates, aliases, missing results and team/season mappings.
- [ ] Verify the exact pre-match information cutoff and exclude all future information.
- [ ] Distinguish structural data checks from independent factual verification.

### 14.3 Audit mathematics and fitting
- [ ] Independently verify the Dixon–Coles scoreline probabilities and four correction cells.
- [ ] Independently recompute the weighted likelihood and time-decay weights.
- [ ] Verify identifiability, regularisation, optimiser convergence and rho validity.
- [ ] Recover and compare attack, defence, home advantage, rho, lambda and mu for each replayable fixture.

### 14.4 Audit implementation
- [ ] Replay predictions using the original code version and exact inputs.
- [ ] Compare production output with an independent reference calculation.
- [ ] Verify score-matrix indexing, home/away orientation, normalisation and full-distribution H/D/A sums.
- [ ] Trace values through service, serialization and display layers.
- [ ] Add regression tests for every confirmed defect.

### 14.5 Assess model assumptions only after the above
- [ ] Inspect whether goal-distribution assumptions explain residual errors.
- [ ] Evaluate missing pre-match information only where reliable timestamped data exists.
- [ ] Propose the smallest evidence-based correction; do not add features speculatively.
- [ ] Keep each candidate isolated from the frozen champion.

### 14.6 Evaluation and release
- [ ] Initially perform targeted replay of the eight failed fixtures, not a broad backtest.
- [ ] Require targeted regression tests for confirmed fixes.
- [ ] Schedule wider chronological evaluation only after the forensic diagnosis and repair.
- [ ] Keep the existing human-reviewed promotion gates; never auto-promote.

## Exit criteria

- [ ] Every failed fixture is reproduced exactly or explicitly marked not reproducible.
- [ ] Each error is classified as data, fitting/math, implementation, model limitation, ordinary probabilistic miss or unresolved.
- [ ] Every confirmed defect has reproducible evidence and a regression test.
- [ ] Repaired calculations agree with an independent reference within declared tolerances.
- [ ] No future data leakage is found.
- [ ] Champion and ledger remain unchanged until owner review.

**Decision:** Do not tune rho, replace the model, add new features or run a broad backtest before completing the exact-replay and root-cause work. See the detailed diagnostic report for the evidence and agent instructions.
