# ALEA final technical report — Stage 15 forensic completion (6 Dec 2026)

## Executive summary

ALEA's champion (v2.4.1, ξ=0.0018, r=1.0, SHA-256 `4cfc6108…f022a`) is a **mathematically correct, fully reproducible and leakage-free** Dixon–Coles model. It was not changed in Stage 15. Its historical record was reproduced bit-exactly. All 30 live ledger forecasts were reproduced to 5.6e-17 from archived inputs, and every one was committed to git at least 85.6 h before kickoff.

It **remains significantly worse than the bookmaker market**:

* +0.016 log-loss per match [+0.007, +0.025] against early (Tue/Fri) odds;
* +0.022 [+0.012, +0.032] against closing odds;
* both measured on 1,140 fixtures.

The gap is an **information gap**, not a computational defect. Tuning, calibration, de-vig choice and stacking with the market were all tested, and none of them closes it. The model adds no detectable information beyond the early market.

Of 17 model variants and 6 post-hoc layers, only V14 (shots-on-target pseudo-goals plus ξ=0.0025) passed the pre-declared development rule (−0.0041 [−0.0066, −0.0016]). It was not confirmed on the holdout (−0.0044 [−0.0097, +0.0009]) or on untouched 2026-27 data (−0.0016 [−0.0148, +0.0107], n=130). Its shot data is also not licensed for production. **The champion is retained.**

Stage 14 findings A01–A08 were each verified, resolved or closed (`ALEA_REPAIR_REGISTER.md`). The most serious one, A01 (66 mis-dated rows), **never affected a live forecast**.

## Documents

| Document | Content |
|---|---|
| `ALEA_PROJECT_STATE_AUDIT.md` | Component status at start and end; progress register |
| `ALEA_SOURCE_RESTORATION_REPORT.md` | Dev source restoration (PR #7); R08 |
| `ALEA_DATA_PIPELINE_AUDIT.md` | Ingestion, cross-source check, defects |
| `ALEA_FEATURE_LINEAGE_REPORT.md` | Feature-to-use matrix |
| `ALEA_TEMPORAL_LEAKAGE_REPORT.md` | T1–T10, tests L01–L05 |
| `ALEA_MATHEMATICAL_AUDIT.md` | DC, ratings, optimiser, Shin |
| `ALEA_MARKET_INFORMATION_GAP_REPORT.md` | Timing, de-vig, gap decomposition |
| `ALEA_BASELINE_REPRODUCTION_REPORT.md` | Bit-exact rerun, baseline tables |
| `ALEA_EXPERIMENT_REGISTER.md` | E15-01…E15-23 (V00–V16, S1–S6) |
| `ALEA_CALIBRATION_REPORT.md` | Calibration and recalibration |
| `ALEA_PREDICTION_LEDGER_AUDIT.md` | Ledger fields, history audit, replay |
| `ALEA_STATISTICAL_RELIABILITY_REPORT.md` | Block bootstrap, power |
| `ALEA_MALLIAVIN_RESEARCH_REPORT.md` | Girsanov/Malliavin sensitivity prototype |
| `ALEA_REPAIR_REGISTER.md` | A01–A08, R01–R10 |

## Answers to the 19 questions

1. **Where was ALEA at the start?** The champion was frozen and working, with a 5-run prospective ledger and 20 settled forecasts. Main held a 34-byte placeholder in place of the dev candidate (R01), dev tests were not collected (R03), and the Stage 14 diagnosis (A01–A08) was unverified (PR #6).
2. **What had been completed?** Stages 1–3 and 7–13 as engineering: data store, exact markets, Elo challengers, calibration (gated off), the Stage 9 backtest, the registry, the API, ledger operations and automation. Stages 4–6 existed only as tested scaffolding.
3. **What was broken?** The dev candidate on main (R01), a never-failing test (R02), dev test collection (R03) and the unpenalised/tuned fit path (A02). The upstream 2019-20 dates were also wrong, but were corrected in the store (A01).
4. **Root causes?** R01/R03: a bad merge and incomplete `testpaths`. A02: the API permits r=0, the default tuning grid includes it, and season-start folds have little data on promoted teams. A01: an upstream openfootball data error.
5. **What was repaired?** R01–R03 (PR #7, CI green). R04: a ledger git-history audit. R07: a leakage guard. A02/A08: guard tests. A05: dev `available_at` filter. Benchmark fairness (A06): an early-odds benchmark. 17 new tests in total.
6. **Which features are connected?** Only dates, teams and final scores feed the champion. Elo feeds the challengers only. xG, injuries and context are not connected (blocked by licensing). Calibration is correctly disabled (`ALEA_FEATURE_LINEAGE_REPORT.md`).
7. **Leakage?** None in any reported forecast. A01 was confirmed as an upstream risk but never reached a live forecast (exact replay), and it is blocked by test L03. Reschedule handling (R05) is a robustness gap.
8. **Is Dixon–Coles correct?** Yes. The τ correction, ρ feasibility, closed-form markets, identifiability and optimiser convergence were all verified (A07 is not a defect). The only defects are on the r=0 and tuned paths (A02) and the decay origin, whose effect is zero (A04).
9. **Is Shin correct?** It is implemented correctly, but it is not superior: four de-vig methods agree within 0.0008 log-loss.
10. **Are the ratings reliable?** Yes for established teams at r=1. They are fragile for promoted teams early in a season, and unbounded at r=0.
11. **What experiments were run?** 23 registered experiments (`ALEA_EXPERIMENT_REGISTER.md`): replay, reproduction, optimiser, de-vig and timing checks; 17 DC variants (decay, shrinkage, weights, shots); 6 chronological layers (temperature, linear, rest/congestion, market stacking); a 2026-27 confirmation; power; Malliavin; tuner behaviour; and the settled ledger compared with the market.
12. **What improved?** Shots-on-target pseudo-goals (V14) improve development log-loss by 0.0041. The same direction appears on the holdout and on 2026-27, but neither interval excludes zero. Evaluation fairness and auditability improved: an early-odds benchmark and the history audit.
13. **What failed?** r=0 (+0.012 dev, +0.058 holdout), slower decay, weight normalisation, all calibration layers, rest/congestion (+0.009), and model-plus-market stacking (no gain over the market).
14. **Did anything beat the champion?** Not reliably. V14 passed in development only and was selected after 16 comparisons; it is kept as a research challenger.
15. **How does it compare with the market?** It is worse: +0.016 against early odds and +0.022 against closing odds, both significant. On the 20 settled ledger matches the champion scored 0.992 against the market's 1.037, which is statistically meaningless (minimum detectable gap 0.11).
16. **How reliable are the results?** The historical evaluation is reliable: block bootstrap, design effect 0.83–0.95, 2,280 forecasts. Closing a 0.005 gap would need about 9,800 fixtures. Confirming V14-sized gains needs about 920.
17. **What is blocked?** Licensed shots, xG, injury, line-up and time-stamped odds data (R10); real kickoff times (part of R05); public deployment (R09); the lost 96,372-byte file (R08).
18. **Is it production ready?** It is ready as a **transparent research forecaster** with a verifiable ledger. It is **not** ready as a competitive or betting product: it is below the market, and the API is undeployed.
19. **What is the next phase?** Merge PR #7 and the Stage 15 PR. Obtain licensed match-statistics data. Pre-register V14 as a prospective shadow challenger. Fix R05 and R06 forward-only. Accumulate several hundred settled fixtures.

## Key experiment tables

| ID | Development diff vs champion [95% CI] | Holdout diff | 2026-27 diff | Decision |
|---|---|---|---|---|
| V07 r=0 | +0.0122 [−0.0002, +0.0358] | +0.0579 | — | harmful |
| V04 ξ=0.0025 | −0.0015 [−0.0029, −0.0001] | +0.0000 | — | not replicated |
| V08 shots on target α=0.3 | −0.0019 [−0.0043, +0.0004] | −0.0037 | — | not significant |
| **V14 shots on target + ξ=0.0025** | **−0.0041 [−0.0066, −0.0016]** | −0.0044 [−0.0097, +0.0009] | −0.0016 [−0.0148, +0.0107] | research challenger |
| S1 temperature | +0.0014 | −0.0001 | — | rejected |
| S4 model + early market, compared with the early market | +0.0057 [−0.0005, +0.0119] | −0.0014 [−0.0077, +0.0050] | — | no information beyond the market |

## Test evidence

* The full suite was run from the Stage 15 branch: `python -m pytest -q -p no:cacheprovider`. The result is recorded in the "QA" section below.
* Stage 15 tests: `tests/test_stage15_temporal_leakage.py` (5), `tests/test_stage15_guards.py` (8 cases), `tests/test_ledger_history_audit.py` (4). All pass.
* PR #7 CI checks (`tests`, `api-container`) pass.
* The champion SHA-256 was verified unchanged after all work: `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a`.

## QA

```
$ sha256sum alea_predictor_v2_4_1.py
4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a  alea_predictor_v2_4_1.py
$ python -m pytest -q -p no:cacheprovider      # testpaths: tests stages dev/tests
293 passed in 490.33s (0:08:10)
```

This compares with 269 passing before Stage 15. The added tests are the 17 Stage 15 tests plus the restored dev tests from PR #7.

## Commits

* `dc59236` — dev source restoration (PR #7, branch `repair/stage15-dev-source-restoration`).
* The Stage 15 forensic commit on branch `research/stage15-forensic-completion` (on top of dc59236). It contains these documents, `experiments/stage15/`, `scripts/audit_ledger_history.py`, 3 test files and the `results/stage15/` aggregates. No raw or derived odds files are included.

## Risks

* V14 depends on football-data shot statistics, which are licensed for personal use only.
* `available_at` is a convention, not an observation.
* The live ledger relies on listed dates (R05).
* The 2025-26 holdout has been viewed many times and is no longer a clean test.
* The market gap at forecast-time odds is not exactly measurable without time-stamped odds.

## COMPLETED AND VERIFIED

* The champion is mathematically correct, bit-exactly reproducible and unchanged.
* All 30 live forecasts were exactly replayed. The ledger is append-only, and its timing was independently verified from git history.
* No temporal leakage was found in any reported forecast. Tests L01–L05 were added.
* Stage 14 findings A01–A08 were all verified, resolved or closed. R01–R04 and R07 were repaired. The dev candidate was restored (PR #7).
* The market gap was measured fairly: +0.016 (early) and +0.022 (closing), both significant. The de-vig choice is immaterial.
* 23 experiments were registered with negative results kept. The power analysis and the Malliavin prototype are done.

## OUTSTANDING BUT ACTIONABLE

* Merge PR #7 and the Stage 15 PR.
* R05: record real kickoff times and `RESCHEDULED` events.
* R06: forward-only enrichment of the ledger payload, with a payload version bump.
* Pre-register V14 in the challenger registry as a shadow model, once licensed data exists.

## BLOCKED OR REQUIRING EXTERNAL DATA/ACCESS

* R10: licensed shots, xG, injury, line-up and time-stamped odds data.
* R09: a public deployment target or credentials.
* R08: the lost 96,372-byte file, which is unrecoverable.
* Second-tier and cup fixture data (promoted-team priors, congestion).

## Single recommended next action

**Secure a licence for per-match shots-on-target data (or xG), and pre-register V14 as a prospective shadow challenger**, after merging PR #7 and the Stage 15 PR. The evidence is as follows:

* V14 is the only change that passed the pre-declared development rule (−0.0041 [−0.0066, −0.0016]), with the same sign on both later windows.
* Every non-information change tested (decay, shrinkage, calibration, de-vig, stacking) failed.
* The market gap analysis shows that the remaining deficit is informational.
* The power analysis shows that about 920 prospective paired fixtures are needed to confirm a gain of this size. That clock only starts once the challenger is pre-registered.
