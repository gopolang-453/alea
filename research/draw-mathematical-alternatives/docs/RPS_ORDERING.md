# Ranked Probability Score — Outcome Ordering

For all research evaluation on this branch the three outcomes are ordered as:

| Index | Outcome   |
|-------|-----------|
| 0     | Home win  |
| 1     | Draw      |
| 2     | Away win  |

Cumulative probabilities are therefore:

```
C₀ = P(Home)
C₁ = P(Home) + P(Draw)
C₂ = 1
```

RPS is the mean squared difference between these cumulatives and the corresponding cumulatives of the one-hot observation vector.

This ordering is the conventional choice in football forecasting. It is **not** a claim that the categories are intrinsically ordinal for every scientific purpose; log-loss and multiclass Brier remain the primary proper scoring rules used for decision-making on this research programme.
