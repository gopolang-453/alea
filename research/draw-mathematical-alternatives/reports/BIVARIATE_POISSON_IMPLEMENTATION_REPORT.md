# Candidate A — Bivariate Poisson implementation report

## Model

Let independent random variables be (U_H \sim Pois(\mu_H)), (U_A \sim Pois(\mu_A)), and (C \sim Pois(\lambda_C)). Define (X=U_H+C), (Y=U_A+C), with (mu_H=\lambda_H-\lambda_C), (mu_A=\lambda_A-\lambda_C).

The joint PMF is:

`P(X=x,Y=y) = exp(-(μ_H+μ_A+λ_C)) × Σ[k=0..min(x,y)] μ_H^(x-k) μ_A^(y-k) λ_C^k / ((x-k)!(y-k)!k!)`.

Constraints: finite `λ_H ≥ 0`, `λ_A ≥ 0`, and `0 ≤ λ_C ≤ min(λ_H,λ_A)`. `max_goals` must be a non-negative integer.

## Properties

- `E[X]=λ_H`; `E[Y]=λ_A`.
- `Var(X)=λ_H`; `Var(Y)=λ_A`.
- `Cov(X,Y)=λ_C`.
- `λ_C=0` recovers independent Poisson scores.
- Negative score arguments have probability zero.

The score matrix covers 0..max_goals and is not renormalised. Residual mass outside the finite grid is reported separately. H/D/A probabilities are computed from the lower triangle, diagonal and upper triangle.

## Validation

The combined mathematical test file checks independent reduction, marginal means, covariance, parameter bounds, finite inputs, grid bounds, nonnegative cells, grid-plus-residual normalisation and 1X2 consistency.

Command:

`PYTHONPATH=research/draw-mathematical-alternatives python -m pytest -q research/draw-mathematical-alternatives/tests/test_bivariate_poisson.py`

The 21-test suite passed in GitHub Actions run [49826682151](https://github.com/gopolang-453/alea/actions/runs/49826682151). The subsequent end-to-end data workflow reruns the same model test command.

## Limits

This validates the probability construction, not parameter estimation or predictive performance. No match tournament or champion comparison is claimed.
