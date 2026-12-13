# ALEA Experimental Research Report
## Draw Probability Modelling Through Mathematical Relationships

**Date:** 2026-12-13  
**Branch:** `research/draw-mathematical-alternatives`  
**Champion (frozen):** `alea_predictor_v2_4_1.py`  
**SHA-256:** `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a`

---

## 1. Executive summary

The production champion never selected a draw as its most-likely outcome in the first 30 settled prospective fixtures, while 12 draws occurred. This is unusual (expected draws under the model’s own probabilities ≈ 7.7; two-sided Poisson-binomial p ≈ 0.12) but is **not** statistically extreme and does not, by itself, demonstrate a mathematical defect.

Historical evidence (2 280 walk-forward matches) shows the champion’s draw probabilities are well calibrated in level (mean p(D) 0.234 vs observed 0.236). Draw top-1 recall near zero is structural: a calibrated model whose p(D) rarely exceeds ~0.32 almost never makes the draw the mode.

Nevertheless, a mathematically correct Dixon–Coles implementation can still be outperformed by a different statistical model. This research programme investigates alternative mathematical relationships that may capture dependence or strength-difference effects the current architecture misses.

**No changes are made to the champion, its parameters, or the production ledger.**

---

## 2. Observed prospective sample (context only — not used for design)

| Class | Observed | Expected (sum of champion p) | Most-likely picks |
|-------|----------|------------------------------|-------------------|
| Home  | 11       | ≈ 12.8                       | 21                |
| Draw  | 12       | ≈ 7.7                        | **0**             |
| Away  | 7        | ≈ 9.5                        | 9                 |

n = 30. Mean p(draw) = 0.257. Exact draw-count test p ≈ 0.12 (Stage 17 alarm threshold = 0.01 → not raised).

The same high-draw pattern appears in the bookmaker market on the overlapping fixtures. This is treated as a high-draw stretch of the season, not as proof of a unique ALEA defect.

---

## 3. Academic literature

### 3.1 Karlis & Ntzoufras (2003)
**“Analysis of sports data by using bivariate Poisson models.”**  
*The Statistician* 52(3): 381–393.  
DOI: [10.1111/1467-9884.00366](https://doi.org/10.1111/1467-9884.00366)

- Replaces independent Poisson margins with a bivariate Poisson that introduces positive covariance through a shared Poisson component.
- Explicitly improves the predicted number of draws relative to independent Poisson.
- Extends to **diagonal-inflated** models that place extra probability mass only on the main diagonal (equal scores).
- Key result: even modest positive correlation raises P(draw) in a structured way; diagonal inflation can further correct residual under- or over-prediction of draws.

### 3.2 Koopman & Lit (2019)
**“Forecasting football match results in national league competitions using score-driven time series models.”**  
*International Journal of Forecasting* 35(2): 797–809.  
DOI: [10.1016/j.ijforecast.2018.10.011](https://doi.org/10.1016/j.ijforecast.2018.10.011)

- Dynamic (score-driven) models for (a) pairwise goal counts, (b) goal difference, or (c) direct categorical 1X2 outcomes.
- Pairwise-count dynamic model delivered the best density forecasts across six European leagues.
- Direct categorical models were competitive for betting metrics but weaker on proper scoring rules.

### 3.3 Boshnakov, Kharrat & McHale (2017)
**“A bivariate Weibull count model for forecasting association football scores.”**  
*International Journal of Forecasting* 33(2): 458–466.  
DOI: [10.1016/j.ijforecast.2016.11.006](https://doi.org/10.1016/j.ijforecast.2016.11.006)

- Replaces Poisson with a Weibull inter-arrival count process (more flexible dispersion).
- Adds a copula for dependence between the two teams’ scores.
- Reported improved calibration and positive Kelly returns relative to Poisson baselines in their tests.

### 3.4 Comparative notes
- Dixon–Coles adjusts only the four low-score cells (0-0, 0-1, 1-0, 1-1).
- Bivariate Poisson changes the entire joint distribution via a shared component.
- Both raise draw probability relative to independent Poisson, but the score-line effects differ.
- Diagonal inflation is a flexible, targeted way to address residual draw mis-calibration without forcing a global correlation structure.

---

## 4. Mathematical hypotheses

**H1 – Strength difference and total intensity**  
Let \(D = |\lambda_H - \lambda_A|\) and \(T = \lambda_H + \lambda_A\).  
Hypothesis: P(Draw) is a nonlinear function of both D and T (higher when D is small *and* T is moderate-to-low). Simple independence or linear relationships miss this interaction.

**H2 – Shared scoring process**  
Positive covariance (bivariate Poisson or copula) between the two scoring processes systematically increases mass on the diagonal beyond what Dixon–Coles τ captures.

**H3 – Diagonal inflation**  
Even after bivariate dependence, residual excess or deficit of draws can be modelled by an explicit inflation/deflation parameter on the cells where x = y.

**H4 – Direct categorical modelling**  
A multinomial or ordered model that predicts {H, D, A} directly from features (strength difference, total intensity, home advantage, rating uncertainty) may capture relationships that a generative score model does not.

**H5 – Team-strength uncertainty**  
When ratings are uncertain (few matches, newly promoted sides), the predictive outcome distribution should be more diffuse, raising P(draw) relative to a point-estimate model.

None of these hypotheses is assumed true. All must be tested on chronological hold-out data.

---

## 5. Experimental candidates (ranked by priority)

All candidates must:
- Use only pre-kick-off information.
- Share the same chronological walk-forward splits used for the champion.
- Report the full metric suite (log-loss, Brier, RPS, draw-specific Brier, calibration slope/intercept, predicted vs observed frequencies, home/away calibration, top-probability accuracy).
- Carry unique model identifiers and full mathematical documentation.
- Never write to the production ledger.

### Candidate A — Bivariate Poisson (Karlis–Ntzoufras style)  
**Priority: High**

\[
(X,Y) \sim \mathrm{BP}(\lambda_1, \lambda_2, \lambda_0)
\]

λ₁, λ₂ linked to attack/defence as in the champion; λ₀ estimated (regularised).  
Closed-form or EM estimation. Compare resulting 1X2 and score-line distribution to the champion.

### Candidate B — Diagonal-inflated bivariate Poisson  
**Priority: High**

Start from A and add a diagonal inflation parameter p:

\[
P_D(x,y) =
\begin{cases}
(1-p)\,\mathrm{BP}(x,y) & x \neq y \\
(1-p)\,\mathrm{BP}(x,x) + p\cdot\pi(x) & x = y
\end{cases}
\]

where π is a discrete distribution on the diagonal.

### Candidate C — Direct multinomial / ordered logit on strength features  
**Priority: Medium**

Features: D, T, home advantage, rating-uncertainty proxies, recent form.  
Target: {H, D, A}. Allows nonlinear interactions without generating a full score matrix.

### Candidate D — Skellam goal-difference + separate total-goals model  
**Priority: Medium**

Model X−Y and X+Y separately, then reconstruct 1X2. Tests pure difference effects.

### Candidate E — Dynamic / score-driven variants (Koopman–Lit style)  
**Priority: Lower (higher cost)**

Time-varying attack/defence driven by the score of the predictive density.

### Candidate F — Nonlinear interaction surface of D and T  
**Priority: Medium**

Keep champion marginal rates but replace Dixon–Coles τ with a flexible function of D and T (logistic or spline) fitted only on historical data.

---

## 6. Evaluation protocol

1. Chronological walk-forward only. Same season cut-offs as the champion’s historical evaluation.
2. Metrics required for every candidate:
   - Multiclass log-loss, Brier, RPS
   - Draw-specific Brier
   - Draw calibration slope and intercept
   - Predicted vs observed draw frequencies
   - Home-win and away-win calibration
   - Top-probability accuracy
3. Paired comparisons with ISO-week block bootstrap confidence intervals.
4. All calibration methods fitted on training folds only.
5. **Never** optimise against, or select models using, the 30-match prospective sample.
6. Decision rule: only candidates whose 95 % CI for (candidate − champion) log-loss lies entirely below zero *and* that preserve or improve home/away calibration become eligible for further scrutiny. Even then they remain experimental; any future promotion still requires ≥ 300 settled prospective fixtures and human review.

---

## 7. Relationship to previous Stage 17 work

Stage 17 already tested and rejected four simple draw corrections (fixed ρ, logit shift, Platt scaling, draw floor) on validation seasons. Those results stand. The present programme explores structurally different generative models and direct categorical approaches, not simple post-hoc adjustments to the existing Dixon–Coles probabilities.

---

## 8. Addressing the “zero draws predicted” observation

- A calibrated model with p(D) values that rarely exceed ~0.32 will almost never select the draw as the most-likely outcome. This is expected behaviour, not evidence of a bug.
- The champion’s historical draw level is accurate.
- The 30-match window is a high-draw stretch (market shows the same pattern).
- The correct scientific response is to test whether an alternative model can improve *proper scores and calibration* on large chronological hold-outs, not to force the model to pick more draws.

If a new candidate demonstrably improves log-loss, Brier and draw calibration on unseen seasons while remaining mathematically coherent, it becomes a legitimate experimental challenger. Until that evidence exists, the frozen champion stays in production.

---

## 9. Implementation plan on this branch

1. **Skeleton** (this commit): research report, folder structure, evaluation protocol.
2. **Next commits:** implement Candidate A and Candidate B as isolated modules that re-use the champion’s attack/defence estimation where possible.
3. Walk-forward evaluation harness that reports the full metric suite against the champion.
4. Experiment register that records every run with exact training window, parameters, metrics and random seeds.
5. Automated mathematical tests (normalisation, non-negative cells, closed-form 1X2 consistency).

No experimental code path may import into or write to the production prediction service or ledger.

---

## 10. Recommendations

1. Keep the champion frozen and continue the prospective ledger until n ≥ 300.
2. Proceed with Candidates A and B on this research branch as the highest-priority, literature-supported alternatives.
3. Rank all candidates strictly by evidence (proper scores + calibration), never by how many draws they select as most likely.
4. Any future promotion discussion requires both large historical improvement *and* the 300-fixture prospective threshold.

---

## 11. References

1. Karlis, D. & Ntzoufras, I. (2003). Analysis of sports data by using bivariate Poisson models. *The Statistician*, 52(3), 381–393. https://doi.org/10.1111/1467-9884.00366

2. Koopman, S. J. & Lit, R. (2019). Forecasting football match results in national league competitions using score-driven time series models. *International Journal of Forecasting*, 35(2), 797–809. https://doi.org/10.1016/j.ijforecast.2018.10.011

3. Boshnakov, G., Kharrat, T. & McHale, I. (2017). A bivariate Weibull count model for forecasting association football scores. *International Journal of Forecasting*, 33(2), 458–466. https://doi.org/10.1016/j.ijforecast.2016.11.006

4. Dixon, M. J. & Coles, S. G. (1997). Modelling association football scores and inefficiencies in the football betting market. *Journal of the Royal Statistical Society: Series C*, 46(2), 265–280.

---

*End of report. Champion remains untouched.*
