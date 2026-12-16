# Two-model mathematical validation report

**Status:** implementation and mathematical unit tests have passed CI; predictive evaluation has not been run.

## Candidate A

Bivariate Poisson common-shock model with finite score matrix, exact infinite-support means and covariance, parameter constraints and explicit residual mass.

## Candidate B

Diagonal-inflated mixture of Candidate A and a finite-support diagonal distribution. Exact mixture means and covariance are calculated from the diagonal distribution's first and second moments.

## Corrections made during this validation

- Fixed Candidate A test expectations to use the actual `residual` output field.
- Fixed test imports to match the documented PYTHONPATH invocation.
- Corrected Candidate B's exact expected goals to include the diagonal mixture component.
- Added exact Candidate B covariance calculation.
- Added finite rate, grid-size and diagonal-weight validation.
- Added tests for the corrected mixture moments and invalid inputs.

## Test result

GitHub Actions run [49826682151](https://github.com/gopolang-453/alea/actions/runs/49826682151) completed successfully for commit `de9229a0f8b6631e1346f83f06a02dd8c03f9ae9`.

Command:

`PYTHONPATH=research/draw-mathematical-alternatives python -m pytest -q research/draw-mathematical-alternatives/tests/test_bivariate_poisson.py`

The test file contains 21 test functions. The Actions step passed. The later end-to-end data-validation workflow also reruns the same model test command.

## What this does and does not establish

Established: both probability implementations execute and pass their current mathematical regression suite, including mixture moments and probability-grid checks.

Not established: parameter estimation quality, calibration on historical matches, log-loss/Brier/RPS improvement, or superiority to the frozen Dixon–Coles champion. Those require the historical adapter and chronological evaluation, which remain separate tasks.

The frozen champion remains unchanged and its checksum is checked by CI.
