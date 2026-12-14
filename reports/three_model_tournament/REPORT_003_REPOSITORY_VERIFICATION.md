# Three-model mathematics — repository verification and next-step handoff (REPORT 003)

**Date:** 14 December 2026  
**Branch:** `research/three-model-math`  
**Audited commit:** `6e9935d47b08525f767885afa91952e22e020344`  
**Production status:** Champion and official prospective ledger remain protected.

## Executive summary

The handoff supplied to this session stated that Models B and C had been implemented, 12 unit tests had passed, and a 300-row historical comparison had been run.

I independently inspected the branch's Git commit metadata, commit file list, and recursive Git tree. The repository evidence does **not** support the claim that the model source files or test file were committed.

The commit message says "implement BP + DIBP modules, tests, historical comparison", but GitHub's commit file list reports only three added files:
1. `experiments/three_model_math/PREREGISTRATION.json`
2. `reports/three_model_tournament/REPORT_002_MATH_IMPLEMENTATION.md`
3. `results/three_model_math/historical_compare_summary.json`

The recursive tree for that exact commit contains only the preregistration file under `experiments/three_model_math/`. It contains no `bivariate_poisson.py`, no `diagonal_inflated_bp.py`, and no `tests/three_model_math/test_bp_dibp_math.py`. The claimed tests therefore cannot be independently inspected or rerun from this commit.

**Important correction:** REPORT_002 describes the two model modules and 12 passing tests as completed, but those files are absent from the committed tree. Treat the reported results as unverified until the source and test files are committed and reproducibly executed. Do not build on or rely on uncommitted local files from another agent.

## 1. What was independently verified

- Branch commit exists: `6e9935d47b08525f767885afa91952e22e020344`.
- The preregistration JSON exists and defines a conditional score-distribution experiment.
- REPORT_002 exists and reports a subsample comparison.
- The summary JSON exists and reports:
  - tuning subsample: 400;
  - validation sample: 300;
  - fitted gamma: approximately 5.44e-7;
  - fitted delta: approximately 0.00545;
  - champion log-loss: 0.9814;
  - BP log-loss: 0.9821;
  - DIBP log-loss: 0.9820.
- The summary indicates neither alternative improved validation log-loss.

These numerical results are transcribed from the committed summary/report. They have **not** been independently reproduced in this session.

## 2. Repository artifact audit

| Expected artifact | Present in audited commit? |
|---|---|
| `PREREGISTRATION.json` | Yes |
| `bivariate_poisson.py` | **No** |
| `diagonal_inflated_bp.py` | **No** |
| `test_bp_dibp_math.py` | **No** |
| `REPORT_002_MATH_IMPLEMENTATION.md` | Yes |
| `historical_compare_summary.json` | Yes |

The commit reports 125 additions across three files. That does not match the report's assertion that model source and test files were added. This is a repository traceability issue that must be resolved before the next experiment.

## 3. Historical data available in the tracked tree

The audited tree contains:
- `results/stage15/variants/V00.csv` (567,000 bytes)
- `results/stage9_candidates/predictions.csv`
- `results/stage9_mle/predictions.csv`
- multiple Stage 9 reports and evaluation scripts.

The exact raw SQLite dataset `data/alea_openfootball.sqlite` is not present in the tracked recursive tree. This does not prove it is unavailable in another agent's runtime or an external artifact store. The next agent must check the actual execution environment and verify the expected dataset fingerprint before claiming exact reconstruction. The tracked V00 CSV may be sufficient for the pre-registered conditional experiment if its contents and provenance are validated.

## 4. Required next actions

1. Locate the actual source files from the previous implementation environment, if they exist. If not, implement the models on this branch.
2. Commit both source modules and the mathematical tests. The committed paths must match the paths documented in REPORT_002, or REPORT_002 must be corrected.
3. Run the tests from the committed checkout and preserve exact command, environment, test count, and output.
4. Audit the PMF implementation for normalization, truncation/tail handling, expected-goal moments, 1X2 probabilities, and diagonal-mixture semantics.
5. Reproduce the 400/300 subsample comparison from the committed code and compare its output with the committed summary. If it cannot be reproduced, mark the old summary unverified and explain why.
6. Optimize/vectorize only after a correct reference implementation is covered by tests.
7. Run the full pre-registered chronological evaluation using all eligible rows, with the same folds and paired ISO-week block bootstrap. Do not tune on validation or change the preregistered acceptance rule after seeing results.
8. Publish a new report with full-population metrics, paired confidence intervals, reproducibility details, and an explicit pass/fail decision under the preregistered rule.

## 5. Guardrails

- Do not modify `alea_predictor_v2_4_1.py`, its SHA-256, or the production registry.
- Do not write to `prospective-ledger`.
- Do not generate prospective forecasts for B or C before historical acceptance and owner review.
- Do not call uncommitted code or undocumented local results "implemented".
- Keep the conditional design distinct from any future joint team-strength model; a joint model requires a separate preregistration.
- Record every change and test in permanent reports under `reports/three_model_tournament/`.

## 6. Stop condition and owner handback

Stop after the full historical evaluation and publish the exact evidence, or stop earlier if the source/test discrepancy or data provenance cannot be resolved safely.

The owner must receive:
- exact commit SHA;
- committed model and test file links;
- actual test command/output;
- full-population evaluation metrics and paired confidence intervals;
- whether either alternative passes the preregistered acceptance rule;
- explicit remaining blockers.

No model ranking or prospective tournament readiness should be claimed until the committed code and results are independently reproducible.
