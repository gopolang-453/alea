# ALEA experiment register (Stage 15, 6 Dec 2026)

Every Stage 15 experiment is listed, including the failures. None of them modifies the frozen champion `alea_predictor_v2_4_1.py` (SHA-256 `4cfc6108…f022a`, checked before and after every run).

## Governance (applies to every row)

| Item | Value |
|---|---|
| Dataset | `data/alea_openfootball.sqlite`, store fingerprint `37afdac1f532b27ec0009e1c754957b400a380f816b4e48adc23f165cf746f9b` (2,660 matches, 2019-20 to 2025-26). This is identical to the committed Stage 9 run. |
| Auxiliary data | football-data.co.uk `E0_1920…E0_2627.csv`, held locally in the git-ignored `data/private/odds/`. They are used for odds, shots and the 2026-27 confirmation, and only aggregates are committed (personal/academic-use licence). |
| Join check | All 2,660 store matches join one-to-one to football-data, with identical goals and identical dates (`harness.join_odds`). |
| Folds | These are the champion's exact Stage 9 folds: every distinct `training_cutoff` in `results/stage9_mle/predictions.csv` (weekly). Training uses `Date < cutoff` and `available_at <= cutoff`. |
| Selection window | Development period, 2020-21 to 2024-25 (1,900 fixtures). |
| Confirmation windows | (i) The 2025-26 holdout (380 fixtures). Its numbers were printed alongside development, so it is not pristine (see "Limitations of the holdout"). (ii) The 2026-27 matches played so far (130 fixtures, 21 Aug to 3 Dec 2026), never used for any choice. |
| Pre-declared decision rule | A variant is eligible only if its development log-loss difference against V00 has a week-block 95% CI entirely below 0. It must then not be worse on the holdout. Promotion beyond research additionally requires the registry's prospective rule (300 paired settled fixtures). |
| Uncertainty | Paired ISO-week block bootstrap with 2,000 resamples and seed 20261206 (`harness.paired_ci`). The committed market script uses seed 20261124. |
| Code | `experiments/stage15/*.py`. The results are in `results/stage15/` (force-added, because `results/` is git-ignored). |
| Implementation | `harness.fit_dc` is an independent implementation of the champion objective with analytic gradients. It reproduces all 2,280 committed champion forecasts to within 1.2e-4 (median 3e-6) and is about 9 times faster (E15-02). |

Sign convention: a negative difference is better for the candidate.

## Summary table — DC variants (E15-06 … E15-12)

The baseline is V00 (champion objective: ξ=0.0018, reg=1). Log-loss differences are shown with 95% week-block CIs.

| ID | Change | Dev LL | Dev diff vs V00 | Holdout LL | Holdout diff | Decision |
|---|---|---:|---|---:|---|---|
| V00 | Baseline (independent implementation) | 0.97963 | — | 1.02735 | — | reference |
| V01 | A04: decay weights normalised to mean 1 | 0.98002 | +0.00039 [−0.00049, +0.00133] | 1.03008 | +0.00273 [−0.00115, +0.00959] | rejected |
| V02 | A04: decay origin = fold cutoff | 0.97963 | +0.00000 [−0.00002, +0.00003] | 1.02734 | −0.00001 [−0.00006, +0.00003] | no effect; closed |
| V03 | ξ=0.0012 | 0.98231 | +0.00268 [+0.00117, +0.00416] | 1.02883 | +0.00148 [−0.00116, +0.00440] | rejected (worse) |
| V04 | ξ=0.0025 | 0.97812 | −0.00151 [−0.00293, −0.00009] | 1.02739 | +0.00004 [−0.00235, +0.00222] | not replicated |
| V05 | reg=0.3 | 0.98055 | +0.00092 [−0.00034, +0.00230] | 1.02957 | +0.00221 [−0.00104, +0.00784] | rejected |
| V06 | reg=3 | 0.97955 | −0.00008 [−0.00189, +0.00171] | 1.02632 | −0.00103 [−0.00561, +0.00235] | no evidence |
| V07 | reg=0 (A02) | 0.99183 | +0.01220 [−0.00019, +0.03578] | 1.08530 | +0.05794 [−0.00162, +0.18138] | **harmful** |
| V08 | Shots on target, α=0.3 | 0.97776 | −0.00187 [−0.00425, +0.00043] | 1.02368 | −0.00367 [−0.00869, +0.00152] | not significant |
| V09 | Shots on target, α=0.5 | 0.97808 | −0.00155 [−0.00549, +0.00227] | 1.02255 | −0.00480 [−0.01320, +0.00381] | not significant |
| V10 | Shots on target, α=0.7 | 0.97968 | +0.00004 [−0.00543, +0.00536] | 1.02246 | −0.00489 [−0.01664, +0.00717] | not significant |
| V11 | Normalised weights + reg=4 | 0.97905 | −0.00058 [−0.00166, +0.00044] | 1.02744 | +0.00009 [−0.00010, +0.00038] | no evidence |
| V12 | ξ=0.0030 | 0.97777 | −0.00186 [−0.00408, +0.00041] | 1.02809 | +0.00074 [−0.00295, +0.00425] | no evidence |
| V13 | ξ=0.0035 | 0.97783 | −0.00180 [−0.00477, +0.00118] | 1.02907 | +0.00172 [−0.00305, +0.00635] | no evidence |
| **V14** | Shots on target α=0.3 + ξ=0.0025 | **0.97557** | **−0.00406 [−0.00660, −0.00161]** | **1.02295** | **−0.00440 [−0.00974, +0.00090]** | **passes the rule; research challenger only** |
| V15 | Shots α=0.3 + reg=3 | 0.97887 | −0.00076 [−0.00422, +0.00267] | 1.02363 | −0.00372 [−0.01141, +0.00357] | no evidence |
| V16 | All shots (HS/AS), α=0.4 | 0.97739 | −0.00224 [−0.00613, +0.00167] | 1.02371 | −0.00364 [−0.01218, +0.00476] | no evidence |

## Summary table — chronological post-hoc layers (E15-13 … E15-18)

Each layer is a multinomial-logistic adjustment. For each fold it is fitted only on earlier out-of-sample forecasts of matches already played. Evaluation starts after 380 such rows: development n=1,520 (13 Aug 2021 to 25 May 2025) and holdout n=380. V00 log-loss is 0.96877 on the development rows and 1.02735 on the holdout; the raw early B365 market (Shin de-vig) scores 0.94503 and 1.01936.

| ID | Layer | Dev LL | Dev diff vs V00 | Dev diff vs raw early market | Holdout diff vs V00 | Holdout diff vs raw early market | Decision |
|---|---|---:|---|---|---|---|---|
| S1 (E15-13) | Temperature | 0.97016 | +0.00138 [−0.00045, +0.00322] | +0.02513 [+0.01583, +0.03369] | −0.00013 [−0.00092, +0.00069] | +0.00786 [−0.00946, +0.02583] | rejected; confirms Stage 9 gate-off |
| S2 (E15-14) | Full linear recalibration | 0.97599 | +0.00721 [+0.00162, +0.01309] | +0.03096 | −0.00077 [−0.00591, +0.00469] | +0.00722 | rejected (overfits) |
| S3 (E15-15) | S2 + rest-day and 14-day congestion differences | 0.97807 | +0.00930 [+0.00308, +0.01599] | +0.03305 | −0.00075 [−0.00717, +0.00574] | +0.00724 | rejected |
| S4 (E15-16) | Model + early B365 market | 0.95072 | −0.01805 [−0.02798, −0.00730] | +0.00570 [−0.00049, +0.01194] | −0.00937 [−0.02758, +0.00971] | −0.00137 [−0.00767, +0.00504] | no gain over the market alone |
| S5 (E15-17) | Early market alone, recalibrated (control) | 0.95211 | −0.01666 | +0.00709 [+0.00128, +0.01305] | −0.01102 | −0.00303 [−0.00830, +0.00243] | control |
| S6 (E15-18) | Model + Avg early market | 0.95013 | −0.01864 | +0.00511 [−0.00087, +0.01113] | −0.01002 | −0.00203 [−0.00823, +0.00413] | no gain over the market alone |

## Individual experiment records

Each record gives the hypothesis, the change and the decision. Results are in the tables above or in the named JSON file.

**E15-01 — exact replay of the live ledger forecasts.** Hypothesis (Stage 14 finding A): the 66 mis-dated 2019-20 rows affected live forecasts. Change: none (replay). Data: every recorded run, rebuilt from archived inputs: the Wikipedia revisions fetched by revid, the fixtures SHA `bb91f0ab…`, and the football-data E0 2026-27 file for the 24 Nov 14:36 run. Result: the training-frame SHA-256 matches the recorded hash for all six runs, but only with corrected dates; the 14:36 run, for example, gives `3768d90f…`, while the uncorrected variant gives `ccae217a…`. The refitted probabilities match the ledger with a maximum difference of 5.6e-17. Corrected minus uncorrected dates changes the 14:36 forecasts by a mean of 0.012 and a maximum of 0.048 percentage points, and log-loss on its 10 settled forecasts moves from 1.11267 to 1.11272. Decision: **no live forecast was ever made with the wrong dates**, and the effect would have been negligible. Files: `results/stage15/replay/replay_report.json`, `replay_first_run.json`.

**E15-01b — baseline reproduction.** `run_stage9_mle_backtest.py` was rerun for v2.4.1 and dev, and `compare_vs_market.py` was rerun with B365 closing odds and Shin de-vig. Result: the champion matches the committed run **bit-exactly** (2,280/2,280 forecasts, maximum difference 0.0, identical training hashes; holdout LL 1.02735). The dev model differs by at most 1.0e-4, with log-loss identical to five decimal places. The market gap reproduces exactly: +0.0222 [+0.0122, +0.0317]. Files: `results/stage15/repro_v241/`, `repro_dev/`, `baseline_tables.json`.

**E15-02 — optimiser stability (ALEA-A07).** Hypothesis: single-start L-BFGS-B with a numerical gradient stops short of the optimum. Method: on six folds (n_train 488 to 2,470), the champion objective was evaluated at the champion's solution, at the analytic-gradient solution, and at five random multi-starts. Result: champion minus best was 0.000000 on every fold. Parameters agree within 2.7e-4, and rho and home advantage within 1.5e-5. Decision: **not a defect**; closed. File: `optimizer_check.json`.

**E15-03 — market timing (ALEA-A06).** The football-data notes state that non-"C" columns are pre-closing odds, "collected Friday afternoons" for weekend games and "Tuesday afternoons" for midweek games. Result on 1,140 fixtures: the champion's gap is +0.0160 [+0.0068, +0.0251] against early B365 and +0.0222 [+0.0124, +0.0324] against closing B365. Against Pinnacle (970 fixtures) it is +0.0165 early and +0.0218 closing. Decision: about 28% of the published gap is timing; **the rest remains significant**. File: `market_devig.json`.

**E15-04 — de-vig method.** Hypothesis: Shin is better than the alternatives. Methods: proportional, Shin, power and odds-ratio. Result: the four methods differ by at most 0.0008 in market log-loss on every book. Shin minus proportional is −0.00064 [−0.00180, +0.00056] on B365 closing and −0.00051 [−0.00129, +0.00030] on Pinnacle closing. Decision: **Shin is not demonstrably superior, and the choice is immaterial** for the conclusions.

**E15-05 — bootstrap method (ALEA-A03).** IID and ISO-week block intervals were compared on every market comparison and on V14−V00. The design effect (block CI width over IID CI width, squared) is 0.93–0.95. Decision: no published conclusion changes. All committed comparison scripts already use the block bootstrap; only the champion's helper `paired_bootstrap_ci` is IID, and the champion is frozen.

**E15-06/07 — decay origin and scale (ALEA-A04).** These are V01, V02 and V11. Moving the origin has no measurable effect (V02). Normalising the weights is slightly worse (V01). Decision: the mathematical property is real but **has no out-of-sample consequence**; closed.

**E15-08 — decay rate.** These are V03, V04, V12 and V13. Slower decay is worse. Faster decay is marginally better in development but not on the holdout. Decision: no change to ξ.

**E15-09 — shrinkage (ALEA-A02).** These are V05, V06 and V07. reg=0 is catastrophic: two early-season promoted-team fixtures, Nottingham Forest (Aug 2022) and Burnley (Aug 2025), get λ up to 12.2 and lose about 21–22 nats each. They account for all of the excess loss. E15-22 shows that the champion's default tuner selects reg=0 in practice. Decision: never allow reg=0. The development model and production already comply.

**E15-10/11/12 — shot-based strength.** Hypothesis: shots on target carry strength information beyond goals. Change: the Poisson quasi-likelihood is fitted to pseudo-goals \((1-\alpha)G + \alpha k\,\mathrm{SOT}\), where \(k\) is the goals/SOT ratio in the training rows only. The DC τ term is kept on actual goals. The variants are V08–V10 and V14–V16. Result: the gain is consistent in sign but small, and significant only for V14 in development. Limitations: V14 was chosen after seeing 15 other variants, so the development significance is subject to multiple comparisons. Shot data comes from football-data, whose licence does not permit production use. Decision: **V14 is a research challenger, not a replacement.**

**E15-13…18 — post-hoc layers.** See the table. Calibration layers and rest-day/congestion layers do not help; rest days use Premier League fixtures only, with no cup or European data. Adding the early market to the model gives no significant gain over the early market alone in either window. Decision: **the champion contains no detectable information beyond the early market**.

**E15-19 — untouched 2026-27 confirmation.** n=130, 21 Aug to 3 Dec 2026, walk-forward weekly. Log-loss: V00 1.0240, V14 1.0223, early market 1.0273, closing market 1.0245. V14−V00 = −0.0016 [−0.0148, +0.0107]; V00 − early market = −0.0034 [−0.0411, +0.0354]. Decision: consistent with the earlier windows but uninformative at this sample size. File: `confirm_2026_27.json`.

**E15-20 — statistical power.** See `ALEA_STATISTICAL_RELIABILITY_REPORT.md`.

**E15-21 — Malliavin / Girsanov sensitivity prototype.** See `ALEA_MALLIAVIN_RESEARCH_REPORT.md`. Decision: mathematically correct, with no predictive value for the current model; not connected.

**E15-22 — does default tuning select reg=0 (ALEA-A02)?** The champion's own `tune_params` was run at seven cutoffs. It selected reg=0 at **3 of 7**: 2022-08-05, 2024-08-16 and 2025-08-15, all season starts. Its ξ choice swings between 0 and 0.005 from season to season. Decision: the defect is confirmed for the champion's default tuned-backtest path (`walk_forward_backtest(tune_each_fold=True)`, `ALEA.backtest`). Production is not affected because it uses fixed ξ=0.0018 and reg=1.0. File: `tune_reg0.json`.

**E15-23 — settled ledger versus the market.** n=20. Champion LL 0.9917, early market 1.0374, closing market 1.0257. Champion minus early market is −0.046 with IID CI [−0.128, +0.037]; the block bootstrap is degenerate with two weeks. Every ledger result agrees with football-data. Decision: no inference is possible; the minimum detectable gap at n=20 is about 0.11. File: `ledger_vs_market.json`.

## Stage 16 records

**E16-01 — kickoff evidence (R05).** Hypothesis: the Wikipedia club-season articles give reliable kickoff times. Dataset: all 20 articles (revisions fetched 6 Dec 2026) against football-data.co.uk E0_2627 Date/Time. Rule (pre-declared): accept as a timing source if at least 95% of played matches agree to the minute. Result: 129/129 agree. Uncertainty: one pairing (Liverpool–Sunderland) disagrees between the two clubs' pages and is left unverified. Decision: adopted as kickoff evidence; it is not a model input.

**E16-02 — v2 payload (R06).** Not a model change. Forward-only schema; replay and settlement are tested for v1 and v2.

**E16-03 — V14 shadow challenger.** Registry entry `pending_challengers.v14_dc_shots_sot`, `status: blocked_licence`, config hash fixed. Production code refuses to record it unless it is `active` and has a licensed shot source. Decision: **BLOCKED** (no licensed shot data).

**E16-04 — prospective trial accounting.** Official ledger (prospective-ledger 76cf1c4): 30 forecasts, 20 settled, 10 pending, 8 awaiting the scheduled run, 0 missing. Champion LL 0.9917 [0.847, 1.133] (IID, 2 weeks). Challengers worse on identical fixtures (equal-average DC +0.027 [+0.005, +0.048]; Elo ordered logit +0.057 [+0.013, +0.100]). Champion − early market −0.046 [−0.128, +0.033]. Decision: no inference; continue collecting.

**E16-05 — paper-betting rule (pre-declared).** Rule `config/paper_trial_rule.json` (sha256 `3a13f7cf…`) was declared before any result was computed: the highest-EV outcome if EV = p×odds − 1 ≥ 0.05, flat 1 unit, raw B365 early odds. Dataset: 2,280 Stage 9 champion predictions; holdout 380. Baseline: not betting (ROI 0). Result at the declared edge: all 2,280 give 1,552 bets, ROI −0.064 [−0.154, +0.036], max drawdown 155.6 units, CLV against close +0.014 raw but −0.039 de-vigged; holdout gives 250 bets, ROI −0.101 [−0.332, +0.157]. Every threshold in the grid (0, 0.02, 0.05, 0.10) has negative ROI in every sample. The model's claimed EV (+0.25) is a winner's-curse artefact. Decision: **no betting edge**; real money not recommended; the prospective paper trial needs decision-time odds (`docs/STAGE16_DATA_ACCESS.md`). File: `results/stage16/paper_backtest.json`.

**E16-06 — promoted-team audit.** See R14. Decision: no change; candidate challenger hypothesis recorded.

**E16-07 — R14 promoted-team offset (pre-registered).** Pre-registration `experiments/stage16/R14_PREREGISTRATION.json` was committed (bb96234, 18:34:54Z) and pushed before `experiments/stage16/r14_promoted_offset.py` was first run.
- Hypothesis: the champion overrates newly promoted teams early in the season.
- Candidate: the promoted side's rate is multiplied by exp(−δw) and its opponent's by exp(+δw), with w = max(0, 1 − n/K). The champion's rates and ρ are otherwise unchanged.
- Grid: δ ∈ {0…0.30}, K ∈ {10, 19, 38}.
- Split: tuning 2020-21…2022-23; validation 2023-24…2024-25; 2025-26 reported but not confirmatory.
- Selected (tuning): δ = 0.05, K = 10. The tuning gain was only −0.00004.
- Validation (n = 760): ΔLL −0.0013 [−0.0022, −0.0006], ΔBrier −0.0009. The pre-declared rule is met. Promoted-team matches (n = 216): −0.0047 [−0.0078, −0.0022].
- 2025-26 (n = 380): +0.0005 [−0.0005, +0.0013]. Not confirmatory, and the wrong direction.
- Contamination: the Stage 16 audit had already seen the aggregate effect on every window.
- **Decision: ACCEPT as a shadow challenger only** (`promoted_offset_d005_k10`). The champion is unchanged. The challenger is inert for the rest of 2026-27, because every promoted club has played ≥ 10 matches, so prospective evidence only starts in August 2027. At this effect size (~0.001 LL), confirmation needs thousands of paired fixtures. That is likely years, so this is a low-value challenger, kept because it costs nothing. Evidence: `results/stage16/r14_promoted_offset.json`.

**E16-08 — decision-time odds capture (infrastructure, not a model change).**
- Source: The Odds API v4, h2h market, regions uk and eu (2 credits per call).
- Timestamps: `observed_at` is the provider's `last_update`. Prices without a timestamp, or with one after the fetch, are dropped. A provider kickoff that disagrees with the ledger by more than 6 h is not matched.
- Decision: taken at run time, after the forecast and before kickoff, under rule `alea_paper_rule_v1`.
- Closing prices: only those observed ≤ 90 min before kickoff are kept (best effort, given the scheduler's lateness).
- Storage: the store is AES-256 encrypted on the data branch and checked append-only before every commit. Only aggregates are published.
- Status: **BLOCKED on the owner adding the `ODDS_API_KEY` and `PAPER_TRIAL_KEY` secrets.** 8 tests.

**E16-09 — football-data.org second kickoff source (R05).**
- Its claims join the Wikipedia claims, and the gate takes the earliest time from any source.
- Disagreement gives the `wikipedia_club_disagree` warning and blocks the event. POSTPONED or CANCELLED blocks the forecast. A played kickoff is "of record" only if every source agrees.
- Records updated after the run time are refused. Raw data is not written to the public ledger (the provider's terms); only the basis label `+fdorg_agreed` is stored.
- Status: **BLOCKED on the owner adding `FOOTBALL_DATA_ORG_TOKEN`** (free registration). 8 tests.

## Stage 17 records

Pre-registration `experiments/stage17/E17_PREREGISTRATION.json` was committed and pushed as `ed02d3b` before `experiments/stage17/e17_draw.py` existed. It discloses everything the agent had already inspected: season-level mean P(D) against the draw rate for all six seasons, a P(D) bin table, and the fitted ρ of the 6 Dec forecasts. Split: tuning or fitting on 2020-21…2022-23; validation on 2023-24 and 2024-25 (n = 760); 2025-26 reported but not confirmatory. Acceptance needs validation ΔLL mean < 0, the upper bound of a 98.75% ISO-week block-bootstrap interval < 0 (Bonferroni over 4 candidates, seed 20261207), and ΔBrier ≤ 0. Evidence: `results/stage17/e17_draw_calibration.json`.

**E17-01 — draw audit (descriptive).**
- Historical (n = 2,280): 537 draws against 534.6 expected from the champion's own P(D), P(X ≥ 537) = 0.46. Draw calibration slope 0.77 ± 0.20. Draw was the most likely outcome in only 4 of the 2,280 matches.
- 2025-26 (n = 380): mean P(D) 0.244, observed 0.274, P(X ≥ obs) = 0.10.
- Prospective trial (n = 30, ledger c8db9b3): 12 draws against 7.7 expected; one-sided P = 0.060, two-sided 0.12. Over the same window the bookmaker also under-predicted draws (20 matches: 7 draws against 5.0 expected from de-vigged B365; season to date 0.285 observed against 0.245 market mean P(D), n = 130).
- Draw recall 0 is structural, not evidence of mis-calibration: when P(D) almost never exceeds 0.32, a calibrated model rarely makes draw its top pick.
- Evidence: `results/stage17/draw_audit.json`.

**E17-02 — candidate A, fixed ρ.** ρ* ∈ {fitted, −0.10, −0.13, −0.16, −0.20}. Tuning log-loss rises steadily as ρ becomes more negative (0.9935, 0.9952, 0.9965, 0.9981, 1.0006), so "fitted" was selected. **Decision: REJECT.** The champion's fitted ρ (historical mean −0.019, range −0.086 to +0.062; −0.077 on the 6 Dec forecasts) is not effectively zero. Forcing it to −0.13 adds about 0.022 to the mean P(D) and worsens log-loss.

**E17-03 — candidate B, walk-forward draw-logit shift.** The fitted c was negative in every season (−0.15 → −0.03), because the earlier seasons slightly over-predicted draws. Validation ΔLL +0.00074 [−0.0016, +0.0032]; 2025-26 +0.0008. **Decision: REJECT.**

**E17-04 — candidate C, walk-forward draw Platt scaling (a, b).** Validation ΔLL +0.0020 [−0.0015, +0.0058]; 2025-26 +0.0013. **Decision: REJECT.**

**E17-05 — candidate D, draw floor at the earlier seasons' draw rate.** Validation ΔLL +0.0061 [+0.00001, +0.0120], significantly worse even at 98.75%; 2025-26 −0.0003 [−0.0067, +0.0060]. **Decision: REJECT.**

Conclusion: none of the four corrections improves the champion on data it did not see, and no shadow challenger is registered. Draw-rate monitoring is added to the trial report instead (`docs/STAGE17_DRAW_MONITORING.md`).

## Limitations of the holdout

The 2025-26 holdout was already the Stage 9 reporting window. In Stage 15 its numbers were printed next to the development numbers for every variant, so it cannot be treated as a pristine test for V14. The only genuinely untouched window is 2026-27 (E15-19, n=130) together with the prospective ledger. That is why V14 is not promoted.
