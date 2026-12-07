# ALEA Stage 17 — final report

Draw calibration: diagnosis, pre-registered challengers and a definition of done. Prepared 7 December 2026.

## Executive summary

- **The champion is unchanged.** `alea_predictor_v2_4_1.py`, SHA-256 `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a`, ξ = 0.0018, shrinkage 1.0, ρ fitted by maximum likelihood.
- **The draw concern was tested and not confirmed.** In the 30 settled prospective fixtures the champion never made a draw its most likely outcome, while 12 were draws. Its own probabilities expected 7.7 draws, so 12 or more had a 6.0% chance (two-sided p = 0.12). That is unusual, but not evidence of a defect at n = 30.
- **The historical record does not show draw under-prediction.** Over 2,280 walk-forward matches the champion expected 534.6 draws and 537 happened. Only 2025-26 ran high (0.244 predicted, 0.274 observed, p = 0.10).
- **The bookmaker missed the same draws.** On the 20 trial matches with odds published so far, the de-vigged B365 market expected 5.0 draws and 7 happened. Across all 130 matches of 2026-27, the market's mean P(D) is 0.245 against an observed 0.285. This is a high-draw season, not a defect specific to ALEA.
- **Draw recall of 0 is structural.** When P(D) rarely exceeds about 0.32, a calibrated model almost never picks a draw as the most likely result: the champion did so in 4 of 2,280 historical matches. Recall is the wrong target; calibration and proper scores are the right ones.
- **All four pre-registered draw corrections were rejected** (fixed ρ, draw-logit shift, Platt scaling, draw floor). None improved log-loss on the validation seasons, and the draw floor was significantly worse. No shadow challenger is registered.
- **Added instead:** class-wise counts and an exact draw-count test in the trial report, with a pre-declared draw alarm (two-sided p < 0.01). An alarm triggers investigation, never an automatic model change.
- **Still blocked:** decision-time odds capture. No repository secrets are set yet (checked 7 Dec), so the paper trial records nothing.

## A. Model performance

### Prospective (ledger `c8db9b3`, 30 settled)

| Model | n | Log-loss | Δ vs champion [95% CI] |
|---|---|---|---|
| Champion v2.4.1 | 30 | 1.045 [0.914, 1.165] | — |
| `dc_elo_equal_average` | 30 | 1.079 | +0.034 [+0.011, +0.056] |
| `elo_ordered_logit` | 30 | 1.120 | +0.074 [+0.026, +0.122] |
| Market, early B365 (de-vigged) | 20 | 1.037 | champion − market −0.046 [−0.128, +0.033] |
| Market, closing B365 | 20 | 1.026 | champion − market −0.035 [−0.112, +0.043] |

Champion Brier 0.630 [0.536, 0.716] and RPS 0.189 [0.156, 0.225]. Accuracy is 10/30 = 0.333, Wilson 95% [0.192, 0.512]. (The interval quoted in the Stage 17 brief, [0.11, 0.44], is too narrow and wrongly placed.) ECE is 0.068.

| Class | Observed | Expected from champion | Most-likely picks | Recall |
|---|---|---|---|---|
| Home | 11 | 12.8 | 21 | 0.82 |
| Draw | 12 | 7.7 | 0 | 0.00 |
| Away | 7 | 9.5 | 9 | 0.14 |

Intervals are IID per match because only two ISO weeks exist. About 920 paired fixtures are needed to detect a 0.005 log-loss difference. Reports: `results/stage16/trial_official_ledger_c8db9b3.md` and `results/stage17/trial_official_ledger_c8db9b3_classwise.md`.

### Historical draw calibration (2,280 walk-forward predictions)

| Season | n | Mean P(D) | Observed | P(X ≥ observed) |
|---|---|---|---|---|
| 2020-21 | 380 | 0.245 | 0.218 | 0.90 |
| 2021-22 | 380 | 0.236 | 0.232 | 0.60 |
| 2022-23 | 380 | 0.236 | 0.229 | 0.64 |
| 2023-24 | 380 | 0.219 | 0.216 | 0.58 |
| 2024-25 | 380 | 0.228 | 0.245 | 0.23 |
| 2025-26 | 380 | 0.244 | 0.274 | 0.10 |
| All | 2,280 | 0.234 | 0.236 | 0.46 |

The draw calibration slope over all 2,280 matches is 0.77 ± 0.20: the draw probabilities are slightly too spread out, but their level is right. Evidence: `results/stage17/draw_audit.json`.

### E17 challengers (pre-registered, `ed02d3b`)

Validation covers 2023-24 and 2024-25 (n = 760). Δ is candidate minus champion, with a 98.75% ISO-week block bootstrap (Bonferroni over 4 candidates).

| Candidate | Definition | Validation ΔLL | ΔBrier | 2025-26 ΔLL (n=380) | Decision |
|---|---|---|---|---|---|
| A fixed ρ | ρ* ∈ {fitted, −0.10, −0.13, −0.16, −0.20}, chosen on tuning seasons | 0 (fitted selected) | 0 | 0 | REJECT |
| B draw shift | logit P(D) + c, c fitted on earlier seasons | +0.0007 [−0.0016, +0.0032] | +0.0003 | +0.0008 | REJECT |
| C draw Platt | a + b·logit P(D), fitted on earlier seasons | +0.0020 [−0.0015, +0.0058] | +0.0011 | +0.0013 | REJECT |
| D draw floor | max(P(D), earlier draw rate) | +0.0061 [+0.00001, +0.0120] | +0.0038 | −0.0003 | REJECT |

- **Fixed ρ.** Tuning log-loss gets worse at every step as ρ becomes more negative (0.9935, 0.9952, 0.9965, 0.9981, 1.0006). The brief's premise of an "effectively zero" ρ is wrong. ρ is fitted every run: −0.077 for the 6 Dec forecasts, and between −0.086 and +0.062 historically. A post-hoc look at ρ = −0.13 (not a decision) gives validation +0.0006 [−0.0047, +0.0059] and 2025-26 −0.0024 [−0.0093, +0.0041].
- **Draw shift.** The fitted c was negative in every season, because the earlier seasons slightly over-predicted draws. Training on the past points the "fix" the wrong way.
- **Contamination.** Season-level draw aggregates were seen before the declaration, and this was disclosed in it. The 30 prospective fixtures were never used for fitting or selection.

Evidence: `results/stage17/e17_draw_calibration.json`, `experiments/stage17/`, register entries E17-01 to E17-05.

## B. Betting trial

Unchanged from Stage 16; nothing new can be computed until odds are captured at decision time.

- **Historical paper rule** (EV ≥ 0.05, 2,280 matches): 1,552 bets, ROI −0.064 [−0.154, +0.036], de-vigged CLV −0.039. Holdout ROI −0.101 [−0.332, +0.157].
- **Prospective:** 13 bets on odds published after the forecasts. Labelled INVALID; not evidence.
- **Decision:** no real money. Continue the paper trial only once decision-time odds exist.

## C. Software defects and tests

- No new defect found in the champion's mathematics. The score grids of the 10 v2 forecasts match their 1X2 probabilities within 2.3e-9, and ρ stays inside its valid interval through pair clipping.
- New module `stages/stage17/calibration.py`:
  - one-vs-rest calibration intercept and slope, with standard errors;
  - reliability tables with Wilson intervals;
  - exact Poisson-binomial draw-count test;
  - ISO-week block bootstrap at any interval level;
  - the four draw corrections.
- `scripts/stage16_trial_report.py` now adds class-wise counts and the draw alarm.
- 12 new tests in `tests/test_stage17_calibration.py`. They cover a calibrated forecast giving intercept ≈ 0 and slope ≈ 1, detection and recovery of under-predicted draws, slope below 1 for over-spread draws, Poisson-binomial against an exact binomial, the Wilson interval for 10/30, bootstrap reproducibility, the draw alarm, the pre-registration rule being unchanged, and a rerun of E17 reproducing the committed decisions.
- Full suite: 366 passed, 3 skipped (was 354 + 12 new).

## D. Outstanding dependencies

| Item | Status | Owner action |
|---|---|---|
| Decision-time odds and prospective paper trial | **BLOCKED** | Add the `ODDS_API_KEY` (The Odds API, free tier) and `PAPER_TRIAL_KEY` (any strong passphrase) repository secrets |
| Second kickoff source | **BLOCKED** | Add `FOOTBALL_DATA_ORG_TOKEN` (free registration) |
| V14 shots challenger | **BLOCKED** | Licensed shots source (for example the football-data.org statistics add-on) |
| Injuries, line-ups, xG | **BLOCKED** | Choose and pay for a licensed source |
| Public API deployment | **BLOCKED** | Hosting decision or credentials |
| Real-money test | Not justified | Needs a paper-trial assessment with positive de-vigged CLV, plus explicit approval |
| Market comparison n 20 → 30 | Actionable | Rerun the trial report when football-data.co.uk publishes 5–6 Dec |
| Cron punctuality (R16) | Actionable | Check the Tue 8 and Fri 11 Dec scheduled runs |

## E. Definition of done

ALEA counts as complete as an audited forecasting system when every item below holds. Status on 7 Dec 2026:

| # | Criterion | Status |
|---|---|---|
| 1 | Frozen champion verified by SHA on every run | Done |
| 2 | Append-only ledger; every earlier row independently verified after a live run | Done (c8db9b3) |
| 3 | Kickoff evidence, reschedule events, timing gate | Done (live) |
| 4 | Payload v2 with the full score grid, provenance and warnings | Done (live) |
| 5 | Every model change pre-registered, with failed experiments kept | Done (E15, E16, E17) |
| 6 | Trial report with proper scores, class-wise calibration and paired challenger and market comparisons | Done |
| 7 | Draw concern investigated with pre-declared rules | Done: not confirmed; monitoring added |
| 8 | Full suite passes | Done (section F) |
| 9 | Decision-time odds captured on scheduled runs | **BLOCKED on secrets** |
| 10 | ≥ 300 paired settled fixtures before any champion or challenger claim | In progress (30) |

Items 1–8 are complete. Item 9 needs only the owner's secrets; the code is built and tested. Item 10 needs time, roughly one Premier League season. ALEA can be presented now as a transparent, audited forecaster whose skill against the market is not yet established, and it may never beat the market. That would be an honest result, not a failure of the project.

## F. Integration evidence

| Item | Evidence |
|---|---|
| Pre-registration | `ed02d3b`, pushed before the experiment script existed |
| Stage 17 PR | `stage17/draw-calibration` (see PR) |
| Full local suite | 366 passed, 3 skipped (local data absent), 452 s |
| Champion on main | `4cfc6108…f022a` (`sha256sum -c SHA256SUMS.txt`: OK) |

## Next action

**The owner adds the `ODDS_API_KEY` and `PAPER_TRIAL_KEY` repository secrets before Friday 11 December's run.** The technical reason: Stage 17 shows that the champion's draw probabilities move with the market's, and that neither can be judged on 30 fixtures. The only test that can separate ALEA from the bookmaker is one made with prices observed at ALEA's own decision time. The 12–14 Dec forecasts are already recorded. Without the keys, the paper-trial decisions for those matches cannot be made, and that evidence is lost for good: it cannot be reconstructed afterwards.
