# Mathematical candidate fixes and CI verification

**Date:** 2026-12-16  
**Branch:** `research/draw-mathematical-alternatives`  
**Scope:** implementation correctness and automated verification only. No match tournament or model-performance claim is made.

## Changes made

1. Corrected Candidate B's `expected_goals()`. It now returns the exact infinite-support expectation of the implemented mixture:
   `(1-p) * base_mean + p * diagonal_mean` for each team. The diagonal component has the same mean for home and away because it is supported on (k,k).
2. Added finite-value validation and non-negative clipping (within floating-point tolerance) for a user-supplied diagonal distribution before normalisation.
3. Corrected Candidate A test assertions to use the public `residual` result key returned by `outcome_probs()`; the previous test expected a nonexistent `tail` key.
4. Corrected test imports to match the documented test invocation with `PYTHONPATH=research/draw-mathematical-alternatives`.
5. Extended GitHub Actions to run the mathematical candidate tests whenever candidate or test files change.
6. Added finite-rate and score-grid validation to Candidate A.
7. Added exact full-mixture covariance calculation to Candidate B, including the diagonal component's second moment.

## Automated verification

GitHub Actions run: [Research data validation #2](https://github.com/gopolang-453/alea/actions/runs/49826186039)

Commit tested: `b88ad40112acb87de42bcd11dea43072daebe5e8`

Run conclusion: **success**.

The workflow completed these steps successfully:
- Installed `requirements-dev.txt`.
- Ran `python -m pytest -q tests/test_fetch_openfootball.py`.
- Ran `PYTHONPATH=research/draw-mathematical-alternatives python -m pytest -q research/draw-mathematical-alternatives/tests/test_bivariate_poisson.py`.
- Ran `sha256sum -c SHA256SUMS.txt`.

The mathematical test file now contains 21 test functions (15 original plus 6 added regression/property checks). A subsequent successful workflow run tested the 21-test version, including finite-rate/grid guards and exact Candidate B covariance: [run 49826682151](https://github.com/gopolang-453/alea/actions/runs/49826682151). The parser/data-sidecar changes were committed after that model run and have their own CI run pending/completing separately.

## Still not established

- The 27 ambiguous 2025-26 score rows have not yet all been independently reconciled in a committed evidence table.
- The 2019-20 historical 66-date correction discrepancy remains open. `ALEA_DATA_PIPELINE_AUDIT.md` states the original store had 66 corrected rows and fingerprint prefix `37afdac1`; `STAGE14_ROOT_CAUSE_FINDINGS.md` describes a reconstruction, not exact replay. The current archived 2019-20 JSON yields zero corrections under the current parser. The original per-fixture correction manifest and historical source revision have not yet been located in this branch.
- The reported provisional SQLite fingerprint `434d70df29c6eceff799166046afbde7744f55953ed29d70ebf257e943bc6613` has not been independently rebuilt or validated in this GitHub execution.
- The evaluation harness is not yet connected to verified historical champion lambdas and no candidate-versus-champion tournament has been run.

## Production protection

The frozen champion checksum check passed in the same Actions run. No production model, prediction ledger or prospective forecast was changed.

## Commits

- `862670f13416dc8f04c29ffe5be8bc5928f3efd3` — correct Candidate B mixture expectations.
- `4df124195b644297c527e97971c0f506281e729c` — fix residual assertions and add mixture moment tests.
- `d655c63aa628363eb1a423fa52dd348b68efb7e3` — correct test import path.
- `b88ad40112acb87de42bcd11dea43072daebe5e8` — run model tests in CI.
- `1b1a97b023cebec04042c629818fb2b0b9598fc1` — reject non-finite rates and invalid score-grid bounds.
- `f75f8dd89a1efe79aceb0c942a5b0f732072b68c` — add exact Candidate B mixture covariance.
- `de9229a0f8b6631e1346f83f06a02dd8c03f9ae9` — extend finite-input and mixture-covariance tests.
