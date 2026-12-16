# Candidate B — Diagonal-inflated Bivariate Poisson report

## Model

Candidate B is the mixture (P_B(x,y)=(1-p)P_A(x,y)+pQ(x,y)), where (P_A) is Candidate A and Q is supported only on diagonal outcomes ((k,k)).

By default, for finite grid (k=0,...,G), (q_k=P_A(k,k)/\sum_{j=0}^{G}P_A(j,j)). A supplied diagonal distribution must have length (G+1), finite non-negative values and positive total mass. It is normalised before use. The inflation parameter satisfies (0≤p≤1).

## Exact moments

Let (m_Q=\sum kq_k) and (s_Q=\sum k^2q_k). Exact mixture means:

`E_B[X]=(1-p)λ_H+pm_Q`

`E_B[Y]=(1-p)λ_A+pm_Q`.

The cross-moment and covariance are:

`E_B[XY]=(1-p)(λ_H λ_A+λ_C)+ps_Q`

`Cov_B(X,Y)=E_B[XY]-E_B[X]E_B[Y]`.

The implementation now accounts for the diagonal component in both means and covariance.

## Truncation

Q is entirely supported within 0..G. Residual mass outside the grid therefore comes only from the base component, scaled by (1-p). The matrix is not renormalised; H/D/A and residual are reported separately.

## Validation

Tests cover p=0 reduction to Candidate A, p bounds, nonnegative cells, mixture normalisation, outcome consistency, exact mixture means and covariance, and rejection of non-finite diagonal weights.

Command:

`PYTHONPATH=research/draw-mathematical-alternatives python -m pytest -q research/draw-mathematical-alternatives/tests/test_bivariate_poisson.py`

The 21-test suite passed in GitHub Actions run [49826682151](https://github.com/gopolang-453/alea/actions/runs/49826682151). The end-to-end data workflow reruns the same tests.

## Limits

The default Q is a finite-grid conditional diagonal distribution. The choice of Q and p still needs training-only estimation and chronological out-of-sample evaluation. No predictive superiority is claimed.
