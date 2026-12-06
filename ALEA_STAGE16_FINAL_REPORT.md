# ALEA Stage 16 — final report

Outstanding repairs, prospective validation, prediction performance and controlled betting readiness. Prepared 6 December 2026.

## A. Executive summary

- **The champion is unchanged.** `alea_predictor_v2_4_1.py`, SHA-256 `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a`, ξ=0.0018, shrinkage 1.0. Its decay, calibration, ratings and Dixon-Coles structure are untouched, and the shrinkage-zero guard is kept.
- **R05 (kickoff times and reschedules) and R06 (payload) are repaired.** They are verified locally, in a dry run, and in the first live run with the Stage 16 code ([run 47690248380](https://github.com/gopolang-453/alea/actions/runs/47690248380), 6 Dec 19:15 UTC). That run published `prospective-ledger` `c8db9b3`: 24 `RESCHEDULED` events, 10 forecast decisions, and 10 v2 forecasts for the 12–14 Dec round, all with verified kickoffs. All 90 earlier forecast rows and 20 outcome rows are byte-identical to `76cf1c4` (checked independently, not only by the workflow gate).
- **A more serious defect was found and fixed (R11).** Any run with no fixture in the forecast window (an international break, or a settle-only run) crashed after settlement. It was reproduced on main (exit 1). Two smaller robustness and reporting defects (R12, R13) were also fixed.
- **Prospective trial (ledger `c8db9b3`):** 40 champion forecasts, 30 settled, 10 pending, none missing, none edited. The champion's log-loss is 1.045 [0.914, 1.165] (it was 0.992 on the first 20) and it beats both recorded challengers on identical fixtures. Against the early market on the 20 fixtures football-data.co.uk has published so far, the gap is −0.046 [−0.128, +0.033], so **no superiority claim is possible**. About 920 paired fixtures are needed to detect a 0.005 difference.
- **Betting readiness: not ready, and no real money.** The pre-declared paper rule loses at every threshold on 2,280 historical matches (ROI −0.064 [−0.154, +0.036] at the declared edge; holdout −0.101 [−0.332, +0.157]), and its de-vigged CLV is negative (−0.039). Consistent with Stage 15, the champion carries no information beyond the market. The prospective paper trial is built, but valid records need odds captured at decision time, which ALEA does not yet collect.
- **V14 (shots) is BLOCKED** because no licensed shot source exists. It is prepared as a shadow challenger, and the code refuses to run it.
- **Continuation (same day):** R14 was pre-registered (commit `bb96234`, before any run) and accepted only as a **shadow challenger** (`promoted_offset_d005_k10`). It makes a validation gain of −0.0013 LL [−0.0022, −0.0006], n=760, and a neutral 2025-26 result of +0.0005 [−0.0005, +0.0013], n=380. Decision-time odds capture, the automated paper trial and the football-data.org second kickoff source are implemented and tested, but they are **BLOCKED on owner secrets** (`ODDS_API_KEY`, `PAPER_TRIAL_KEY`, `FOOTBALL_DATA_ORG_TOKEN`). Cron lateness was mitigated (R16) and the paper-rule declaration timing documented (R15). The suite had 346 passing tests and 3 skips at the continuation. A re-run on main `bd2e66f` (6 Dec) gave **354 passed, 3 skipped** in 456 s.

## B. Integration

| Item | Evidence |
|---|---|
| PR #7 (Stage 15 dev restoration) | Merged to main as `cb9c87a` |
| PR #8 (Stage 15 findings) | Merged to main as `dd2bcf3` |
| Champion fingerprint on main | `4cfc6108…f022a`, verified by `verify_champion` (it runs on every pipeline start) |
| Full suite on `dd2bcf3` | 293 passed in 485 s |
| Stage 16 PR | [#9](https://github.com/gopolang-453/alea/pull/9), merged as `7a112aa`; CI `tests` and `api-container` green ([run 47682733362](https://github.com/gopolang-453/alea/actions/runs/47682733362)); 334 tests pass locally |
| Champion on main after merge | SHA-256 `4cfc6108…f022a`, unchanged |
| End-to-end dry run on main | [Run 47683495960](https://github.com/gopolang-453/alea/actions/runs/47683495960) (`dry_run=true`) succeeded. It fetched all 20 club pages, recorded 1,027 schedule observations and 24 `RESCHEDULED` events, settled 9 results, made 10 v2 forecasts with 10 decision records, and gave timing verification of 28 verified, 2 unverified and 0 violations. The commit gate passed with every pre-existing row preserved, and the commit was skipped as designed. The published `prospective-ledger` is still `76cf1c4`. |
| First live run, Stage 16 code | [Run 47690248380](https://github.com/gopolang-453/alea/actions/runs/47690248380) (manual dispatch, `dry_run=false`) succeeded. It published `prospective-ledger` `c8db9b3` with ledger fingerprint `8505ed7b…`. Rows went from 30 to 40 predictions, 60 to 90 challenger predictions, 20 to 30 outcomes, 0 to 24 fixture events, 0 to 10 forecast decisions and 0 to 1 data-quality warning (Liverpool–Sunderland club pages disagree on 19:30 vs 20:00; football-data.co.uk later shows 19:30, the earlier time the gate used). An independent comparison with `76cf1c4` found every earlier row preserved exactly. All 10 v2 rows have `payload_schema_version: 2`, champion SHA `4cfc6108…`, market `available: false`, and score grids that match the 1X2 probabilities within 2.3e-9. Each was predicted before its kickoff. The recovery drill passed 17/17 checks; its "file is not a database" log lines are its intentional corruption tests |
| Still open | PRs #6 and #3 (drafts by earlier stages); not touched |

## C. Repairs

| ID | Problem | Fix | Verification | Status |
|---|---|---|---|---|
| R05 | Listed date at 15:00 used as kickoff; reschedules undetected | Kickoff evidence from the Wikipedia club-season articles for all 20 clubs (CC BY-SA 4.0, revision IDs recorded); append-only `schedule_observations`; `RESCHEDULED`/`POSTPONED`/`CANCELLED` events with the fixture key unchanged; gate on the earliest plausible kickoff; unverifiable timing gives a `forecast_decisions` row and no forecast; listed times are never called observed (`kickoff_basis`) | 19 tests, including postponed, rescheduled, cancelled and unchanged fixtures. Played kickoffs agree with football-data.co.uk for 129/129 matches. The 12–14 Dec round is gated on the earliest plausible kickoff (the 12 Dec listing) while storing the club-page kickoff (for example, Hull–Tottenham on 14 Dec at 20:00 UTC). Of the 30 ledger forecasts, 28 were made before the verified kickoff (minimum lead 77.4 h) and 2 are unverified (Liverpool–Sunderland pages disagree; Tottenham–Arsenal moved and is not yet played); 0 violations. 24 historical reschedules will be recorded as events | Completed and verified (locally); live from 8 Dec |
| R06 | Payload lacked xG, the score grid, odds and warnings | `payload_schema_version: 2` with every field in section 5. Market is `unavailable`, never invented. Old rows read as v1 and are not back-filled | 12 tests: v1/v2 replay and settlement, a repeat forecast cannot replace an earlier one, score grid consistent with 1X2 within truncation | Completed and verified |
| R11 | Empty forecast window crashes the run (pandas empty-list mask) | Boolean-array masks | Regression test; reproduced on main | Fixed |
| R12 | Club-page fetch failure aborts the run | Logged error, no stale snapshot, conservative fallback gate | Pipeline tests | Fixed |
| R13 | Week-block CI degenerate with 2 weeks | Blocks only with ≥ 8 weeks; else IID, labelled | Unit test | Fixed |
| R14 | Promoted teams overrated early in the season (P(win) 0.256 model, 0.232 market, 0.192 observed; n=151) | Champion not changed. Pre-registered challenger (`experiments/stage16/R14_PREREGISTRATION.json`, committed `bb96234` before running): log-odds offset δ against promoted teams, decaying over K matches. Tuned on the early seasons only, selected δ=0.05, K=10 | Validation n=760: ΔLL −0.00134 [−0.0022, −0.00062]; promoted-team matches n=216: −0.0047 [−0.0078, −0.0022]; 2025-26 n=380: +0.00046 [−0.00045, +0.00133] (not better). `results/stage16/r14_promoted_offset.json`; 7 tests | **Shadow challenger only** (E16-07). Registered as active; inert in 2026-27 because promoted teams have played more than K=10 games. Not a replacement candidate |
| R15 | Paper rule `declared_at` (18:30Z) post-dates its commit (18:01Z) and shares a commit with the backtest | Rule file left byte-identical; the historical backtest is documented as **non-blind** | Commit `c7e6399` | Documented; prospective decisions unaffected |
| R16 | Scheduled runs started 8–19 h late (runs 46029161502, 46786592449, 47351077020) | Off-peak crons `23 5 * * 2,5` plus retries at `47 15 * * 2,5`; the pipeline is idempotent | Workflow YAML; pipeline tests | Mitigated; confirm on 8 Dec |

Other integrity checks (section 11): promoted and missing teams use the league-average prior from the mean of exp(strength), flagged `prior_only_team`. This affects 8 of 2,280 historical rows and none of the 2026-27 ledger rows, because Coventry, Hull and Ipswich already had 2026-27 data by late November. Training cutoffs are strict, and observed and assumed timestamps are distinguished.

## D. Prospective evaluation

Official ledger (`prospective-ledger` c8db9b3, fingerprint `8505ed7b582d48a2`). Report: `results/stage16/trial_official_ledger_c8db9b3.md`. The earlier 20-fixture report (`trial_official_ledger.md`, ledger 76cf1c4) is kept unchanged.

| Item | Value |
|---|---|
| Champion forecasts recorded | 40 |
| Settled / pending / missing | 30 / 10 / 0 |
| Champion log-loss, Brier, RPS | 1.0452 [0.914, 1.165], 0.630 [0.536, 0.716], 0.189 [0.156, 0.225] |
| Accuracy; H/D/A recall | 0.333 [0.167, 0.500]; H 0.82, D 0.00, A 0.14 (12 of the 30 were draws; the model never made a draw its most likely outcome) |
| ECE | 0.068 |
| xG MAE (n=20); top-1 scoreline hit | total goals 0.99; 0.25 (model expected 0.12); top-5 hit 0.70 |
| Exact-score log-loss | not yet available (first v2 rows settle 12–14 Dec) |
| Challenger `dc_elo_equal_average` minus champion | +0.034 [+0.011, +0.056] |
| Challenger `elo_ordered_logit` minus champion | +0.074 [+0.026, +0.122] |
| Challenger R14 shadow | first rows recorded for 12–14 Dec; none settled yet |
| Champion minus early market (n=20, aggregates only) | −0.046 [−0.128, +0.033] |
| Champion minus closing market (n=20) | −0.035 [−0.112, +0.043] |
| Timing | 29 verified, 11 unverified (10 not yet played, plus Liverpool–Sunderland), 0 violations |

The market rows cover 20 fixtures because football-data.co.uk had not yet published the 5–6 Dec round when this report was generated. The comparison is still made on identical fixtures.

All intervals are IID per match because only 2 ISO weeks exist (R13). A local preview that also settles the 5–6 Dec results (n=29; `trial_preview_settled_29.md`, not the published ledger) gives LL 1.034 [0.904, 1.154]. That is a reminder of how much one round moves these numbers.

Limitations: there is a single competition, the per-team samples are 1–4 matches, and the market odds were collected after ALEA's forecasts (the market knew more). V14 has no prospective rows because it is blocked.

## E. Betting readiness

- **Rule.** `config/paper_trial_rule.json` (sha256 `3a13f7cf…`) was declared before results: highest EV, EV = p×odds − 1 ≥ 0.05, flat 1 unit, one bet per fixture.
- **Infrastructure.** `stages/stage16/paper_trial.py` and `scripts/paper_trial.py` provide a private append-only store. Decisions must come after the forecast and before kickoff, using odds observed at or before the decision; the rule hash is stored, and "no bet" decisions are recorded. 10 tests.
- **Historical backtest** (`results/stage16/paper_backtest.md`):

| Sample | Bets | ROI | 95% CI | Max drawdown | CLV raw | CLV de-vigged |
|---|---|---|---|---|---|---|
| All 2,280 (declared 0.05) | 1,552 | −0.064 | [−0.154, +0.036] | 155.6 u | +0.014 | −0.039 |
| Holdout 2025-26 | 250 | −0.101 | [−0.332, +0.157] | 53.9 u | +0.019 | −0.035 |
| Grid 0 / 0.02 / 0.10 (all) | 1,937 / 1,777 / 1,202 | −0.078 / −0.083 / −0.097 | all include or lie below 0 | | | |

- **Prospective ledger: 13 bets, ROI +0.146 [−0.750, +1.204], labelled INVALID.** The odds post-date the forecasts, and the sample is meaningless at this size.
- **Biases.** ξ was tuned on the development seasons, a single bookmaker is used, and limits are ignored. The model's claimed EV (+0.25) is a winner's-curse artefact.
- **Automated prospective paper trial (continuation).** `stages/stage16/odds_capture.py` (The Odds API v4; uses the provider's `last_update` timestamp, prefers Pinnacle, rejects prices dated in the future, 6 h kickoff match tolerance) and `scripts/paper_trial_auto.py` (decide → closing ≤ 90 min before kickoff → settle; append-only verification; publishes aggregates only) are wired into the workflow. The store is encrypted with AES-256-CBC/PBKDF2 (200,000 iterations) at `paper_trial/store.sqlite.enc`, because the odds are not redistributable. Without `ODDS_API_KEY` and `PAPER_TRIAL_KEY` the step exits **BLOCKED** (code 4) and records nothing. 8 tests.
- **Decision.** Not ready. **Continue the paper trial only**, with decision-time odds. Real money (about R1 per bet) needs a documented paper-trial assessment with positive de-vigged CLV over a pre-agreed sample, plus explicit owner approval. Never raise stakes to recover losses.

## F. Data access

See `docs/STAGE16_DATA_ACCESS.md` for costs, licences, coverage, timestamps and integration effort.

- **Implemented (continuation):** football-data.org v4 client (`stages/stage16/footballdata_org.py`, 8 tests). It is a second independent kickoff and status source that only corroborates the Wikipedia evidence (`+fdorg_agreed` / `fdorg_single`). It refuses `lastUpdated` values later than the run time. Raw data is not written to the public ledger (free-tier terms). Activation is **BLOCKED** on the `FOOTBALL_DATA_ORG_TOKEN` secret. Without it, the run logs `football_data_org_unavailable` and continues.
- **Recommended order:** (1) The Odds API free tier for decision-time and closing odds; (2) football-data.org free tier as a second kickoff and status source; (3) a licensed shot source (football-data.org statistics add-on €15/mo, or TheStatsAPI) to unblock V14; (4) API-Football for injuries and line-ups, as research only.
- No new source is a production input. Each must first pass chronological out-of-sample testing.

## G. Remaining work

**COMPLETED AND VERIFIED**
- PR #7 and #8 merged; champion SHA verified; 293 tests on main.
- R05 kickoff evidence, events, gate and timing verification (local).
- R06 v2 payload.
- R11, R12 and R13 fixed.
- Trial accounting and metrics report.
- Paper-trial rule, store, CLI and backtest.
- V14 registered as blocked.
- Promoted-team audit.
- Data-access survey.
- Workflow passes the club-schedule snapshot.
- R14 pre-registered and evaluated; registered as a shadow challenger (E16-07).
- Odds-capture client, automated paper trial and encrypted store implemented and tested (E16-08).
- football-data.org second-source client implemented and tested (E16-09).
- R15 documented; R16 cron mitigation in place.
- Full suite on main `bd2e66f`: 354 passed, 3 skipped (local data absent), 456 s.

- First live run with the Stage 16 code (run 47690248380, ledger c8db9b3): events, v2 rows and commit gate verified, and earlier rows independently confirmed byte-identical.

**OUTSTANDING BUT ACTIONABLE**
- Re-run the market comparison once football-data.co.uk publishes the 5–6 Dec round (n 20 → 30).
- Confirm the new crons start on time (R16) on 8 and 11 Dec.
- Evaluate the R14 shadow from 2027-28 (inert until then).
- Exact-score log-loss becomes available once v2 rows settle.

**BLOCKED BY EXTERNAL DEPENDENCIES**
- Decision-time odds and the prospective paper trial: the owner must add the `ODDS_API_KEY` (free tier) and `PAPER_TRIAL_KEY` (any strong passphrase) repository secrets.
- football-data.org second kickoff source: the owner must add the `FOOTBALL_DATA_ORG_TOKEN` secret (free registration).
- V14 in production: no licensed shot data.
- Injuries, line-ups and xG features: no licensed source chosen; the owner must decide and pay.
- Real-money test: needs a paper-trial assessment and owner approval.
- Public API deployment (R09): needs a hosting decision or credentials. It is not deployed and this report does not claim otherwise.
- Stage 14 dev-file hash (R08): unrecoverable.

## H. Next action

**The owner adds the three repository secrets: `ODDS_API_KEY`, `PAPER_TRIAL_KEY` and `FOOTBALL_DATA_ORG_TOKEN`.** The technical reason: the decision-time odds pipeline and second kickoff source are built, tested and wired into the scheduled workflow. Without the keys they exit BLOCKED and record nothing. Every remaining question (whether ALEA beats the market prospectively, and whether any bet has positive de-vigged CLV) needs prices observed at ALEA's own decision time. Each scheduled run without them is a fixture round of paper-trial evidence that can never be recovered retrospectively.

## Progress register

| # | Task | Status | Evidence |
|---|---|---|---|
| 1 | Merge PR #7, #8; verify SHA; full suite | Done | main `dd2bcf3`; 293 passed |
| 2 | R05 kickoff/reschedule | Done (local) | 19 tests; 129/129 agreement |
| 3 | R06 payload v2 | Done | 12 tests |
| 4 | V14 shadow | Blocked (licence) | registry `blocked_licence` |
| 5 | Trial accounting and metrics | Done | `results/stage16/trial_official_ledger.md` |
| 6 | Paper betting | Done (backtest); prospective needs odds | 10 tests; `paper_backtest.md` |
| 7 | Data access | Done | `docs/STAGE16_DATA_ACCESS.md` |
| 8 | Integrity audit | Done | R11–R14 |
| 9 | Automation | Live run verified; cron punctuality to confirm 8 and 11 Dec | runs 47683495960 (dry), 47690248380 (live) |
| 10 | Docs and registers | Done | repair and experiment registers |
| 11 | R14 challenger | Shadow only (pre-registered, accepted) | E16-07; `r14_promoted_offset.json` |
| 12 | Decision-time odds and automated paper trial | Built; BLOCKED on secrets | E16-08; 8 tests |
| 13 | football-data.org second source | Built; BLOCKED on token | E16-09; 8 tests |
| 14 | R15 rule timing, R16 cron lateness | Documented / mitigated | repair register |
| 15 | Full suite on main `bd2e66f` | 354 passed, 3 skipped | local run, 6 Dec |
| 16 | First live run with Stage 16 code | Done | run 47690248380; ledger c8db9b3; prior rows byte-identical |
