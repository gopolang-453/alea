# ALEA forecast-failure diagnosis and repair plan

**Prepared:** 2 December 2026  
**Model under review:** frozen champion `alea-dc-v2.4.1`  
**Scope:** diagnose the eight incorrect settled forecasts from 28 November 2026 before changing the model.

> This is a forensic engineering report, not a broad backtest and not a proposal to make a draw-only model. The project owner should not need to calculate anything by hand. Do not change the champion, historical forecasts, or prospective ledger during diagnosis.

## 1. Executive finding

The prospective ledger currently contains 11 settled champion forecasts: 3 correct and 8 incorrect (27.27% accuracy). This is a very small sample. It is a warning that deserves investigation, but it does not identify the cause and should not be treated as a stable estimate of ALEA's true accuracy.

**No confirmed defect has yet been established in the core Dixon–Coles probability equations.** Source inspection shows that production code:
- builds a joint scoreline distribution from home and away Poisson goal rates;
- applies the standard Dixon–Coles correction to 0-0, 0-1, 1-0 and 1-1;
- calculates home, draw and away probabilities from the full distribution using Skellam probabilities plus the corresponding cell corrections;
- constrains rho to keep correction factors positive;
- uses a strict training cutoff and validates played-match rows before fitting.

This is code inspection, not a completed independent numerical execution. It is therefore too early to declare the mathematics correct in every implementation path.

**The largest immediate blocker is reproducibility.** The original 28 November run record preserves the code hash, parameter settings, training-data hash, source hashes and final H/D/A probabilities, but it does not preserve the fitted team attack/defence parameters, home advantage, fitted rho, each fixture's lambda/mu, or the full pre-match scoreline distribution. Without those values, an agent cannot yet replay each failed forecast exactly and isolate whether the error entered through the data, fitting calculation, prediction code or model assumptions.

## 2. Evidence from the eight failed fixtures

Original forecast probabilities and final results are from the prospective ledger and the 24 November 2026 run record.

| Fixture | ALEA H / D / A | Actual score | What the forecast indicates |
|---|---:|---:|---|
| Arsenal – Man City | 46.01% / 27.68% / 26.31% | 2-2 | Home was favoured, but the outcome was not high-confidence |
| Brighton – Newcastle | 50.28% / 24.02% / 25.70% | 0-1 | Home was only a narrow favourite; away win was still assigned 25.7% |
| Everton – Liverpool | 25.27% / 26.98% / 47.75% | 1-1 | Away was favoured, but draw probability was substantial |
| Fulham – Bournemouth | 37.39% / 27.96% / 34.65% | 1-2 | Near-balanced three-way forecast |
| Ipswich – Aston Villa | 23.27% / 22.79% / 53.94% | 2-2 | Away was the strongest forecast, but not a certainty |
| Man United – Brentford | 39.88% / 25.11% / 35.01% | 0-4 | Home was only a slight favourite; away had a 35.0% probability |
| Nottingham Forest – Chelsea | 36.24% / 26.73% / 37.03% | 3-2 | Essentially a three-way near-even forecast |
| Sunderland – Tottenham | 35.43% / 29.54% / 35.03% | 0-2 | Essentially a three-way near-even forecast |

The three correct fixtures were Crystal Palace–Hull (2-3), Leeds–Coventry (3-0), and Coventry–Ipswich (2-0, settled 2 December).

These results show several different failure shapes: close forecasts that went the other way, draws, and a high-scoring away win. They do not point to one single cause. Accuracy also treats a 35/33/32 forecast and a 90/5/5 forecast as equally wrong when the less likely class happens; proper probability scores and the underlying inputs must be inspected.

## 3. What the run provenance confirms — and what it does not

The original run record is `results/prospective/run_20261124T143611Z.json`.

It records:
- model v2.4.1;
- `xi = 0.0018` and `reg = 1.0`;
- 2,770 training matches;
- training-data SHA-256 `3768d90f115ce4bdd4d39155b9d128033a10dbcbcfa97dbe43b12cea1cface50`;
- code SHA `a9b812a84132965310cff0e2c9ada94581105359`;
- fixture-source SHA-256 `bb91f0ab3e8359df163bb9ec98549bfed85e200dd4c32f3bd606b5890d932dd2`;
- results-source SHA-256 `21d2b96792bd0bc8a324123ae68eaf60b981c5a016c538d086e8d8a5cbedd95a`;
- no prior-only teams among the ten forecasts;
- 50 cross-checked results and no disagreements reported by that gate.

The later 2 December ledger report contains 11 settled results and reports no recorded data-quality issues. Those are useful controls, but they are not proof that every one of the 2,770 training results was independently checked against an authoritative source. A clean structural validation report cannot prove that every historical score, date, team identity or season record is factually correct.

The original run manifest does not preserve the fitted parameter vector or fixture-level model inputs. The agents must first determine whether those can be recovered from the exact code/data snapshot and repository history. If not, mark the affected forecast as not exactly reproducible. Do not silently reconstruct missing inputs from current data or post-match information.

## 4. Diagnostic decision tree

Every failed fixture must be checked in this order. Do not start by changing rho, adding features or replacing the model.

### A. Data and fixture integrity

For each of the eight fixtures:
- [ ] Verify the exact home team, away team, competition, fixture date and final score.
- [ ] Verify that the prediction was generated before kickoff and that no post-cutoff result entered training.
- [ ] Reconstruct the exact 2,770-row training set from the recorded source hashes, or document why it cannot be reconstructed.
- [ ] Check duplicate fixtures, missing rows, conflicting scores, wrong dates, team aliases and home/away reversals.
- [ ] Check whether promoted/relegated teams, renamed teams or season transitions were mapped correctly.
- [ ] Check the latest available result at the time of prediction, not the latest result available today.
- [ ] Check whether the 50-result cross-check covered the relevant training rows; do not generalise that result to all rows.
- [ ] Confirm that all features used were genuinely available at the forecast timestamp.

**Required output:** a row-level data audit with source, original value, verified value, discrepancy and effect on the fixture's training history. If the original data snapshot is missing, report that as a reproducibility failure.

### B. Model-fit mathematics and parameters

For each replayable run:
- [ ] Recover the fitted attack, defence, home-advantage and rho parameters.
- [ ] Recover each fixture's expected home goals (lambda) and expected away goals (mu).
- [ ] Independently recompute the observed-score likelihood and the time-decay weights used in fitting.
- [ ] Check identifiability constraints, regularisation, optimiser convergence and boundary solutions.
- [ ] Verify that the fitted rho lies inside the valid interval and all four correction factors are positive for the relevant pair.
- [ ] Compare the fitted parameters and lambda/mu values with an independent reference implementation.
- [ ] Check whether one or more team parameters are extreme or unstable because of sparse or stale team history.

**Required output:** per-run and per-fixture parameter table, independent numerical comparison, optimiser status and a clear PASS/FAIL/NOT REPRODUCIBLE decision.

### C. Prediction-code implementation

- [ ] Replay the original prediction using the original code SHA and exact parameters.
- [ ] Independently calculate the scoreline probabilities from lambda, mu and rho without importing the production probability functions.
- [ ] Independently sum all home-win, draw and away-win scorelines and compare them with production H/D/A.
- [ ] Verify home/away orientation, score-matrix indexing, correction-cell indexing and probability normalisation.
- [ ] Verify that displayed/rounded probabilities match the full-precision values stored in the ledger.
- [ ] Compare production code with `stages/stage2/dixon_coles.py`; test parity over varied valid inputs, including asymmetric teams and boundary cases.
- [ ] Check whether any service, API, serialization or UI layer changes the values after the model returns them.

**Required output:** exact replay log, independent calculation, numerical tolerances and a minimal failing test for every confirmed implementation defect.

### D. Model assumptions and omitted information

Only after A–C pass:
- [ ] Inspect residuals and scoreline errors to see whether the independent-Poisson goal assumption is inadequate.
- [ ] Determine whether team strength based only on historical goals is missing meaningful information.
- [ ] Assess whether injuries, suspensions, lineups, rest, congestion, managerial changes or other context were unavailable at the prediction cutoff.
- [ ] Check whether the time-decay and regularisation settings make team strengths too slow or too reactive.
- [ ] Compare alternatives only when a specific diagnosed limitation justifies them.

**Required output:** a ranked list of evidenced model limitations, the fixtures affected, the expected mechanism and the smallest proposed correction. Do not add a feature merely because it sounds useful.

## 5. Work to do now — no broad backtest

The immediate work is a **targeted forensic replay of these eight fixtures**, not a new full-season backtest.

1. Freeze the champion and ledger; record current hashes.
2. Recover the original run's exact code, data and fitted parameters.
3. Determine which of the eight forecasts can be reproduced exactly.
4. Audit the training rows and cutoff for each replayable forecast.
5. Independently recompute the fit and prediction calculations.
6. Classify each miss as data defect, fitting/math defect, prediction-code defect, model limitation, ordinary probabilistic miss, or not reproducible.
7. Fix only confirmed defects on an isolated branch.
8. Add regression tests that fail before the fix and pass after it.
9. Produce a concise before/after diagnostic showing which defects were corrected and which forecasts are affected.

Do not run a broad backtest now. Once a confirmed fix exists, a small targeted regression check is required to prove the fix works. A broader chronological evaluation can be scheduled later, after the forensic work, before any champion promotion.

## 6. Required agent deliverables

Agents should work independently where possible, then reconcile their findings:

| Workstream | Responsibility | Deliverable |
|---|---|---|
| Data audit | Recover and validate exact historical inputs | Eight-fixture data provenance and discrepancy report |
| Mathematics audit | Independently reproduce fitting and probability equations | Formula derivation, numerical checks and parameter report |
| Code audit | Trace original code path and compare independent output | Reproduction report and regression tests |
| Model diagnosis | Explain errors remaining after data/math/code pass | Evidence-ranked model limitations and minimal fixes |
| Integration/review | Reconcile evidence without changing champion prematurely | Final root-cause matrix and proposed repair PR |

Every finding must include: evidence, file/function/line, affected fixture(s), reproducible test or calculation, severity, proposed correction and acceptance test. Separate confirmed defects from hypotheses.

## 7. Acceptance criteria

- [ ] Each of the eight failed fixtures is either exactly reproduced or explicitly marked not reproducible, with the missing evidence named.
- [ ] Data, fit, prediction implementation and model-assumption causes are assessed separately.
- [ ] Every confirmed defect has a failing-before/passing-after regression test.
- [ ] Independent H/D/A and scoreline calculations agree with the repaired implementation within declared numerical tolerance.
- [ ] No future information is used in the reconstructed training set.
- [ ] The original champion, historical predictions and prospective ledger remain unchanged until the owner reviews a documented candidate.
- [ ] No model change is accepted solely because it improves these same eight cases.

## 8. Instructions to the implementing agents

Treat this report as the task specification. Do not focus exclusively on draws. Do not start with a new model, a feature expansion or a broad backtest. First recover and replay the eight failed forecasts, then identify whether the source of error is data, fitting mathematics, prediction code or model assumptions. Do not guess missing historical inputs. Do not alter the frozen champion or rewrite the ledger. Return a root-cause matrix, reproducible evidence, regression tests for confirmed defects, and a separate proposed repair pull request.

---
**Current decision:** diagnosis is open. No confirmed core Dixon–Coles formula defect has been demonstrated from source inspection alone. The next priority is exact replay and input provenance, not parameter tweaking.


## 9. Independent audit update — historical date-weighting defect identified (4 December 2026)

**Status: confirmed defect in the original data-ingestion code; contribution to the eight misses not yet quantified.**

### Evidence

The original forecast run manifest, `results/prospective/run_20261124T143611Z.json`, records:
- run time: 24 November 2026, 14:36:11 UTC;
- code SHA: `a9b812a84132965310cff0e2c9ada94581105359`;
- training rows: 2,770;
- training-data SHA-256: `3768d90f115ce4bdd4d39155b9d128033a10dbcbcfa97dbe43b12cea1cface50`;
- champion: v2.4.1, with `xi=0.0018` and `reg=1.0`.

At that exact code revision, `scripts/fetch_openfootball.py` parsed each match's upstream `date` field directly. It did not validate the date against the season window or correct the known 2019–20 year error.

The later parser on the consolidated Stage 3.0 branch added `season_window()` and `_checked_match_date()`. The Stage 9 workflow artifact from 24 November includes the 2019–20 source manifest, which records **66 date corrections**: upstream dates from 1–26 July 2019 are corrected to 1–26 July 2020. These are the post-restart fixtures of the 2019–20 season. The correction manifest identifies match indices 314–379.

The original 14:36 run did not preserve the raw historical source-file hashes in its run manifest. The later 14:40 artifact is strong corroborating evidence for the same upstream source, but the exact byte-for-byte 14:36 source snapshot has not yet been proven identical. Therefore, the parser defect is confirmed, while its exact presence in every original training row remains subject to snapshot verification.

### Why this matters

The champion's fitting code defines time-decay weights as:

`weight = exp(-xi * days_ago)`

With `xi=0.0018`, shifting a match 365 days further into the past multiplies its weight by:

`exp(-0.0018 * 365) = 0.5184`

That is approximately **48.2% less relative weight** than the correctly dated match would receive. The affected 2019–20 matches are already among the oldest observations, so this does not by itself establish that they materially caused the eight forecast misses. The direction and size of the effect on each fitted team strength must be measured by a paired replay.

### Mathematics and prediction-code checks completed so far

- The original champion's fitting implementation explicitly uses the exponential time-decay expression above.
- The Stage 2 Dixon–Coles implementation uses the standard low-score correction for 0–0, 0–1, 1–0 and 1–1, and the exact 1X2 calculation combines Skellam probabilities with the corresponding additive corrections.
- An independent numerical check compared the exact Skellam-plus-correction 1X2 calculation against direct summation of a 31-by-31 score grid for six valid, asymmetric and symmetric parameter sets. The probabilities summed to 1 and the maximum difference was below `3.4e-16`.
- The repository also contains Stage 2 parity tests comparing its exact 1X2 calculation with the production implementation.

These checks support the core probability equations; they do **not** prove the entire fitting pipeline or each of the eight original predictions is correct. The original fixture-level fitted `lambda`, `mu`, `rho` and team parameter vectors were not preserved, so exact fixture-level replay remains outstanding.

### Current root-cause classification

| Layer | Current finding | Status |
|---|---|---|
| Historical data ingestion | 2019–20 post-restart dates were not corrected in the original parser; later code explicitly corrects 66 rows | **Confirmed parser defect; original snapshot match still to verify** |
| Time-decay fit | A one-year date error materially reduces those rows' relative weights | **Confirmed mechanism; impact on eight fixtures unquantified** |
| Dixon–Coles probability equations | Independent numerical checks agree with direct score-grid summation | **No defect found in tested cases** |
| Production prediction implementation | Existing parity tests support the exact 1X2 path; fixture-level replay unavailable | **No defect demonstrated; not fully cleared** |
| Other source/result errors | Original raw 2,770-row snapshot and row-level source evidence are not attached to the run record | **Open** |
| Model assumptions / ordinary variance | Cannot be separated from the data effect until corrected and original fits are compared | **Open** |

### Required next automated run

1. Retrieve the exact historical source snapshots and pinned Wikipedia revision 1387424026, verifying every available source hash.
2. Rebuild two training sets at the original 24 November cutoff: (a) original parser/date treatment and (b) corrected 2019–20 dates.
3. Fit the unchanged v2.4.1 champion to both sets with identical `xi`, `reg` and cutoff rules.
4. Record each of the eight fixtures' old and corrected fitted parameters, `lambda`, `mu`, `rho`, H/D/A probabilities and top scorelines.
5. Independently recompute each fixture's 1X2 distribution and compare it with production.
6. Audit all 2,770 training rows for duplicate fixtures, team aliases, home/away reversals, score discrepancies and cutoff leakage.
7. Classify the effect of the date correction separately from any remaining ordinary probabilistic misses or model limitations.

The replay must write to a new diagnostic output directory. It must not modify the frozen champion, historical forecast rows, or prospective ledger. No broad parameter search or model promotion is authorised by this finding.

**Interim conclusion:** a real historical date-ingestion defect has been identified and documented. It is the first confirmed data-layer issue found in this investigation. It is not yet proven to be the sole cause, or the decisive cause, of the eight incorrect forecasts.


## 10. Quantified effect on the 66 date-decay weights (4 December 2026)

A numerical calculation was made using the 66 corrections in the archived 2019–20 source manifest and the prospective run's latest available result date, 21 November 2026, as the decay reference. It applies the champion's recorded `xi=0.0018` formula directly.

| Quantity | Original listed dates | Corrected dates |
|---|---:|---:|
| Number of affected matches | 66 | 66 |
| Sum of their exponential weights | 0.522882209 | 1.010455215 |
| Relative weight | 51.7472% | 100% |

**Measured result:** the erroneous dates reduced the combined weight of those 66 rows by **0.487573 weight-units**, or **48.2528%** relative to the corrected dates. Each individual row's weight is multiplied by `exp(-0.0018 × 365) = 0.518404` when it is shifted one year earlier.

This is the measured effect on the *training weights*, not yet the measured effect on the eight fixture probabilities. It does not mean the eight forecasts changed by 48%, nor that 66 matches were removed. The absolute combined weight is small because these are old observations and the model's exponential decay has already made their weights small by November 2026.

### What is still needed to measure the eight forecast changes

The exact original run manifest gives the 2,770-row training hash `3768d90f115ce4bdd4d39155b9d128033a10dbcbcfa97dbe43b12cea1cface50`, but the archived run does not include the raw 2,770-row dataset or the fitted parameter vector. The available 14:40 Stage 9 artifact contains a corrected 2,660-match historical dataset manifest and historical backtest outputs, not the exact 2,770-row prospective training snapshot. The later 16:01 prospective artifact records a different training-data hash (`d5463a371bd94ef5c4c6325f49dc5f9c56bb383becc6ffef40b1e26e4cfd0986`) and therefore cannot be silently substituted for the 14:36 source snapshot.

Consequently, the paired fit (original date treatment versus corrected dates) and per-fixture H/D/A probability deltas have **not** yet been run. They must be reported as unavailable until the exact 14:36 inputs can be recovered or independently reconstructed and hash-verified. Do not attribute any of the eight misses to this issue on the basis of the weight calculation alone.

**Updated interim conclusion:** the historical date parser contains a confirmed defect, and its effect on the affected rows' decay weights is quantified. Its effect on the eight forecast probabilities—and whether it changed any predicted winner or materially affected log-loss—remains unmeasured. The root cause of the eight misses is therefore still open.


## 11. Investigation handover and next tests (4 December 2026)

### Plain-language summary

The date issue is a real data-ingestion defect: 66 matches from the 2019–20 restart were dated one year too early by the original parser. That made their time-decay weights about 48.25% lower in total than they would have been with the corrected dates. **This does not yet tell us whether the error changed any of the eight failed forecasts.** We must not conclude that the date issue was harmless—or that it caused the misses—until the paired refit is run.

If the corrected-date refit produces nearly the same probabilities for a fixture, then the date defect was probably not an important cause of that fixture's miss. We would then investigate the other possible causes below. If the probabilities move materially, we measure whether the move changes the predicted outcome, scoreline ranking, and forecast loss.

### What else could have caused the misses?

| Possible cause | Plain-language meaning | Test |
|---|---|---|
| Other data errors | A result, score, team name, home/away assignment, duplicate or missing match was wrong | Audit every training row against its source; check duplicates, aliases, scores, venue and date |
| Incomplete or stale data | The model did not have all results available before the forecast | Rebuild the exact as-of training set and compare its rows and cutoff with the run manifest |
| Fitting / optimisation issue | The model's parameter estimation failed, converged poorly, or was unstable | Refit from the same data and settings; record optimiser status, objective, parameters and repeatability |
| Prediction-code issue | Correct fitted parameters were converted into probabilities incorrectly | Independently calculate each fixture's expected goals and 1X2 probabilities; compare with production output |
| Model limitations | A goals-based model cannot know every lineup change, injury, tactical shift or random event | Compare forecasts with available pre-match information; assess calibration and performance across a larger out-of-sample sample |
| Ordinary match variance | Even a well-calibrated model will get individual matches wrong | Check whether the actual result was plausible under the forecast probabilities; evaluate aggregate log-loss and calibration, not just wins/losses |

### Required test sequence

1. **Recover or reconstruct the training data.** Preserve the exact 24 November cutoff, source versions and all 2,770 rows if recoverable. If reconstructed, record its new hash and explicitly label the experiment as reconstructed.
2. **Paired date experiment.** Fit unchanged champion v2.4.1 twice: original date treatment versus corrected 2019–20 dates. Keep all other rows, model settings, cutoff and software identical.
3. **Eight-fixture comparison.** For every failed forecast, report original and corrected expected goals (home and away), H/D/A probabilities, top scorelines, predicted outcome and probability change in percentage points.
4. **Data audit.** Check source scores, match dates, team aliases, duplicates, missing rows, home/away orientation and future-data leakage.
5. **Math and code audit.** Independently recompute probabilities from fitted parameters and compare against the production predictor; test optimiser success and reproducibility.
6. **Model evaluation.** Compare log-loss and calibration over the full available out-of-sample set. Do not tune the model against these eight misses or judge it solely by whether it guessed each winner.
7. **Decision and regression protection.** Fix only defects supported by evidence, add regression tests, and keep the frozen champion and historical ledger unchanged until the owner approves any model change.

### Reporting rule for this investigation

After each test stage, append the date, exact inputs and hashes, commands or procedure, results, interpretation, unresolved limitations and next action to this report. Never mark a test as completed unless its output has actually been produced. Keep reconstructed results separate from exact historical replays.

**Current status:** the date-weight calculation is complete; the paired eight-fixture probability comparison, full data audit, fixture-level prediction parity audit and aggregate model evaluation remain outstanding. No conclusion has yet been reached about the root cause of the eight misses.


## 12. Explicit paired-refit handover and additional fit audit (4 December 2026)

This section is a direct instruction to the next implementing agent. The original probabilities below are the **existing forecasts made with the original date treatment**. They must be preserved as the baseline. The agent must calculate the corrected-date forecasts; do not fill those cells with estimates or infer them from the weight percentages.

### 12.1 Original probabilities to preserve

| Failed fixture | Original H | Original D | Original A | Actual score | Corrected-date H | Corrected-date D | Corrected-date A |
|---|---:|---:|---:|---:|---:|---:|---:|
| Arsenal – Man City | 46.01% | 27.68% | 26.31% | 2-2 | PENDING | PENDING | PENDING |
| Brighton – Newcastle | 50.28% | 24.02% | 25.70% | 0-1 | PENDING | PENDING | PENDING |
| Everton – Liverpool | 25.27% | 26.98% | 47.75% | 1-1 | PENDING | PENDING | PENDING |
| Fulham – Bournemouth | 37.39% | 27.96% | 34.65% | 1-2 | PENDING | PENDING | PENDING |
| Ipswich – Aston Villa | 23.27% | 22.79% | 53.94% | 2-2 | PENDING | PENDING | PENDING |
| Man United – Brentford | 39.88% | 25.11% | 35.01% | 0-4 | PENDING | PENDING | PENDING |
| Nottingham Forest – Chelsea | 36.24% | 26.73% | 37.03% | 3-2 | PENDING | PENDING | PENDING |
| Sunderland – Tottenham | 35.43% | 29.54% | 35.03% | 0-2 | PENDING | PENDING | PENDING |

The original values above are the forecast outputs already recorded in the run/ledger. They are not corrected-date values. For each fixture, the agent must append:
- corrected-date H/D/A probabilities and percentage-point changes from the original;
- old and corrected lambda (home expected goals), mu (away expected goals), and fitted rho;
- old and corrected top six scorelines with probabilities;
- whether the most likely 1X2 outcome or top scoreline changed;
- the realised-outcome log-loss under each forecast and the paired difference.

If an exact original replay cannot reproduce the stored original probabilities to the declared tolerance, stop and explain the mismatch before interpreting the corrected fit. Do not compare a reconstructed baseline against an exact historical forecast without clearly labelling the difference.

### 12.2 Required paired experiment

Run the same v2.4.1 source, same 24 November 2026 cutoff, same training rows, same team-name processing, same optimiser, same initialisation, same xi=0.0018, same reg=1.0, and same prediction code twice:
1. **Original-date baseline:** reproduce the historical dates as used by the original run.
2. **Corrected-date treatment:** change only the 66 affected 2019–20 dates from July 2019 to their verified July 2020 dates.

The experiment must report the exact input hash for each dataset and state whether the original 2,770-row SHA-256 was recovered. If not, label both fits as reconstructed, provide their new hashes, and do not claim exact historical reproduction. Save all output under a new diagnostic directory. Do not alter the champion, historical predictions or prospective ledger.

### 12.3 Additional possible issue found by source inspection — decay reference date

The original fit_model() source calculates:

    days = (data.Date.max() - data.Date).dt.days
    w = exp(-xi * days)

This anchors time-decay weights to the newest date in the training data, rather than explicitly to the forecast's as_of_date cutoff. Because the regularisation penalty is added separately and is not multiplied by the same common weight factor, shifting the reference date can change the effective strength of regularisation relative to the likelihood. For a training set whose newest result is only a few days before the cutoff, the effect may be small; it must nevertheless be tested, not assumed away.

**This is an audit lead, not yet a confirmed forecast defect.** The next agent must:
- calculate the gap between latest training result and each forecast cutoff;
- compare weights defined relative to data.Date.max() with weights defined relative to the forecast cutoff;
- determine whether the difference is only a common likelihood multiplier and quantify how that multiplier changes the fitted solution when reg=1.0;
- run a controlled fit comparison with all dates and rows fixed, changing only the decay reference;
- report parameter, lambda/mu, rho and H/D/A changes for the eight fixtures;
- decide whether the intended model specification is “age since latest observed result” or “age as of prediction time,” and document the rationale before changing code.

Do not silently change the reference date as part of the 66-date correction experiment. It must be a separate one-factor experiment so the effects can be attributed correctly.

### 12.4 Further fit and data checks — investigate, do not presume defects

The original champion source also warrants these targeted checks:
1. **Optimiser robustness:** fit_model() uses one deterministic starting point and L-BFGS-B with a 600-iteration limit. Record res.message, res.nit, res.fun, gradient norm and parameter stability. Repeat from several justified starting points on a diagnostic copy to test for local minima or unstable convergence. A successful status alone is not proof of a global optimum.
2. **Regularisation sensitivity:** test whether the eight forecasts are unusually sensitive to reg=1.0, especially for teams with limited observations. This is diagnosis only; do not tune against these eight results or promote a new setting.
3. **Team identity and season history:** verify aliases and canonical names across all seasons, including promoted/relegated teams and historical naming changes. Confirm no two distinct clubs are merged and no one club is split into multiple parameter identities.
4. **Source completeness and result accuracy:** reconcile every training row with the pinned upstream source version; check missing, duplicated, postponed, abandoned, rescheduled and corrected-score fixtures. The parser's availability/score-status rules must be checked against the actual upstream schema and the original snapshot.
5. **Forecast-time integrity:** independently verify that the training cutoff and data-availability assumptions match the actual time each forecast was generated. A match date alone may not prove that its result was known by the forecast timestamp.
6. **Likelihood implementation:** independently recompute the weighted log-likelihood, Dixon–Coles tau terms, regularisation term and gradients for selected parameter vectors; compare analytic/numerical gradients and the optimiser objective.
7. **Probability reporting:** compare full-precision market probabilities with rounded ledger values, ensure H/D/A sum to 100% before display rounding, and verify top-scoreline ordering from the untruncated score grid. The 1X2 probabilities are computed over the full distribution; the displayed score grid is truncated at 15 goals and reports omitted tail mass separately.
8. **Model calibration and baseline:** after forensic reproduction, evaluate chronological out-of-sample log-loss, Brier score, RPS and calibration against simple league/home-advantage and market baselines on the same fixtures. Do not draw conclusions from the eight misses alone.

### 12.5 Required final root-cause matrix

The next report update must classify each candidate separately as **CONFIRMED DEFECT**, **NO DEFECT FOUND IN TESTED SCOPE**, **PLAUSIBLE BUT UNPROVEN**, or **NOT REPRODUCIBLE**. At minimum include:
- 66 historical date corrections;
- decay reference-date choice;
- other historical data errors / source completeness;
- team aliases and season transitions;
- cutoff / result-availability leakage;
- optimiser convergence / starting-point sensitivity;
- regularisation behaviour;
- weighted likelihood and Dixon–Coles implementation;
- prediction and probability reporting;
- model assumptions and ordinary match variance.

For every confirmed defect, give the evidence, affected rows/fixtures, measured probability or score impact, minimal code correction and a regression test. For every unproven lead, give the exact test needed. The date defect must not be declared the sole cause unless the paired experiment and the other audits support that conclusion.

**Owner instruction:** the task is to diagnose and document, not to change the frozen champion automatically. Correct the historical date handling in an isolated diagnostic branch only after preserving the original baseline. Make any production/champion change a separate proposal for owner review.


## 13. Additional source-code inspection — other leads (4 December 2026)

This section records findings from direct inspection of the frozen `main`-branch source `alea_predictor_v2_4_1.py`. It does not change that file.

| Finding | Evidence in source | Classification | Next test |
|---|---|---|---|
| Time-decay reference is the newest training-result date, not the forecast cutoff | `fit_model()` computes `days = (data.Date.max() - data.Date).dt.days`, then `exp(-xi * days)` | **Confirmed implementation choice; possible specification/regularisation issue, not yet a proven bug** | Refit with identical rows and settings while changing only the reference date to the forecast cutoff; compare the common weight scale, effective penalty, parameters and eight forecasts |
| Optimiser uses one starting point | `fit_model()` constructs one `x0` (zero team strengths, home advantage 0.25, rho start −0.10) and calls L-BFGS-B once, with maxiter 600 | **Confirmed robustness gap; forecast impact unknown** | Repeat diagnostic fits from several justified starts; record objective, iterations, convergence message, gradient norm and parameter spread |
| Optimiser acceptance checks success/finite values, but does not record gradient norm or parameter stability | The acceptance gate checks `res.success`, finite `res.x` and finite objective; fitted metadata does not retain optimiser diagnostics | **Confirmed observability gap; not proof of a bad fit** | Add diagnostic-only logging and compare independent numerical gradients and repeat-start solutions |
| Python warnings are globally suppressed | Module-level `warnings.filterwarnings("ignore")` | **Confirmed diagnostic risk** | Run tests and representative fits with warnings enabled; identify whether numerical, optimiser or data-conversion warnings are being hidden |
| Unregularised fitting can be unbounded for teams with zero goals scored/conceded | The frozen function accepts finite `reg=0`; the existing development audit documents three extreme historical probabilities from this case | **Known defect when `reg=0`; not implicated by the recorded eight-forecast run, which used `reg=1.0`** | Keep the champion's recorded `reg=1.0`; test the guard in the isolated development implementation |
| Team alias coverage differs between champion and development code | The prior audit records `Man United` was added as an alias only in the development copy | **Known consistency issue; impact on the eight fixtures not yet shown** | Audit every distinct raw team spelling across all 2,770 rows and compare canonical mappings without merging distinct clubs |
| Football API integration remains a placeholder | The prior full audit records the API function raises `NotImplementedError`; the current automated data path uses OpenFootball/Wikipedia | **Known unimplemented feature, not a cause of historical model misses unless that API path was used** | Confirm the 28 November run's actual source path; do not treat this as a forecast defect if it was not used |

### Interpretation and order of work

The decay-reference issue is the most important new mathematical lead because the regularisation penalty is added separately from the weighted likelihood. Changing the common scale of all match weights can therefore change the likelihood-to-penalty balance, even if relative match weights are unchanged. It must be isolated from the 66-date experiment; do not combine the two changes.

The single-start optimiser and suppressed warnings are robustness/diagnostic weaknesses. They should be tested, but neither should be labelled the cause of the eight misses without fixture-level evidence.

The existing original H/D/A probabilities and actual scores are already recorded in Section 2 above. The paired corrected-date probability set should be added as a separate table by the next agent, with per-fixture deltas; do not overwrite the original values.

**Current conclusion:** there is no newly confirmed Dixon–Coles equation defect from this source inspection. There are specific additional tests to run—especially decay-reference sensitivity, optimiser stability, and full team-name/data provenance. The 66-date correction remains a confirmed ingestion defect whose effect on the eight forecasts is not yet measured.


## 14. Broader frozen-code audit — additional actionable red flags (4 December 2026)

Scope: direct read of `main/alea_predictor_v2_4_1.py`, cross-checked against `docs/MODEL.md`, `FULL_AUDIT.md` and `DEV_REPORT.md`. This is a read-only audit. No model, tests, ledger or historical predictions were changed.

### Findings for the next engineering agent

| Priority | Finding | Direct evidence | Why it matters | Required action |
|---|---|---|---|---|
| **High** | The default walk-forward backtest's tuner still offers `reg=0.0` | `tune_params()` defaults to `reg_candidates=[0.0, 1.0, 3.0, 8.0]`; `walk_forward_backtest()` defaults to `tune_each_fold=True` and invokes that tuner | The project's own `FULL_AUDIT.md` and `DEV_REPORT.md` identify `reg=0` as capable of an unbounded Poisson fit for zero-scoring/conceding teams, producing extreme probabilities. Candidate failures are skipped, but a numerically successful pathological fit may still be selected. This is a backtest/tuning-path risk; it does **not** mean the scheduled champion's fixed `reg=1.0` was zero | Remove zero from the default tuning candidates in a separate candidate branch, or explicitly prove it is safe with boundedness/strength checks. Re-run the affected backtests and record how often zero was selected and its per-fold parameter extremes |
| **High** | The bootstrap implementation contradicts the documented uncertainty method | `paired_bootstrap_ci()` draws `n` individual match indices independently with `rng.integers(0,n,size=(n_boot,n))`; `docs/MODEL.md` says ISO calendar weeks are resampled as blocks | Matches within a week are not independent. IID match resampling can understate uncertainty and make model-vs-market intervals too narrow. The reported interval claims therefore need verification | Implement a paired ISO-week cluster/block bootstrap: sample week IDs with replacement and include all paired match differences from each sampled week. Preserve pairing between model and market. Add a test where within-week outcomes are correlated and verify the block interval differs from IID |
| **Medium** | The regularisation scale changes with the arbitrary time-weight origin | `fit_model()` uses `days=(data.Date.max()-data.Date).dt.days`, `w=exp(-xi*days)`, and adds the ridge penalty separately as `+ reg * (...)` | Moving the reference date scales all likelihood weights but leaves the penalty unchanged. That changes the effective likelihood-to-penalty ratio, not just relative recency weights. This is distinct from the 66 erroneous dates and deserves an isolated paired test | Compare current weights with weights referenced to the prediction cutoff and with weights normalised (e.g. mean weight 1); keep identical rows, xi and reg. Report parameter and forecast deltas. Do not choose a convention based on the eight results |
| **Medium** | The code globally suppresses Python warnings | Module import executes `warnings.filterwarnings("ignore")` | Numerical, optimisation and data-conversion warnings can be hidden for the entire host process, not just ALEA | Remove global suppression; scope any unavoidable filtering narrowly. Run full suite and diagnostic fits with warnings treated as errors where practical |
| **Medium** | The odds-time alignment is partly an assumed schedule, not verified observation timestamps | `odds_information_date()` infers early-odds dates from weekday rules; `aligned_market_backtest()` documents this as an assumption | A market comparison can leak information if the inferred odds date is later than the true collection time, or be overly conservative if earlier. The source file's clock alone does not prove collection time or timezone | Obtain source collection metadata or independently verify Football-Data's actual publication schedule. Re-run market comparison over conservative alternative information dates and label the assumption |
| **Low / clarity** | Legacy validation function is weaker than the strict loader gate | `validate_data()` only reports a short list of basic problems and returns warnings; strict rejection is in `clean_matches()` / `assert_training_data_valid()` | A caller using the legacy helper alone could mistakenly believe data is validated | Mark it deprecated or route all public entry points through the strict gate; test that no fitting path relies on the legacy helper alone |

### Important distinctions

- The `reg=0` issue is a real risk in the default **backtest/tuning path**. It is not evidence that the frozen champion's scheduled fixed-`reg=1.0` forecasts were fitted with zero regularisation.
- The bootstrap mismatch undermines confidence-interval claims until corrected/recomputed; it does not by itself show that point forecasts are wrong.
- The decay-origin finding is a mathematical design issue to test, not a demonstrated root cause of the eight misses.
- The global warning filter and odds timestamp assumption are engineering/research reliability concerns, not proven causes of any particular failed fixture.

### Recommended handoff order

1. Fix or guard the `reg=0` tuner candidate and reproduce the tuning/backtest runs.
2. Correct the documented-vs-implemented bootstrap method and recompute market comparison intervals.
3. Run the isolated decay-origin/normalisation experiment.
4. Remove global warning suppression and run tests with diagnostics visible.
5. Verify odds observation timestamps or quantify sensitivity to the assumed schedule.
6. Add regression tests for each confirmed issue before any candidate can be considered for promotion.

**Audit conclusion:** this inspection found two high-priority, source-verifiable issues in the research/backtest machinery (zero-regularisation candidate exposure and IID-vs-block bootstrap mismatch), plus several medium-priority reliability risks. It did not establish that any of these caused the eight November forecast misses. The frozen champion and historical records remain unchanged.


## 15. Explicit engineering-agent handoff — problems to address (4 December 2026)

This section consolidates the actionable work requested for the next engineering agents. Treat it as an issue list and test plan, not permission to change the champion. Work on isolated branches. Do not overwrite the original forecasts, frozen champion, or ledger. Every proposed fix must include a reproducible test and before/after evidence.

### Problem register and required work

| ID | Problem / red flag | Status of evidence | Required work and acceptance evidence |
|---|---|---|---|
| ALEA-A01 | Historical training-date corruption affecting 66 rows | Confirmed ingestion/data defect; impact on the eight failed forecasts remains unmeasured | Rebuild a clean snapshot; produce a row-level correction audit; compare original and corrected-date fits on identical fixtures, model settings and cutoff rules. Add a separate table with old probability, corrected probability, per-class delta and actual result. Never replace the original probabilities |
| ALEA-A02 | Default hyperparameter tuning permits `reg=0.0` | Confirmed code path: default `tune_params()` candidates include zero, and default walk-forward backtesting invokes tuning. Prior audit documents pathological unregularised fits | Test whether zero can return a finite but extreme fit and whether it is selected in any fold. Remove it from defaults or add a robust rejection criterion. Acceptance: regression test prevents pathological candidate selection; rerun and report fold-level choices |
| ALEA-A03 | Bootstrap code uses IID match resampling despite documentation specifying ISO-week blocks | Confirmed implementation/documentation mismatch | Implement paired week-cluster bootstrap, resampling the same week clusters for model and market. Acceptance: tests verify week membership and pairing; recompute all affected confidence intervals and update conclusions |
| ALEA-A04 | Time-decay weight origin changes effective regularisation scale | Confirmed mathematical property of current objective; forecast impact unknown | On identical data, compare current max-date origin, prediction-cutoff origin and mean-normalised weights. Hold xi/reg and rows constant. Acceptance: report parameter, objective, probability and backtest-metric deltas; choose convention based on rationale and out-of-sample evidence |
| ALEA-A05 | Global Python warning suppression can hide numerical and optimiser warnings | Confirmed source-code behaviour | Remove global filter or scope it narrowly. Acceptance: test suite and representative fits run with warnings visible; document any intentionally filtered warning and reason |
| ALEA-A06 | Bookmaker odds information date is inferred from weekday schedule | Confirmed code assumption; actual historical collection timestamps not verified | Verify source publication/collection timing or run conservative timing sensitivity. Acceptance: state the evidence and timezone; rerun aligned market comparison under verified timing; do not present inferred timing as an observed timestamp |
| ALEA-A07 | Optimiser uses one starting point and exposes limited convergence diagnostics | Confirmed source-code limitation; no failed fit attributable to it yet | Add diagnostic-only multi-start experiments and retain convergence status, iteration count, objective, gradient norm and parameter-boundary indicators. Acceptance: quantify fit/parameter stability across starts and add tests for unsuccessful or unstable fits |
| ALEA-A08 | Legacy validation helper is weaker than strict cleaning/training gates | Confirmed interface inconsistency in source inspection | Trace every public fitting/prediction entry point. Deprecate or strengthen the legacy helper. Acceptance: tests prove no fitting path can bypass strict validation |

### Required execution order

1. **Protect the baseline:** record champion file hash, model settings, data snapshot identifiers, original eight predictions and current ledger state.
2. **Resolve ALEA-A02 and ALEA-A03:** these affect the credibility of tuning and uncertainty estimates used to evaluate models.
3. **Run ALEA-A04 and ALEA-A07:** isolate weight-scale sensitivity and optimiser stability; do not combine experiments.
4. **Resolve ALEA-A05 and ALEA-A08:** make numerical diagnostics and data gates reliable.
5. **Resolve ALEA-A06:** verify or qualify the information-time assumptions behind market comparisons.
6. **Run ALEA-A01 as its own controlled experiment:** compare the date-corrected refit against the original baseline, without mixing in any other code or methodology changes.
7. **Independent review:** a second agent should inspect diffs, rerun tests, verify the evidence and confirm that no protected baseline artifact changed.

### Mandatory reporting format for every repair

Each agent must report: (a) issue ID; (b) exact file/function and line range; (c) confirmed defect versus hypothesis; (d) minimal reproduction; (e) proposed change; (f) tests added and commands/results; (g) before/after metrics on the same data and evaluation window; (h) side effects or unresolved risks; and (i) explicit confirmation that the frozen champion, original forecasts and ledger were not modified.

### Scope boundary

The findings above do **not** establish that ALEA's Dixon–Coles probability equations are wrong, nor that these issues caused the eight November misses. They identify data, tuning, uncertainty-estimation, numerical-diagnostic and market-evaluation risks that must be investigated and either fixed or explicitly ruled out. Do not redesign the prediction algorithm or promote a new champion until the evidence is reviewed.
