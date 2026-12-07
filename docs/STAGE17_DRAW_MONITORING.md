# Draw-rate monitoring (Stage 17)

Declared on 7 Dec 2026, after E17 rejected all four draw corrections.

`scripts/stage16_trial_report.py` now reports observed and expected counts for each class (home, draw, away) on the settled prospective fixtures. It also runs an exact Poisson-binomial test of the observed draw count against the champion's own P(D).

Rule:

- **Draw alarm:** raised when the two-sided p-value is below 0.01 (`DRAW_ALARM_P`).
- **What an alarm means:** a new, pre-registered experiment is required. The alarm never changes the champion, its probabilities or any ledger row automatically.
- **Data an alarm investigation may use:** historical walk-forward data for fitting, and only prospective fixtures settled after the new pre-registration for confirmation. The fixtures that raised the alarm must not be used to tune the fix.
- **Not a trigger:** draw recall and the count of draw top picks are reported but are not triggers. A calibrated model whose P(D) rarely exceeds about 0.32 almost never picks a draw as the most likely result.

Status on 7 Dec 2026 (ledger c8db9b3, n = 30): 12 draws against 7.7 expected; two-sided p = 0.12; **not raised**.
