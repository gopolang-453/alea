# ALEA remaining-work roadmap: mathematical verification and draw investigation

**Prepared:** 2 December 2026  
**Baseline:** frozen champion `alea-dc-v2.4.1`  
**Branch:** `docs/draw-focused-roadmap`

> These are engineering/research tasks for the ALEA workflow, not calculations the project owner should perform by hand. Do not alter the champion or historical forecasts while doing this work.

## 1. What code inspection has established

- Production ALEA already computes a separate draw probability. It does not calculate only the two win probabilities and treat the draw as a leftover.
- It estimates expected home and away goals, constructs a joint scoreline distribution, then sums home-win, draw and away-win scorelines.
- `exact_markets()` uses the Skellam distribution for the independent-Poisson goal difference and adds the Dixon–Coles corrections.
- Dixon–Coles changes only four score cells: 0-0, 0-1, 1-0 and 1-1. On the draw side, its direct adjustments are to 0-0 and 1-1. It does not directly adjust 2-2, 3-3 or higher equal-score cells.
- The four additive corrections sum to zero. The 1X2 probabilities should sum to one.
- `fit_model()` jointly estimates team attack, defence, home advantage and rho by penalised maximum likelihood. Rho is not an independently fitted draw percentage.
- The production code constrains rho so the Dixon–Coles correction factors remain positive for all known-team pairings.
- Existing tests compare exact 1X2 calculations with a wide score grid and check probability sums and invalid inputs.

**Not established:** correct equations do not prove calibrated predictions. The eight misses do not prove a draw bias. Across the 11 settled prospective matches, mean predicted draw probability was 26.1% and observed draw frequency was 27.3%; that sample is far too small for a firm conclusion. We also cannot attribute individual misses to rho, team strengths or Poisson assumptions without replaying the original pre-match inputs.

## 2. Existing stages — preserve the structure

| Stage | Scope | Current position | Remaining work |
|---|---|---|---|
| 0 | Baseline | Frozen champion exists | Preserve model and hashes |
| 1 | Data ingestion/fixtures | Implemented; kickoff metadata needs audit | Verify fixture dates and timestamps |
| 2 | Dixon–Coles engine | Implemented with tests | Independent mathematical and parity audit |
| 3 | Elo/form | Evaluated, not adopted | Retest only with new evidence |
| 4 | xG | Blocked by timestamped/licensed data | Find compliant source or leave disabled |
| 5 | Player/injury/lineup | Not integrated | Find reliable pre-match data or leave disabled |
| 6 | Context | Partial/blocking data dependency | Verify availability time and licensing |
| 7 | Ensemble | Not accepted | Require out-of-sample gain |
| 8 | Calibration | Existing evaluation; no approved draw correction | Add class-specific draw diagnostics |
| 9 | Evaluation | Walk-forward and prospective ledger exist | Expand sample and paired time-block tests |
| 10 | Registry/promotion | Controls exist | Retain human review and sample-size gates |
| 11 | Prediction service | Implemented; deployment not established | Deployment/operational tests |
| 12 | Reliability/security | Some controls exist | Repeat recovery and operational tests |
| 13 | Release acceptance | Not complete | Apply all release gates |
| **14** | **Dixon–Coles verification and draw research** | **New; not started** | **Execute this roadmap** |

## 3. Stage 14 — calculations and draw investigation

### 14.1 Protect and reproduce the baseline
- [ ] Record main commit, champion file hash, model parameters, registry and prospective-ledger snapshot.
- [ ] Confirm v2.4.1 remains unchanged.
- [ ] Export each forecast's original pre-match inputs, expected goals, rho, H/D/A probabilities, scoreline distribution, cutoff and data fingerprint where recoverable.
- [ ] Identify forecasts that cannot be replayed exactly; label them non-reproducible rather than reconstructing inputs using post-match information.
- [ ] Run experiments on a separate branch with immutable run IDs.

**Exit evidence:** baseline manifest and reproducibility report.

### 14.2 Independently verify the Dixon–Coles equations
The production joint score probability is:

`P(h,a) = tau(h,a) * Pois(h; lambda) * Pois(a; mu)`

with:
- `tau(0,0) = 1 - lambda*mu*rho`
- `tau(0,1) = 1 + lambda*rho`
- `tau(1,0) = 1 + mu*rho`
- `tau(1,1) = 1 - rho`
- `tau(h,a) = 1` for all other scorelines.

- [ ] Implement an independent reference calculation that does not import production probability functions.
- [ ] Compare all four corrected cells over a broad valid grid of lambda, mu and rho.
- [ ] Verify the four additive corrections sum to zero.
- [ ] Compare full H/D/A probabilities with a wide scoreline-grid aggregation, including tail probability.
- [ ] Verify draw probability equals the sum of every equal-scoreline probability.
- [ ] Verify H/D/A are finite, between zero and one, and sum to one.
- [ ] Verify swapping home and away swaps home/away probabilities but preserves draw probability.
- [ ] Verify score-grid mass plus omitted tail equals one.
- [ ] Test low/high expected goals, balanced and imbalanced teams, and rho boundaries.
- [ ] Compare production `alea_predictor_v2_4_1.py` with `stages/stage2/dixon_coles.py`; document or remove behavioural differences.
- [ ] Ensure tests do not merely compare two copies of the same mistaken formula.

**Exit evidence:** independent reference, test report, numerical tolerances and reviewed commit. Passing proves mathematical consistency, not predictive accuracy.

### 14.3 Audit the fitting calculation
- [ ] Independently derive the weighted log-likelihood used by `fit_model()`.
- [ ] Verify every training match contributes its observed scoreline probability and correct tau factor.
- [ ] Verify exponential time-decay weights and strict prediction cutoffs.
- [ ] Review attack identifiability and defensive-strength regularisation.
- [ ] Check optimiser convergence, gradient/parameter stability, initial-value sensitivity and boundary solutions.
- [ ] Record rho, valid interval, smallest correction factor and likelihood for every fold.
- [ ] Test rho stability across seasons and training-window sizes.
- [ ] Compare fitted rho, fixed rho and rho=0 as controlled ablations.
- [ ] Tune parameters only inside training folds; never use evaluation outcomes to select rho, xi or regularisation.

**Exit evidence:** independent likelihood calculation and fold-by-fold convergence/stability report.

### 14.4 Establish whether draws are underpredicted
- [ ] Build a chronological out-of-sample dataset of pre-match H/D/A probabilities and settled outcomes.
- [ ] Plot predicted draw probability against observed draw frequency in predeclared probability bins; show sample count and uncertainty.
- [ ] Calculate draw one-vs-rest Brier score and log loss.
- [ ] Calculate full multiclass log loss and Brier score; report RPS as supplementary.
- [ ] Compare mean predicted draw probability with observed draw frequency and confidence intervals.
- [ ] Compare against a historical draw-rate baseline and de-vigged market probabilities where timestamped odds exist.
- [ ] Split actual draws into 0-0, 1-1, 2-2, 3-3 and higher equal-score groups.
- [ ] Check low-scoring versus high-scoring draws, expected total goals, home/away expected-goal difference, league and season.
- [ ] Use chronological/ISO-week block-bootstrap intervals.
- [ ] Report subgroup sample sizes; do not draw conclusions from tiny groups.
- [ ] Use 100 observed draws as a practical diagnostic milestone, while retaining 300 paired prospective fixtures as the existing promotion minimum.

**Decision rule:** only build a draw correction if a credible, repeatable draw-calibration problem is measured. Otherwise keep the existing formulation.

### 14.5 Test candidate models separately
- [ ] D0: reproduce frozen v2.4.1 exactly as the control.
- [ ] D1: refit rho using bounded, training-only chronological folds.
- [ ] D2: test whether errors concentrate in 0-0 and 1-1, the low-score draw cells directly adjusted by Dixon–Coles.
- [ ] D3: if higher-score draws/dependence are problematic, test a bivariate-Poisson or another defensible joint-goal model.
- [ ] D4: test overdispersed/negative-binomial goal margins only if residual diagnostics reject Poisson variance.
- [ ] D5: test draw-aware 1X2 calibration using earlier out-of-sample folds only.
- [ ] D6: if 1X2 and exact-score outputs must agree, test a coherent joint-scoreline model or scoreline reweighting.
- [ ] Document assumptions, parameters, data needs, normalisation and failure cases for every candidate.
- [ ] Reject negative/non-finite probabilities, invalid correction factors or inconsistent 1X2 and scoreline outputs.
- [ ] Do not combine changes until their individual effects are measured.

**Important:** a separate 1X2 calibration layer can change H/D/A probabilities without changing exact-score probabilities. If used, label those outputs separately; do not claim the scoreline distribution was calibrated by that layer.

### 14.6 Fair evaluation and promotion
- [ ] Use expanding-window or rolling-origin chronological walk-forward evaluation.
- [ ] Keep same-date fixtures in the same evaluation block where appropriate.
- [ ] Enforce feature-availability timestamps and no-future-data cutoffs.
- [ ] Compare champion and candidate on identical fixtures, cutoffs and information sets.
- [ ] Keep an untouched final holdout.
- [ ] Use multiclass log loss and Brier score as primary metrics; draw metrics are diagnostics.
- [ ] Report accuracy only as secondary descriptive information.
- [ ] Use paired ISO-week block-bootstrap confidence intervals.
- [ ] Report by season and draw/non-draw outcomes.
- [ ] Run ablations to isolate rho, calibration and goal-dependence effects.
- [ ] Preserve code/data hashes, parameters, raw forecasts, commands and reports.
- [ ] Apply existing registry rule: at least 300 paired settled prospective fixtures and registered uncertainty criteria before a promotion recommendation.
- [ ] Require human review; never replace the champion automatically.

**Exit evidence:** reproducible comparison, sufficient sample, no leakage, improved primary metrics and no material calibration regression.

## 4. Separate Stage 1 work — fixture data integrity
- [ ] Verify actual fixture dates/times against a reliable schedule source.
- [ ] Store source, retrieval timestamp, revision and licence.
- [ ] Distinguish verified kickoff times from approximate matchweek dates.
- [ ] Handle postponed, moved, abandoned and rescheduled fixtures explicitly.
- [ ] Use stable fixture identity where available, not just home/away team names.
- [ ] Add tests for calendar-day changes and duplicate team pairings.
- [ ] Reconcile affected records without overwriting original forecasts.
- [ ] Exclude unresolved kickoff records from lead-time analysis.

## 5. Status convention and ownership

This checklist is intended for the ALEA engineering/research workflow. The project owner should only need to review genuine decisions such as data-provider selection, accepting a model change or authorising release.

Use:
- `NOT STARTED`: no work/evidence yet.
- `IN PROGRESS`: work underway, not complete.
- `BLOCKED`: named dependency prevents progress.
- `PASS`: exit evidence exists and is linked.
- `FAIL`: criterion failed; record defect.
- `NOT APPLICABLE`: reason documented.

Never tick a box merely because code exists. Tick it only after the specified test/report has run and its evidence is linked.

## 6. Immediate execution order

1. Fingerprint and protect v2.4.1 and the current ledger.
2. Fix and validate fixture timestamp provenance.
3. Independently verify Stage 2 equations and production/Stage 2 parity.
4. Audit the fitting likelihood and rho optimisation.
5. Build the chronological draw-calibration dataset and quantify uncertainty.
6. Only then implement and compare draw-model candidates.
7. Continue prospective evaluation; do not promote before the existing evidence gate.

## 7. Repository references

- Champion: `alea_predictor_v2_4_1.py`
- Independent Stage 2 engine: `stages/stage2/dixon_coles.py`
- Stage 2 tests: `tests/test_stage2_exact_markets.py`, `tests/test_stage2_parity.py`
- Prospective report: `prospective-ledger/report.md` on the prospective-ledger branch
- Existing Stage 8–10 calibration, evaluation and registry implementation.

**Release position:** Stage 14 is research work, not a claim that the current formula is defective. v2.4.1 remains the frozen control until reproducible evidence justifies a change.
