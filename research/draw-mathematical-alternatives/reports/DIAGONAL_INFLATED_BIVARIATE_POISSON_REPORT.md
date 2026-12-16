# Candidate B — Diagonal-inflated Bivariate Poisson report

## Model

Candidate B is a mixture:

`P_B(x,y) = (1-p)P_A(x,y) + pQ(x,y)`

where `P_A` is Candidate A and `Q` is supported only on diagonal outcomes `(k,k)`.

By default, for finite grid `k=0,...,G`:

`q_k = P_A(k,k) / Σ[j=0..G] P_A(j,j)`.

A caller may supply another diagonal distribution; it must have length `G+1`, finite non-negative values and positive total mass. It is normalised before use. The inflation parameter satisfies `0 ≤ p ≤ 1`.

## Exact moments

Let `m_Q = Σ k q_k` and `s_Q = Σ k² q_k`. The exact infinite-support mixture means are:

`E_B[X] = (1-p)λ_H + pm_Q`

`E_B[Y] = (1-p)λ_A + pm_Q`.

The exact covariance is calculated from the mixture cross-moment:

`E_B[XY] = (1-p)(λ_H λ_A + λ_C) + ps_Q`

`Cov_B(X,Y) = E_B[XY] - E_B[X]E_B[Y]`.

This is important: returning the base Poisson means or covariance unchanged would be mathematically incorrect for the mixture.

## Truncation and outcomes

The diagonal component Q is entirely supported within 0..G. Therefore the residual outside the score grid is the base model's residual multiplied by `(1-p)`. The score matrix is not renormalised. H/D/A are calculated from the truncated matrix, with residual separately reported.

## Validation

Tests cover reduction to Candidate A at `p=0`, bounds on `p`, increased draw mass in a sanity case, nonnegative probabilities, mixture normalisation, outcome consistency, exact mixture expectations, covariance, and rejection of non-finite diagonal weights.

CI test command:

`PYTHONPATH=research/draw-mathematical-alternatives python -m pytest -q research/draw-mathematical-alternatives/tests/test_bivariate_poisson.py`

The 21-test suite passed in GitHub Actions run [49826682151](https://github.com/gopolang-453/alea/actions/runs/49826682151). The full data-validation workflow reruns these tests as well.

## Limitations

The default Q is a conditional diagonal distribution defined on a finite grid, not an infinite-support conditional distribution. The choice of Q and parameter p still require training-only estimation and chronological out-of-sample evaluation. No predictive superiority is claimed.
