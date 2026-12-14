# Three-model mathematics research — progress report 001

**Date:** 14 December 2026  
**Branch:** `research/three-model-math` (created from `main`)  
**Scope:** Initial implementation investigation and handoff  
**Production status:** Frozen champion and official prospective workflow untouched.

## Executive summary

This session created an isolated research branch and inspected the actual champion implementation and repository experiment documentation. The existing champion already has a clean separation between fitted expected-goal rates and the Dixon–Coles score-probability layer. That is a useful extension point: experimental score distributions can potentially reuse the champion's pre-match expected-goal inputs while keeping the production file unchanged.

No Bivariate Poisson or Diagonal-inflated Bivariate Poisson implementation was added in this session. No model fit, historical backtest, prospective forecast, or automated test was run. This report deliberately distinguishes repository inspection from executed tests.

## 1. Branch and safeguards

- Created branch: `research/three-model-math`
- Base: `main`
- Production champion file: `alea_predictor_v2_4_1.py`
- Required champion SHA-256: `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a`
- Champion registry entry remains frozen.
- No changes were made to `main`, `prospective-ledger`, the champion source, registry, official ledger, or scheduled production workflow.

## 2. Repository findings

Inspected:
- `alea_predictor_v2_4_1.py`
- `config/model_registry.json`
- `SHA256SUMS.txt`
- `scripts/run_prospective_forecast.py`
- `stages/stage1/data_store.py`
- `requirements-dev.txt`
- `ALEA_EXPERIMENT_REGISTER.md`
- `docs/OPERATIONS.md`
- `reports/three_model_tournament/REPORT_000_SETUP.md`
- `reports/prospective_draw_monitoring/REPORT_001_FIRST_FORECAST.md`

The previous setup report's key finding is confirmed: there is no implemented full Bivariate Poisson or Diagonal-inflated Bivariate Poisson model in the repository. Stage 15–17 draw-related post-hoc adjustments are not substitutes for these generative score models and must not be relabelled as such.

## 3. Useful existing architecture

The frozen champion source has the following separable components:

- `fit_model(..., as_of_date=...)`: time-weighted, penalised maximum-likelihood team attack/defence fit with mandatory historical cutoff enforcement.
- `_lam_mu(params, home, away, allow_new_teams)`: maps fitted team strengths to expected home and away goals.
- `score_matrix(lam, mu, rho, max_goals)`: exact finite score-grid probabilities under Dixon–Coles, without renormalising away the omitted tail.
- `exact_markets(lam, mu, rho)`: full-distribution 1X2 probabilities.
- `predict(...)`: rich output including expected goals, 1X2 probabilities, score matrix and top scorelines.
- `walk_forward_backtest(...)`: chronological date-grouped evaluation with explicit fold cutoffs.

The most promising research design is to define a stable challenger interface that receives the same pre-match information and expected-goal rates as the champion, then applies its own fitted score-distribution model. Do not edit or import-and-mutate the frozen champion module. Prefer a new research module that imports only safe, shared utilities or reproduces a documented adapter.

Important: the champion's `_lam_mu` function depends on champion fitted attack/defence strengths. A challenger that simply reuses these lambdas while estimating only a dependence parameter is a conditional score-distribution experiment, not a fully independent team-strength model. The report and experiment registration must state exactly which design is used. A second experiment can fit the bivariate model's parameters jointly if the data and compute budget support it.

## 4. Mathematical specification required before coding

### Model B — Bivariate Poisson

Use independent latent variables:
- (X \sim Pois(\alpha))
- (Y \sim Pois(\beta))
- (Z \sim Pois(\gamma))

Then home goals (H=X+Z), away goals (A=Y+Z). The joint probability is:

\[
P(H=h,A=a)=e^{-(\alpha+\beta+\gamma)}
\sum_{k=0}^{\min(h,a)}
\frac{\alpha^{h-k}\beta^{a-k}\gamma^k}
{(h-k)!(a-k)!k!}.
\]

Marginal means are (E[H]=\alpha+\gamma), (E[A]=\beta+\gamma), and covariance is (\gamma\). Parameters must be constrained so all latent rates are non-negative. If the challenger is conditioned on target marginal means (\mu_H,\mu_A), enforce (0\leq\gamma\leq\min(\mu_H,\mu_A)), with \(\alpha=\mu_H-\gamma\), \(\beta=\mu_A-\gamma\).

The agent must decide and pre-register whether \(\gamma\) is a shared league parameter, season-varying, or estimated from team/match covariates. Avoid over-parameterising a limited sample. Note that the standard shared-component Bivariate Poisson only permits non-negative covariance; it is not guaranteed to improve draw forecasts.

### Model C — Diagonal-inflated Bivariate Poisson

This must be specified as an explicit, normalized generative distribution, not an arbitrary increase to the 1X2 draw probability.

A possible mixture is:

\[
P_C(h,a)=(1-\delta)P_{BP}(h,a)+\delta\,q(h)\,\mathbf{1}[h=a],
\]

where \(q(k)\) is a normalized distribution over non-negative equal scores and \(0\leq\delta\leq1\). The implementation must explain how the mixture preserves or intentionally changes the unconditional expected goals. If preserving the target marginal means, derive the component parameterization before coding; do not simply mix in a diagonal component and continue reporting the old marginal means as though unchanged.

Pre-register the diagonal distribution family, parameter constraints, estimation method, regularization, and any minimum-data rule before running comparative results.

## 5. Critical implementation and evaluation requirements

1. Keep model code in this branch under a new namespace; do not modify the frozen champion.
2. Use a single explicit forecast interface for all challengers.
3. Use identical training rows, chronological cutoffs, time-decay convention, team aliases, and fixture coverage when comparing models.
4. No random train/test split. Preserve date-grouped walk-forward folds and the same-day cutoff safeguards.
5. Calculate the full 1X2 distribution from the model's full distribution or a mathematically exact method. Score-grid truncation must be reported, not silently renormalized.
6. Unit tests must cover PMF correctness against hand calculations, non-negativity, normalization, marginal means, covariance, diagonal mixture normalization, score-matrix tail, 1X2 sums, and edge cases.
7. Evaluation must compare log-loss, Brier, RPS, most-likely-outcome accuracy, draw calibration and paired uncertainty on identical fixtures.
8. Keep historical model selection and prospective forecasting separate. No challenger forecasts are allowed until implementations and historical evaluation are complete and preregistered.
9. No prospective write to the official champion ledger. Use a dedicated append-only experimental ledger only after approval/readiness.
10. Record every experiment, including failed fits and rejected candidates, in the experiment register and reports.

## 6. Data and reproducibility blocker

The experiment register identifies the historical Stage 9 dataset as:
- `data/alea_openfootball.sqlite`
- 2,660 matches, 2019–20 through 2025–26
- fingerprint: `37afdac1f532b27ec0009e1c754957b400a380f816b4e48adc23f165cf746f9b`

The repository documentation says raw data is git-ignored. This session did not materialize or verify that SQLite file in a local runtime. The next agent must locate/recover the exact dataset and verify its fingerprint before claiming an exact reproduction. Do not substitute the current 2,809-match live training dataset or a fresh feed and call it the Stage 9 historical dataset.

## 7. Work completed vs not completed

| Item | Status |
|---|---|
| Isolated research branch created | **Done** |
| Champion and registry safeguards inspected | **Done (static inspection)** |
| Existing champion fit / rate / score-distribution interfaces inspected | **Done (static inspection)** |
| Existing tournament setup report reviewed | **Done** |
| Bivariate Poisson implementation | **Not done** |
| Diagonal-inflated implementation | **Not done** |
| Mathematical unit tests | **Not run / not yet written** |
| Historical dataset recovered and fingerprint verified | **Not done** |
| Walk-forward backtest | **Not run** |
| Experimental prospective ledger | **Not created** |
| Prospective forecasts for Models B/C | **Not generated** |

## 8. Handoff: next agent's required steps

Continue on `research/three-model-math`, not `main`.

**Step 1 — Recover exact inputs.** Find `data/alea_openfootball.sqlite` and the Stage 9 fold definitions/predictions. Verify the stated fingerprint and the 66-date correction. If unavailable, report the blocker; do not silently use a substitute.

**Step 2 — Write and preregister the mathematical design.** Specify Model B's latent-rate parameterization and Model C's diagonal mixture, marginal-mean handling, likelihood, optimizer, regularization and cutoff rules. Add a dated preregistration before looking at comparative results.

**Step 3 — Implement Model B.** Create a separate module and shared interface. Add PMF, fitting, score matrix, full-distribution 1X2, expected-goal and provenance outputs. Add deterministic mathematical tests.

**Step 4 — Implement Model C.** Implement the declared diagonal mixture with a normalized distribution and explicit mean interpretation. Add tests for all probability and moment identities.

**Step 5 — Reproduce and compare historically.** Run the exact chronological Stage 9 folds on identical fixtures, first reproducing the champion baseline, then B and C. Publish metrics and paired block-bootstrap intervals. Include failures, skipped fixtures and computational limitations.

**Step 6 — Review before prospective use.** Only after code review, test pass, reproducibility, historical report and pre-registration checks should a separate append-only prospective ledger be introduced. Do not write to the production ledger or alter the champion.

## 9. Final status

This is an initial research handoff, not a completed model implementation. The branch and architecture investigation are complete; the mathematically substantive implementation and empirical validation remain for the next agent. No model ranking is possible yet.
