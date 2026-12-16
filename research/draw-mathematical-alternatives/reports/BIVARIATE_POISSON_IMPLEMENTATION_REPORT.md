# Candidate A — Bivariate Poisson implementation report

## Model

Let independent random variables be:

`U_H ~ Pois(μ_H)`, `U_A ~ Pois(μ_A)`, `C ~ Pois(λ_C)`.

Define home and away goals as `X = U_H + C` and `Y = U_A + C`, with `μ_H = λ_H - λ_C` and `μ_A = λ_A - λ_C`.

The joint PMF is:

`P(X=x,Y=y) = exp(-(μ_H+μ_A+λ_C)) × Σ[k=0..min(x,y)] μ_H^(x-k) μ_A^(y-k) λ_C^k / ((x-k)!(y-k)!k!)`.

Parameter constraints are `λ_H ≥ 0`, `λ_A ≥ 0`, and `0 ≤ λ_C ≤ min(λ_H,λ_A)`. Inputs must be finite. The score-grid maximum must be a non-negative integer.

## Properties

- `E[X] = λ_H`; `E[Y] = λ_A`.
- `Var(X) = λ_H`; `Var(Y) = λ_A`.
- `Cov(X,Y) = λ_C`.
- Setting `λ_C=0` recovers independent Poisson scores.
- Negative score arguments have probability zero.

The score matrix is calculated over 0..max_goals without renormalisation. The reported residual is `1 - matrix.sum()`, representing mass outside the finite grid. H/D/A probabilities are computed from the corresponding lower triangle, diagonal and upper triangle; residual remains separately visible.

## Validation

The mathematical test suite checks independent reduction, marginal means, covariance, parameter bounds, nonnegative cells, grid-plus-residual normalisation, and consistency of 1X2 outputs. CI invokes the model tests with:

`PYTHONPATH=research/draw-mathematical-alternatives python -m pytest -q research/draw-mathematical-alternatives/tests/test_bivariate_poisson.py`

The 21-test combined suite passed in GitHub Actions run [49826682151](https://github.com/gopolang-453/alea/actions/runs/49826682151), which ran before the subsequent parser/SQLite workflow changes. The same model code and tests are also included in the later full validation workflow.

## Limitations

This report validates the probability construction, not the statistical estimation of `λ_C` or predictive performance. No parameter fitting, chronological match tournament, or champion comparison is claimed here.
