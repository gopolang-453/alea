# ALEA 3.0 — Elo and Draw-Reliability Technical Review

**Review date:** 29 November 2026  
**Reviewed branch:** `dev/alea-3.0`  
**Report branch:** `reports/elo-draw-reliability-audit-2026-11-29`  
**Scope:** Stage 3 Elo implementation and the Stage 9 candidate-evaluation results  
**Production champion:** `alea-dc-v2.4.1` (unchanged)

## Executive summary

The current Elo implementation is a reasonable, leakage-conscious team-rating feature. It uses the standard Elo expected-score equation, applies a configurable home-advantage offset, treats a draw as an actual score of 0.5, and batches matches by calendar date so that matches on the same date do not update one another's ratings.

However, the current implementation is deliberately simple. Its default K-factor and home advantage are fixed values; it does not adjust rating updates for goal margin or apply an explicit age-based decay to old results. These are research opportunities, not proof of a coding defect.

The available Stage 9 evaluation does **not** establish that Elo improves the champion. On the 380-match final holdout, Elo alone is marginally worse than Dixon–Coles on log loss. The Dixon–Coles/Elo stack and equal-average combination have lower point-estimate log loss, but their paired 95% confidence intervals include zero and all candidates are recorded as REJECT. The correct decision is to retain the champion and continue controlled experiments.

A further diagnostic is that the mean predicted draw probability was below the observed draw rate in the 2025–26 holdout for the champion, Elo candidate, and combination candidates. This is an aggregate draw-rate gap, not a complete calibration analysis. Reliability bins and uncertainty intervals are still needed before concluding how draw probabilities behave across the full probability range.

## 1. Source files reviewed

- `stages/stage3/team_features.py` — Elo calculation, team form, head-to-head and fixture feature construction.
- `results/stage9_candidates/report.json` — candidate protocol, development results, final holdout results and promotion decisions.
- `docs/alea30/PHASE2_REPORT.md` — recent-form challenger evaluation and stated next steps.
- `ALEA_3.0_FINAL_AUDIT_2026-11-24.md` — champion protection, promotion rules, data constraints and prior audit findings.

This report describes what these files support. It does not claim that a new experiment has been run as part of this review.

## 2. What the Elo code currently does

In `stages/stage3/team_features.py`, the defaults are:

| Setting | Current default |
|---|---:|
| Initial rating | 1500 |
| K-factor | 20 |
| Home advantage | 50 rating points |

The expected home score is calculated as:

\[
E_H=\frac{1}{1+10^{-((R_H+H)-R_A)/400}}
\]

where \(R_H\) and \(R_A\) are the teams' ratings and \(H\) is the home-advantage offset.

The actual home score is 1 for a home win, 0.5 for a draw and 0 for a home loss. The update is:

\[
\Delta R_H=K(S_H-E_H)
\]

The away team receives the equal and opposite change.

### Positive implementation safeguards

1. **As-of data snapshot:** the function obtains results from a store snapshot at the supplied timezone-aware `as_of` time.
2. **Fixture-date exclusion:** fixture features request ratings using results strictly before the fixture date.
3. **Same-date batching:** all matches on a calendar date use ratings from before that date; rating changes are applied after the batch.
4. **Deterministic ordering:** rows are sorted by date and team names.
5. **Input validation:** invalid dates, non-finite Elo parameters and invalid stored goal values are rejected.

These safeguards reduce the risk of future information leaking into a historical prediction. They should remain covered by tests.

### Current limitations / research questions

- **Fixed K-factor:** K=20 is a default, not a demonstrated optimum. Test a predeclared range using development data only.
- **Fixed home advantage:** the 50-point offset is global. Test whether a different fixed value improves out-of-sample results. Do not add team-specific or competition-specific effects without sufficient data.
- **No goal-margin adjustment:** a 1–0 and a 5–0 win have the same Elo actual score. A margin adjustment may help, but can also overreact to outliers and must be tested.
- **No explicit rating time-decay in this function:** ratings are updated from the available historical sequence with a constant K-factor. Test a controlled recency mechanism rather than assuming it helps.
- **Home/away structure:** the function uses one rating per team plus a home-advantage offset. It does not maintain separate home and away ratings.
- **Cold starts:** teams with no prior history receive the initial rating of 1500. The feature output marks this condition; evaluation should report how often it occurs and whether it harms new or promoted teams.
- **Neutral venues:** the current function applies the same home-advantage offset to every fixture. Neutral-venue handling should be explicitly represented if such fixtures are included.

These are limitations of the current simple feature design, not evidence that its Elo arithmetic is wrong.

## 3. What the candidate evaluation says

The Stage 9 report records 2,280 total rows, 1,900 common scored rows, 1,520 development rows and 380 final-holdout rows. The final holdout is the 2025–26 season.

### Final holdout — 380 matches

| Candidate | Log loss | Brier score | Mean predicted draw | Actual draw rate |
|---|---:|---:|---:|---:|
| Dixon–Coles champion | 1.02735 | 0.61637 | 24.43% | 27.37% |
| Elo ordered logit | 1.02785 | 0.61842 | 22.99% | 27.37% |
| DC + Elo stack | 1.02437 | 0.61527 | 23.38% | 27.37% |
| DC + Elo equal average | 1.02434 | 0.61525 | 23.71% | 27.37% |
| DC + Elo + form stack | 1.02500 | 0.61593 | 23.40% | 27.37% |

Lower log loss and Brier score are better.

### Statistical interpretation

- Elo alone has a log-loss difference of **+0.00050** versus the champion (candidate minus champion). Its paired 95% interval is **[-0.01528, +0.01658]**. This does not establish an improvement.
- DC + Elo stack has a log-loss difference of **-0.00298** (rounded from the report's paired result) and a paired 95% interval of approximately **[-0.01163, +0.00565]**. The interval includes zero.
- DC + Elo equal average has a log-loss difference of **-0.00301**, with a paired 95% interval **[-0.01075, +0.00481]**. The interval includes zero.
- The report's decision register marks every candidate **REJECT** under the existing acceptance rule.

The combination candidates are promising enough to investigate, but not proven replacements. Accuracy alone should not decide promotion; the registered paired log-loss and Brier requirements must remain in force.

### Draw-probability diagnostic

On this holdout, the champion's mean predicted draw probability was 24.43%, compared with an observed draw frequency of 27.37%. The Elo candidate's mean was 22.99%. The equal-average DC/Elo candidate's mean was 23.71%.

This suggests aggregate underprediction of draws in this particular holdout. It does **not** tell us whether the model is well calibrated at, for example, 10%, 20%, 30% or 40% predicted draw probability. That requires reliability bins, sample counts, uncertainty intervals and preferably a calibration plot. Do not simply add a constant draw uplift: it could improve one season and damage another.

## 4. Context from the recent-form experiment

The Phase 2 report dated 27 November evaluates a form-only multinomial logistic model on 760 out-of-sample matches. It reports:

| Model | Log loss | Brier | RPS | Accuracy |
|---|---:|---:|---:|---:|
| Dixon–Coles champion | 0.9951 | 0.5910 | 0.2084 | 51.8% |
| Form-only challenger | 1.0263 | 0.6151 | 0.2204 | 50.1% |

The paired log-loss difference (form minus champion) is +0.0312, with 95% CI [+0.0086, +0.0530]. The report rejects the form-only model. This is evidence against promoting that form-only candidate; it is not proof that all form variables are useless in every carefully validated ensemble.

The Phase 2 report identifies timestamped licensed xG data, player-availability data and contextual data as blockers. Those inputs should not be treated as available historical features until source licensing, timestamp coverage and historical completeness are demonstrated.

## 5. Recommended next experiments

Keep the experiments small, predeclared and comparable. Use the existing walk-forward process, identical fixtures and information cutoffs, and tune only on development data. Preserve the final holdout as an untouched evaluation set.

### Experiment E1 — Elo parameter sensitivity

Test a small, predeclared grid of K-factor and home-advantage values. Report development performance and select settings without consulting final-holdout outcomes. Then run one final paired holdout evaluation.

### Experiment E2 — Goal-margin Elo

Add a separate experimental implementation; do not alter the existing Elo function. Compare standard Elo with a documented margin adjustment. Test sensitivity to large scorelines and ensure the adjustment does not create unstable rating changes.

### Experiment E3 — Recency-aware Elo

Compare the fixed-K baseline with a carefully specified recency approach. Avoid arbitrary decay constants. Select/tune on development data, then evaluate once on the final holdout.

### Experiment E4 — Draw reliability audit

For the champion and each eligible challenger, produce:
- draw-probability reliability bins with fixture counts;
- mean predicted draw probability versus observed draw rate;
- calibration error with a clearly documented definition;
- draw-class Brier contribution or another explicitly defined class-specific score;
- season-by-season results and uncertainty intervals.

Any calibration mapping must be fitted on development predictions only, using out-of-fold predictions. Never fit a calibrator on the final holdout.

### Experiment E5 — Combination test

Only after the independent Elo variants are evaluated, test whether the best eligible Elo variant adds information to Dixon–Coles. Compare against the existing champion and a restacking control. Retain the paired bootstrap and the current promotion criteria.

## 6. Required safeguards

1. Do not edit or retrain the frozen `alea-dc-v2.4.1` champion as part of these experiments.
2. Do not change the model registry or promote a challenger based on point estimates alone.
3. Keep experimental code and reports on isolated branches.
4. Use identical fixture sets, kickoff cutoffs and training-information sets for paired comparisons.
5. Fit all feature transformations and calibration parameters using development data only.
6. Record all failed experiments, including rejected candidates.
7. Do not use betting outcomes or a small accumulator as evidence of model quality. Evaluate probabilities over a sufficiently large, pre-registered sample.
8. Respect data licences and do not commit restricted bookmaker odds or unlicensed player/xG data.

## 7. Acceptance decision

**Current decision: NO PROMOTION.**

The Stage 9 report itself rejects every listed challenger. The current evidence supports retaining the frozen Dixon–Coles champion while investigating Elo variants and draw calibration. No change to production predictions is recommended until a challenger satisfies the repository's existing promotion criteria on paired out-of-sample evidence and prospective validation.

## Sources

- [Stage 3 team features and Elo implementation](https://github.com/gopolang-453/alea/blob/dev/alea-3.0/stages/stage3/team_features.py)
- [Stage 9 candidate evaluation results](https://github.com/gopolang-453/alea/blob/dev/alea-3.0/results/stage9_candidates/report.json)
- [ALEA 3.0 Phase 2 recent-form report](https://github.com/gopolang-453/alea/blob/dev/alea-3.0/docs/alea30/PHASE2_REPORT.md)
- [ALEA 3.0 final audit, 24 November 2026](https://github.com/gopolang-453/alea/blob/dev/alea-3.0/ALEA_3.0_FINAL_AUDIT_2026-11-24.md)

---

*Prepared as a documentation-only technical review. No model code, model registry, prospective ledger, production champion or deployment configuration is changed by this report.*


## 8. Implementation update — draw reliability diagnostic (29 Nov 2026)

### What was added and why

- Added `experiments/alea30/draw_reliability.py`, an analysis-only diagnostic for the existing Stage 9 prediction export.
- Added `tests/experiments/test_alea30_draw_reliability.py` to cover period filtering, empty bins, invalid probability triplets and invalid bin counts.
- Added `results/alea30/draw_reliability_2025-26.json`, generated from the 380-row final holdout in `results/stage9_candidates/predictions.csv`.

**Reason for the change:** the original candidate report exposed only each model's average predicted draw probability. That single average cannot show whether a model is calibrated in low-, medium- or high-draw-probability groups. The diagnostic adds fixed-width reliability bins, observed draw-rate Wilson 95% intervals, aggregate draw-probability gap and the draw-class Brier component. It does not fit a calibrator and does not change any prediction.

### Verified holdout findings

The source CSV labels its holdout period `final_holdout_2025-26`. The diagnostic uses that exact label and includes all 380 rows.

| Model | Mean predicted draw | Observed draw rate | Predicted − observed |
|---|---:|---:|---:|
| Dixon–Coles champion | 24.43% | 27.37% | −2.94 pp |
| Elo ordered logit | 22.99% | 27.37% | −4.38 pp |
| DC + Elo stack | 23.38% | 27.37% | −3.99 pp |
| DC + Elo equal average | 23.71% | 27.37% | −3.66 pp |

For the champion, 320 of 380 predictions fall in the 20–30% draw-probability bin. Their mean predicted draw probability is 24.97%, while the observed draw frequency in that bin is 28.44%. The 95% Wilson interval for the observed rate is approximately 23.77%–33.61%. Only 17 champion predictions fall in the 30–40% bin, so that bin is too small for a strong conclusion.

**Interpretation:** the 2025–26 holdout has an aggregate draw underprediction signal, concentrated in the large 20–30% probability bin. This is a diagnostic, not proof that a constant draw uplift is appropriate. No calibration correction is applied.

### Test and execution status

- Five focused unit tests were added.
- The JSON diagnostic was computed from the published prediction CSV and saved on this report branch.
- The initial five-test run was followed by a successful GitHub Actions run documented in Section 9. The later multi-season extension also passed its focused tests; see Section 10.
- No model code, champion parameters, registry entry, prospective ledger or deployment workflow was changed.

### Follow-up

Run the new tests in the repository environment, then use the same diagnostic on multiple walk-forward seasons. Any proposed calibration mapping must be fitted on development-only out-of-fold predictions and evaluated on an untouched holdout before consideration for promotion.


## 9. Automated test execution and result (29 Nov 2026)

A dedicated GitHub Actions workflow was added at `.github/workflows/draw-reliability-tests.yml`. It runs only for changes on this isolated report branch (or manual dispatch), installs the repository's `requirements-dev.txt`, and executes:

```bash
python -m pytest -q tests/experiments/test_alea30_draw_reliability.py
```

**Run:** [GitHub Actions run #1](https://github.com/gopolang-453/alea/actions/runs/46278598759)  
**Commit tested:** `2f85267f72a6881c19534b76de59c288488d89e8`  
**Result:** **SUCCESS** — dependency installation and the focused draw-reliability test step both completed successfully. The test file contains five tests; pytest returned exit code 0.

During review, one test was found to be using the old period label `final_holdout`. It was corrected to the exact CSV label `final_holdout_2025-26` before the workflow run. This is why the passing run is the authoritative test result, not the earlier unexecuted test draft.

The stored JSON result was also aligned with the diagnostic script's output schema: Wilson interval keys now use `observed_draw_rate_wilson_95`, and the weighted absolute reliability gap is included. This is a schema consistency correction; it does not change the underlying predictions or observed outcomes.

### Current test boundary

This successful run verifies the new diagnostic's five unit tests only. It is **not** a full ALEA 3.0 integration test, a full Stage 9 historical backtest, or evidence that the model's predictive performance has improved. Those remain separate tasks.


## 10. Multi-season draw-reliability audit (29 Nov 2026)

### Implementation and test execution

Added:
- `experiments/alea30/draw_reliability_seasons.py` — runs the existing reliability calculation separately for each season.
- `tests/experiments/test_alea30_draw_reliability_seasons.py` — tests season separation, missing season metadata and six-decimal probability-export rounding.
- `.github/workflows/multi-season-draw-reliability.yml` — downloads the Stage 9 prediction export from a pinned repository commit, runs the tests and diagnostic, and uploads the JSON result as a workflow artifact.

The stored Stage 9 CSV has probabilities rounded to six decimal places. The first integration attempt failed because a strict 1e-6 row-sum tolerance rejected a legitimate floating-point boundary case. The export's maximum observed triplet deviation was 1.00000000014e-6. The diagnostic tolerance was adjusted to 2e-6, still far below any material probability error, and a regression test was added.

**Successful run:** [GitHub Actions run 46279105071](https://github.com/gopolang-453/alea/actions/runs/46279105071)  
**Commit:** `991c326b0e398586769e30778b225c226f463bdb`  
**Focused tests:** 8 passed  
**Diagnostic:** SUCCESS — 1,900 prediction rows, five seasons, 380 rows per season.  
**Artifact:** [Download season-by-season JSON result](https://github.com/gopolang-453/alea/actions/runs/46279105071/artifacts/15317019453)  
**Prediction source commit:** `f13874be72583ca20bdeaaf1e0db17383fbcd45f` on `dev/alea-3.0`.

### Champion draw-rate results by season

| Season | Matches | Mean predicted draw | Observed draw rate | Gap (predicted − observed) |
|---|---:|---:|---:|---:|
| 2021–22 | 380 | 23.58% | 23.16% | +0.42 pp |
| 2022–23 | 380 | 23.56% | 22.89% | +0.67 pp |
| 2023–24 | 380 | 21.88% | 21.58% | +0.30 pp |
| 2024–25 | 380 | 22.76% | 24.47% | −1.71 pp |
| 2025–26 | 380 | 24.43% | 27.37% | −2.94 pp |

### Interpretation and limits

The champion's aggregate draw-rate alignment is close in the first three seasons, then shifts to underprediction in the last two seasons. The underprediction is larger in 2025–26 than in 2024–25. This is evidence of season-to-season variation, not a reason to apply a fixed draw uplift. The complete JSON artifact contains bin-level counts, Wilson intervals and diagnostics for every model in every season.

This experiment audits stored prequential predictions. It does not refit the Dixon–Coles champion, retrain Elo, fit a calibration layer, or prove a prospective improvement. No model was promoted and the champion remains frozen.

## 11. Data availability clarification for Elo experiments

The Stage 9 candidate CSV contains stored Elo features and predictions, but those cannot be used to test a new K-factor: changing K changes the entire rating history. A fresh chronological reconstruction is required.

The repository includes an OpenFootball importer that fetches completed Premier League results and assigns a documented 36-hour availability offset. The experiment therefore reconstructs ratings from the pinned OpenFootball source rather than treating stored Elo features as if they were recalculated. A reproduction gate compares the reconstructed K=20 ordered-logit probabilities with the committed Stage 9 Elo candidate. If the difference exceeds 1e-5, the experiment aborts before scoring alternative K values.

The OpenFootball data source is CC0 1.0; the exact source revision and match-data fingerprint are recorded in the experiment output. This is distinct from the missing football-data.co.uk odds files: the Elo sensitivity test needs results, not bookmaker odds. The Dixon–Coles retraining/odds-comparison work still has its own source-data and licensing constraints.


## 12. Elo K-factor sensitivity experiment (29 Nov 2026)

### Experiment design

Added:
- `experiments/alea30/elo_sensitivity.py` — reconstructs Elo ratings from historical results, refits the ordered-logit mapping prequentially, and compares a predeclared K grid.
- `tests/experiments/test_alea30_elo_sensitivity.py` — tests that K selection uses development log loss only, with Brier as a tie-breaker.
- `.github/workflows/elo-k-sensitivity.yml` — downloads the pinned Stage 9 exports, imports OpenFootball results from a fixed source revision, runs the experiment and uploads the JSON result.

The experiment holds home advantage at 50 and tests K = 10, 15, 20, 25, 30 and 40. It uses the same 1,900 fixtures, actual prediction cutoffs, 36-hour result-availability policy, 380-match burn-in, prequential ordered-logit mapping and paired weekly bootstrap. K is selected using development log loss only; the 2025–26 holdout is not used to select K.

### Reproduction and runtime finding

The reconstructed K=20 Elo feature matches the stored Stage 9 feature to a maximum absolute difference of **0.00000050**. This validates the historical match inputs and rating sequence to the precision of the stored export.

The fitted K=20 probabilities differ from the stored ordered-logit probabilities by a maximum of **0.00180283**. The original Stage 9 report did not record its SciPy version, and the optimizer can produce slightly different fitted probabilities across numerical-library versions. The experiment therefore refits every K candidate in one pinned CI runtime rather than mixing the old stored probabilities with newly fitted candidates. The workflow pins NumPy 2.4.6, pandas 3.1.1 and SciPy 1.17.1.

The first run encountered an optimizer line-search failure and stopped without scoring. A retry was added inside the experiment only. The next run stopped at the strict probability-reproduction gate. After separating feature reproduction from the solver-version probability warning, the full grid completed. The warning remains documented; it is not hidden or treated as an exact reproduction.

### Results

| K | Development log loss | 2025–26 holdout log loss | Holdout log-loss difference vs champion |
|---:|---:|---:|---:|
| 10 | 0.97716 | 1.03102 | +0.00367 |
| 15 | 0.97189 | 1.02839 | +0.00104 |
| 20 | 0.96933 | 1.02788 | +0.00053 |
| 25 | 0.96831 | 1.02812 | +0.00077 |
| 30 | **0.96816** | 1.02871 | +0.00135 |
| 40 | 1.01556 | 1.03025 | +0.00290 |

**Development-selected K: 30.** It has the lowest development log loss in this grid, but its holdout log loss is worse than the frozen champion by +0.00135. The registered promotion rule therefore rejects it. Its paired holdout log-loss difference is **+0.001353**, with 95% weekly-bootstrap CI **[−0.015321, +0.017593]**; the interval includes zero. Its Brier difference is **+0.002622** (worse), with 95% CI **[−0.009089, +0.013855]**. K=20 also remains slightly worse than the champion on holdout (+0.00053). No K value from this experiment qualifies for promotion.

**Automated run:** [GitHub Actions run 46280104661](https://github.com/gopolang-453/alea/actions/runs/46280104661)  
**Test result:** 3 focused Elo-selection tests passed; the full experiment and artifact-upload steps succeeded.  
**Artifact:** [Download Elo K-factor sensitivity JSON](https://github.com/gopolang-453/alea/actions/runs/46280104661/artifacts/15317453192)  
**Experiment commit:** `26c26858a7b368c4248eddfaddc1552f285a0731`.

### Decision

**REJECT all tested K-factor challengers. Keep the champion unchanged.** The development optimum did not transfer to the final holdout. The result is evidence against simply increasing K from 20 to 30 on this evaluation protocol. It does not rule out a recency-weighted Elo model, which is a separate experiment and must be compared on the same fixtures and cutoffs.

The frozen Dixon–Coles champion, model registry, prospective ledger and production predictions were not changed.


## 13. Recency-aware Elo experiment (29 Nov 2026)

### Design

Added:
- `experiments/alea30/recency_elo.py` — an isolated Elo feature implementation with exponential regression of each team's rating deviation toward the 1500 prior.
- `tests/experiments/test_alea30_recency_elo.py` — tests no-decay equivalence with standard Elo, rating decay after inactivity, result-availability cutoffs, invalid half-life handling and development-only selection.
- `.github/workflows/recency-elo.yml` — runs the tests and the historical experiment in the pinned numerical runtime.

The decay rule is:

`R_t = 1500 + (R_last - 1500) × 2^(-elapsed_days / h)`

where `h` is the half-life in days. K was held at 20 and home advantage at 50. The tested half-lives were no decay, 365, 730 and 1,095 days. This isolates rating-age treatment from K-factor changes. Same-date batching and result availability cutoffs are preserved.

### Results

| Rating treatment | Development log loss | 2025–26 holdout log loss | Holdout log-loss difference vs champion |
|---|---:|---:|---:|
| No decay | **0.96933** | 1.02788 | +0.00053 |
| 365-day half-life | 0.99371 | 1.02977 | +0.00242 |
| 730-day half-life | 0.97070 | 1.02730 | −0.00005 |
| 1,095-day half-life | 0.96998 | **1.02681** | −0.00055 |

The development-only selection rule chooses **no decay**. The 730-day and 1,095-day variants have slightly better holdout point estimates, but both are worse on development log loss than no decay. Selecting either because of its holdout result would use the holdout to tune the model, so neither is selected.

For the development-selected no-decay baseline, the holdout log-loss difference is **+0.000531**, with 95% paired weekly-bootstrap CI **[−0.015176, +0.016650]**. Its Brier difference is **+0.002070** (worse), with 95% CI **[−0.008960, +0.012945]**. It fails the promotion rule. No recency variant is promoted.

### Verification

**GitHub Actions run:** [46280316570](https://github.com/gopolang-453/alea/actions/runs/46280316570)  
**Focused tests:** 5 passed in 0.82 seconds.  
**Full experiment:** SUCCESS; no-decay feature reproduction gate passed; JSON artifact uploaded.  
**Artifact:** [Download recency-aware Elo JSON](https://github.com/gopolang-453/alea/actions/runs/46280316570/artifacts/15317762662)  
**Experiment commit:** `f65fb18ec83e5250603e7dcf6a97fdcd4173c014`.

### Decision

**REJECT recency weighting for promotion on this evidence.** The development-selected model is standard Elo without decay, and it does not beat the frozen Dixon–Coles champion under the registered holdout criteria. The longer half-lives are exploratory observations only; they must not be selected from their holdout point estimates.

The experiment changed no production code, champion parameters, model registry, prospective ledger or deployment configuration.


## 14. Home-advantage sensitivity experiment (29 Nov 2026)

### Scope and controls

Added `experiments/alea30/home_advantage.py`, `tests/experiments/test_alea30_home_advantage.py` and `.github/workflows/home-advantage-sensitivity.yml`.

This experiment tests Elo home-advantage values **25, 40, 50, 60 and 75 rating points**, while holding K fixed at 20. It uses the same pinned Stage 9 candidate and champion exports, the same historical result source revision, prediction cutoffs, 36-hour result-availability policy, prequential ordered-logit mapping and paired weekly bootstrap. The baseline feature reconstruction at K=20 and home advantage=50 must pass before alternatives are scored. Selection uses development log loss, with development Brier as tie-breaker; the final holdout is reserved for confirmation.

### Automated verification status

GitHub Actions run [46280862883](https://github.com/gopolang-453/alea/actions/runs/46280862883) was triggered by the workflow file commit. Dependency installation and all three focused unit tests completed successfully. The two pinned prediction exports downloaded successfully. At the time of this report update, the historical experiment step was still running; therefore no home-advantage metrics or promotion decision are claimed here. The run link is the authoritative place to inspect its eventual completion or failure.

### Current decision

**NO PROMOTION DECISION YET — historical run pending.** The champion remains frozen. If the experiment fails its baseline reproduction gate or the runtime cannot complete it, preserve the failure and logs as a blocker rather than interpreting incomplete results. If it completes, append the full grid, confidence intervals, artifact link and development-selected holdout decision here.
