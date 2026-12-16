# Two-model mathematical validation report

**Status:** implementation and mathematical unit tests have passed CI; predictive evaluation has not been run.

## Candidate A

Bivariate Poisson common-shock model with exact infinite-support means and covariance, parameter constraints, finite score matrix and explicit residual mass.

## Candidate B

Diagonal-inflated mixture of Candidate A and a finite-support diagonal distribution. Exact mixture means and covariance include the diagonal distribution's first and second moments.

## Corrections made

- Fixed Candidate A test assertions to use the actual `residual` result key.
- Fixed test imports to match the documented PYTHONPATH invocation.
- Corrected Candidate B's expected goals to include the diagonal mixture component.
- Added exact Candidate B covariance.
- Added finite-rate, score-grid and diagonal-weight validation.
- Added regression tests for the corrected mixture moments and invalid inputs.

## Test result

GitHub Actions run [49826682151](https://github.com/gopolang-453/alea/actions/runs/49826682151) completed successfully for commit `de9229a0f8b6631e1346f83f06a02dd8c03f9ae9`.

Command:

`PYTHONPATH=research/draw-mathematical-alternatives python -m pytest -q research/draw-mathematical-alternatives/tests/test_bivariate_poisson.py`

The test file contains 21 test functions. The Actions step passed. The subsequent full data-validation workflow reruns this command.

## Not established

No parameter-estimation quality, historical calibration, log-loss/Brier/RPS improvement or superiority to the frozen Dixon–Coles champion is established. Those require a validated historical adapter and chronological evaluation.

The frozen champion remains unchanged; CI checks its checksum.
