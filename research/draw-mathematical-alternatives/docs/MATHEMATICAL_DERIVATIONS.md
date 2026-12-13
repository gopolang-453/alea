# Mathematical Derivations — Candidates A and B

## Candidate A: Bivariate Poisson (common-shock construction)

Let U_H ~ Poisson(μ_H), U_A ~ Poisson(μ_A), C ~ Poisson(λ_C) be independent.

Define

```
X = U_H + C
Y = U_A + C
```

Then

```
E[X] = μ_H + λ_C = λ_H
E[Y] = μ_A + λ_C = λ_A
Cov(X, Y) = Var(C) = λ_C
```

provided we set

```
μ_H = λ_H − λ_C
μ_A = λ_A − λ_C
```

with the feasibility constraint

```
0 ≤ λ_C ≤ min(λ_H, λ_A).
```

The joint probability mass function is obtained by summing over the latent shared component:

```
P(X=x, Y=y) = Σ_{c=0}^{min(x,y)} Pois(c; λ_C) · Pois(x−c; μ_H) · Pois(y−c; μ_A)
```

When λ_C = 0 the model collapses to the product of two independent Poisson distributions.

### Score matrix and 1X2

A finite grid 0 … M is computed by the pmf above. The residual mass

```
tail = 1 − Σ_{x=0}^M Σ_{y=0}^M P(X=x, Y=y)
```

is reported and is **not** redistributed. Home / Draw / Away probabilities are the sums of the strict lower triangle, the diagonal, and the strict upper triangle respectively.

---

## Candidate B: Diagonal-inflated Bivariate Poisson

Let P_A be the bivariate Poisson of Candidate A. Introduce a mixture weight p ∈ [0, 1] and a discrete distribution Q supported only on the diagonal { (k,k) : k = 0,1,… }.

```
P_B(x, y) = (1 − p) P_A(x, y) + p · Q(x, y)
```

where Q(x, y) = 0 whenever x ≠ y.

### Default choice of Q

The default Q is the conditional distribution of the base bivariate Poisson restricted to the diagonal and renormalised:

```
Q(k) ∝ P_A(k, k),   k = 0 … M
Σ_k Q(k) = 1
```

Alternative diagonal distributions (geometric, truncated Poisson, etc.) can be supplied; the implementation accepts an arbitrary probability vector of length M+1.

### Properties

- When p = 0 the model reduces exactly to Candidate A.
- All cell probabilities remain non-negative for p ∈ [0, 1].
- The mixture is a proper probability distribution (sums to 1) when the base distribution is fully observed; with a truncated grid a residual mass is reported honestly.
- Diagonal inflation changes the marginal expected goals; the implementation therefore exposes both the base BP expectations and the empirical margins computed from the score matrix.

---

## Relationship to Dixon–Coles

Dixon–Coles multiplies only the four cells (0,0), (0,1), (1,0), (1,1) by factors that depend on a single parameter ρ while leaving every other cell unchanged. The bivariate Poisson (and its diagonal-inflated extension) redistribute probability across the whole score matrix through the shared component (and the optional diagonal mixture). The two families are therefore not nested; empirical comparison on chronological hold-outs is required.
