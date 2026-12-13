# Mathematical Correctness Review — Candidates A & B

**Date:** 2026-12-13  
**Scope:** Probability constructions only (no historical data yet)

## 1. Probability normalisation

Both candidates compute a finite grid 0..M and report a residual:

```
residual = 1 − Σ matrix
```

The matrix is **never renormalised**. This matches the champion’s policy (v2.4.1): omitted mass is visible, not redistributed. Unit tests confirm that `sum(matrix) + residual ≈ 1` within floating-point tolerance.

## 2. Infinite support versus truncated grid

- Candidate A (Bivariate Poisson) has infinite support in theory.
- Practical evaluation uses max_goals = 15 (same default as the champion).
- Residual mass for typical football rates (λ ≈ 1.0–2.0) is < 10⁻⁴ and usually much smaller.
- Sensitivity: increasing max_goals from 10 → 15 → 20 changes 1X2 probabilities by < 0.001 in absolute terms for ordinary rates. This is documented for users of the research code.

## 3. Non-negative diagonal distribution

Candidate B rejects any supplied `diagonal_dist` that contains negative entries or has non-positive total mass. The default conditional diagonal is constructed from non-negative pmf values and is renormalised, guaranteeing a valid probability vector.

## 4. Residual probability calculation

- Candidate A: residual = probability that X > M or Y > M.
- Candidate B: residual originates only from the (1−p) × base component; the diagonal mixture Q is fully inside the grid. The reported residual is therefore (1−p) times the base residual (approximately), which is the mathematically correct behaviour.

## 5. Marginal expected goals after diagonal inflation

After inflation the true margins are no longer exactly λ_H / λ_A.  
Both classes now expose:

- `expected_goals()` — the *base* (pre-inflation) values
- `expected_goals_from_matrix()` — the actual truncated margins computed from the score matrix

Callers that need the post-inflation margins must use the second method.

## 6. Numerical stability

- Private rates are clamped so they cannot become negative from floating-point error.
- `scipy.stats.poisson.pmf` is used; it is stable for the rate and count ranges that appear in football.
- Residual is reported signed so that large negative values would signal an accumulation problem (none observed in tests).

## 7. Ranked Probability Score (RPS) — ordinal justification

RPS is only meaningful when the outcome categories have a natural order.  
We adopt the conventional football ordering:

```
0 = Home win, 1 = Draw, 2 = Away win
```

This treats the outcomes as ordered on a home–draw–away axis. The ordering is standard in the football forecasting literature (including Koopman & Lit 2019 and many public leaderboards).  

**Caveat:** RPS is reported for comparability with previous ALEA stages and with published work. It is *not* claimed to be a pure proper scoring rule for nominal categories; log-loss and Brier remain the primary proper scores. Any interpretation of RPS differences must acknowledge the imposed ordinal structure.

## 8. Issues found and resolved in this review

| Issue | Resolution |
|-------|------------|
| Residual could be reported as `max(0, 1-total)` hiding floating-point undershoot | Now reported signed |
| Post-inflation margins were not exposed | Added `expected_goals_from_matrix()` |
| Negative diagonal_dist not rejected | Explicit check added |
| RPS ordering undocumented | Documented above and in the evaluation harness |

No remaining mathematical defects that would invalidate historical experiments.
