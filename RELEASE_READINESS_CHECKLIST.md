# ALEA release-readiness checklist

**Status date:** 7 December 2026  
**Current main:** Stage 17 merged (commit `88a2a55740278f4240b321e3d2f370aed5849a3b`)  
**Purpose:** Current operational and evidence status. This replaces the 24 November checklist, which predates Stages 16–17 and must not be used as the current status.

## Executive status

ALEA is an operational, auditable experimental forecasting system. The frozen champion and prospective ledger are functioning, and Stages 16–17 added live forecast/settlement controls, recovery checks and a draw-calibration investigation. **ALEA has not demonstrated that it beats the bookmaker or is profitable.** It is not approved for real-money betting and is not a public production service.

| Area | Current status | Evidence / remaining gate |
|---|---|---|
| Frozen champion | **Complete; unchanged** | v2.4.1, SHA-256 `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a`; ξ=0.0018, reg=1.0 |
| Stage 16 live workflow | **Operational in GitHub Actions** | First live run completed; forecast and ledger workflow succeeded. Continue monitoring scheduled runs and coverage |
| Prospective ledger | **Live, append-only controls exercised** | 30 settled champion forecasts and 10 pending at the Stage 17 report snapshot; recovery drill 17/17 |
| Forecast payload | **Implemented and checked** | Full score grid, provenance and warnings; score-grid aggregation agreed with 1X2 within 2.3e-9 in the reported live sample |
| Stage 17 draw investigation | **Complete; no correction accepted** | Four pre-registered corrections rejected; champion unchanged. Monitor the pre-declared draw alarm; an alarm triggers investigation, not an automatic change |
| Test suite | **Passing in CI** | Stage 17 report records 366 passed, 3 skipped; merge workflow for Stage 17 succeeded |
| Prospective evidence | **Insufficient for model-selection claims** | 30 settled fixtures; minimum 300 paired settled fixtures remains the project gate |
| Decision-time odds paper trial | **Blocked on owner secrets** | Code is implemented; `ODDS_API_KEY` and `PAPER_TRIAL_KEY` are not configured |
| Second kickoff/status source | **Blocked on owner secret** | `FOOTBALL_DATA_ORG_TOKEN` not configured |
| Public API/web deployment | **Not deployed** | Hosting choice, credentials, operational monitoring and real Safari/iPhone validation remain |
| Rich football features | **Not production-ready** | Licensed, timestamped xG/shots, injuries, lineups and context sources not yet secured |
| Real-money betting | **Not authorised / not justified** | Historical paper backtest negative; prospective paper evidence invalid until odds are captured at decision time; requires owner approval |
| Commercial release | **Not cleared** | Licensing/legal review and remaining release gates required |

## Model and performance evidence

### Frozen model

- Champion: `alea_predictor_v2_4_1.py`
- SHA-256: `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a`
- Dixon–Coles ξ = 0.0018; regularisation = 1.0.
- Stage 17 did not change the champion or register a draw-adjustment challenger.

### Prospective sample at Stage 17 report snapshot

30 settled fixtures:

| Metric | Result |
|---|---:|
| Log-loss | 1.045 |
| Brier score | 0.630 |
| Ranked probability score | 0.189 |
| Accuracy | 10/30 = 33.3% |
| Draws observed | 12 |
| Draws expected from forecast probabilities | 7.7 |
| Draws selected as most likely outcome | 0 |

The 0 draw argmax count is **not** the same as predicting zero draw probability. The model assigned non-zero draw probabilities. Historical walk-forward results (2,280 matches) expected 534.6 draws and observed 537 (23.4% vs 23.6%). Stage 17 found the recent 30-match draw count unusual but not statistically conclusive (reported two-sided p=0.12). Do not add a draw floor or manually tune ρ based on this small sample.

The four pre-registered draw corrections—fixed ρ, draw-probability shift, Platt scaling and a draw floor—were rejected under the stated validation rules. The draw floor significantly worsened validation log-loss.

### Market and betting evidence

- Stage 17 compared 20 fixtures with available early/closing Bet365 odds. The confidence intervals for champion-minus-market log-loss included zero; this is inconclusive, not evidence ALEA beats the market.
- Those odds were not all observed at ALEA's own decision time. The prospective 13-bet paper record used prices published after forecasts and is explicitly **INVALID** as a decision-time trial.
- Historical rule backtest: 1,552 bets, ROI −0.064 (95% CI −0.154 to +0.036); 2025–26 holdout ROI −0.101 (95% CI −0.332 to +0.157); de-vigged CLV was negative.
- Do not place real-money bets using ALEA. A valid prospective paper trial requires timestamped odds captured before the forecast decision, enough settled observations, and explicit owner approval before any change in use.

## Current blockers and owner actions

| Priority | Blocker | Required action |
|---|---|---|
| 1 | Decision-time odds paper trial | Add GitHub Actions secret `ODDS_API_KEY` (The Odds API) |
| 1 | Encrypted paper-trial store | Add `PAPER_TRIAL_KEY` as a strong passphrase secret |
| 2 | Independent kickoff/status verification | Add `FOOTBALL_DATA_ORG_TOKEN` |
| 3 | Minimum prospective sample | Continue the append-only trial until at least 300 paired settled fixtures; do not lower the threshold |
| 4 | Scheduled workflow reliability | Check Tuesday/Friday runs, cron lateness, forecast coverage and failures; do not relax the 48-hour minimum lead gate |
| 5 | Public access (optional) | Choose a host, review costs/security, deploy API/web app, then test on a real iPhone/Safari session and establish monitoring |
| 6 | Rich data features | Obtain a licensed source with historical and pre-match availability timestamps before enabling xG, shots, injuries or lineups |
| 7 | Release/legal | Refresh documentation after gates pass; complete licensing/legal review before commercial use |

**Never send API keys or passphrases in chat, commits, issues, or logs.** Add them only through GitHub repository Settings → Secrets and variables → Actions.

## Release decision

**Do not tag or announce ALEA 3.0.0 as a production release yet.** The forecasting pipeline is operating, but decision-time market evidence, the 300-pair prospective gate, public deployment (if public release is intended), and legal/licensing review remain outstanding. A transparent research forecaster is a valid current description; market superiority and profitability are not established.

## Superseded documentation

This checklist supersedes the 24 November 2026 version. In particular, its statements that no real settlement had occurred, the live schedule had not reached `main`, the first live forecast was still pending, and Stage 13 was the latest stage are obsolete. Use the Stage 17 final report and the operations guide for detailed evidence and procedures.
