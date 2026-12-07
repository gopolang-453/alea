# ALEA: Operational Readiness and Real-Match Paper Trial

Date: 7 December 2026. Branch: `ops/paper-trial-readiness` (draft PR #14, not merged). Everything below was checked against the code, the ledger database and the GitHub Actions logs, not against README text.

## Decision

**GO for A (core live forecasting paper trial)**, on one condition: the owner should merge PR #14 before the weekend of 12–14 December. **NO-GO / BLOCKED for B, C and D** until the owner adds the secrets. No real-money betting is enabled, and none is recommended.

## Verified status

Status levels: implemented < tested < operational (has run successfully on real data in GitHub Actions); blocked means it cannot run without owner action.

| Component | Verified status | Outstanding work |
|---|---|---|
| Frozen champion | Operational. `sha256sum -c SHA256SUMS.txt` OK; `alea_predictor_v2_4_1.py` = `4cfc6108…f022a`, identical to main; ξ = 0.0018 and reg = 1.0 in the registry and in every v2 payload | None |
| Fixture ingestion | Operational. OpenFootball CC0, plus Wikipedia club pages for kickoff times; 24 fixture events (moves) recorded on 6 Dec | Independent second source (D) is blocked |
| Forecast generation | Operational. 10 forecasts for 12–14 Dec made at 2026-12-06 19:15:22Z | None |
| Prediction ledger | Operational. Append-only triggers on every table; old rows byte-identical across runs; commit gate passes | None |
| Settlement | Operational, but with a defect on main (fixed in PR #14, see below) | Merge PR #14 |
| Scheduled workflows | Operational. Scheduled runs succeeded on 27 Nov, 2 Dec and 4 Dec, but started 8–19 h late (GitHub queueing) | Next run is Tue 8 Dec 05:23 UTC, not yet observed |
| Odds collection (B) | Implemented and tested; blocked | `ODDS_API_KEY` |
| Encrypted paper trial (C) | Implemented and tested; blocked | `PAPER_TRIAL_KEY` |
| Independent fixture status (D) | Implemented and tested; blocked | `FOOTBALL_DATA_ORG_TOKEN` |
| Performance reporting | Operational. Per-run `report.md` and evaluation; trial report in `results/readiness/` | None |
| Error recovery | Tested. Stage 12 drill 17/17 passes in CI, including backup, restore and intentional corruption; source timeout fails closed (new test) | None |

`gh secret list` returns no secrets, so B, C and D are reported as BLOCKED. Nothing in them is faked: the workflow prints "paper trial BLOCKED" and logs `football_data_org_unavailable`.

## Defects found and fixed (PR #14)

1. **A live score could be settled as the final result.** Settlement accepted any score in the Wikipedia results table without checking that the match had finished. On 6 Dec, Tottenham v Arsenal (kickoff 16:30 UTC) was settled from revision 1389954490, saved at 18:25:27Z, which is 115 minutes after kickoff. The 1-1 score was in fact final ([Sky Sports](https://www.skysports.com/football/tottenham-hotspur-vs-arsenal/report/7511431378848325232)), so no ledger record is wrong, but the design allowed this.
   - Fix: `settlement_gate()` in `stages/stage16/fixture_timing.py`. It never settles postponed, cancelled or abandoned matches. It requires now ≥ latest plausible kickoff + 150 min, and that the results revision is ≥ latest kickoff + 120 min. Deferred matches are logged and settle on a later run.
   - Regression test: `tests/test_stage18_settlement_gate.py` fails 10/10 against the old code and passes with the fix.
2. **Already-settled matches counted as deferred.** The branch dry run (47812374428) showed that the first version of the fix listed the already-settled Tottenham v Arsenal as "deferred". Fixed: settled matches are skipped without being re-observed. Test added.

Additions (no model change):
- `scripts/audit_forecasts.py` independently recomputes every forecast from its stored score matrix and now runs inside the workflow commit gate.
- The per-run report now opens with an "ALEA LIVE FORECAST REPORT" table.

## Independent verification of forecasts and results

For the 10 v2 forecasts in ledger `c8db9b3`:

| Check | Result |
|---|---|
| H + D + A = 1 | max error 2.2e-16 |
| Score matrix + declared tail = 1 | tail ≤ 7.5e-14 for the matrix up to 15 goals |
| H/D/A vs matrix aggregation | max difference 2.3e-9 |
| xG vs matrix means | max difference 3.7e-8 |
| Top-5 scorelines | identical to the 5 largest matrix cells |
| Created before kickoff | all created 19:15:22Z on 6 Dec; minimum lead 140 h |
| Audit over the whole ledger | 40 champion rows (30 legacy rows without a matrix) and 90 challenger rows: 0 failures |

Settled results: all 30 agree with an independent source.
- 20 matches agree with [football-data.co.uk](https://www.football-data.co.uk/mmz4281/2627/E0.csv).
- The 10 matches from 5–6 Dec agree with the [World in Sport weekend round-up](https://worldinsport.com/premier-league-weekend-round-up-5-6-december-2026/).

## First valid prospective forecast run

Run [47690248380](https://github.com/gopolang-453/alea/actions/runs/47690248380) on main published [prospective-ledger](https://github.com/gopolang-453/alea/tree/prospective-ledger) `c8db9b3`.

| Fixture | Kickoff UTC | Lead h | H / D / A | xG | Top score |
|---|---|---|---|---|---|
| Ipswich v Newcastle | 12 Dec 15:00 | 140 | 0.226 / 0.229 / 0.545 | 1.25 / 2.02 | 1-1 |
| Liverpool v Leeds | 12 Dec 15:00 | 140 | 0.559 / 0.242 / 0.199 | 1.86 / 1.03 | 1-1 |
| Fulham v Brentford | 12 Dec 15:00 | 140 | 0.330 / 0.279 / 0.392 | 1.26 / 1.40 | 1-1 |
| Man City v Chelsea | 12 Dec 17:30 | 142 | 0.623 / 0.208 / 0.170 | 2.23 / 1.10 | 2-1 |
| Sunderland v Forest | 13 Dec 14:00 | 163 | 0.338 / 0.321 / 0.341 | 1.04 / 1.05 | 1-1 |
| Brighton v Everton | 13 Dec 14:00 | 163 | 0.523 / 0.272 / 0.205 | 1.57 / 0.89 | 1-1 |
| Arsenal v Bournemouth | 13 Dec 14:00 | 163 | 0.633 / 0.229 / 0.138 | 1.91 / 0.78 | 2-0 |
| Coventry v Aston Villa | 13 Dec 16:30 | 165 | 0.264 / 0.240 / 0.496 | 1.34 / 1.89 | 1-1 |
| Crystal Palace v Man Utd | 13 Dec 19:00 | 168 | 0.353 / 0.257 / 0.389 | 1.48 / 1.57 | 1-1 |
| Hull v Tottenham | 14 Dec 20:00 | 193 | 0.493 / 0.279 / 0.227 | 1.50 / 0.94 | 1-1 |

Branch dry runs [47812374428](https://github.com/gopolang-453/alea/actions/runs/47812374428) and [47814033888](https://github.com/gopolang-453/alea/actions/runs/47814033888) (after defect 2 was fixed: 0 deferred, 0 settled) succeeded on real data:
- commit gate passed and the forecast audit found 0 failures;
- the 10 forecasts above were recognised as already in the ledger, and nothing was rewritten.

## Performance so far

Ledger `c8db9b3`, n = 30 settled; full report in `results/readiness/paper_trial_performance.md`.

| Measure | Value |
|---|---|
| Log-loss | 1.045 [0.914, 1.165] |
| Brier | 0.630 |
| RPS | 0.189 |
| Accuracy | 10/30 |
| Recall H / D / A | 0.82 / 0.00 / 0.14 |
| Draws | 12 observed vs 7.7 expected (two-sided p = 0.12; alarm not raised) |
| ECE | 0.068 |
| xG MAE total goals | 0.99 (n = 20) |
| Top-1 / top-5 scoreline hit rate | 0.25 / 0.70 (n = 20) |
| Challengers vs champion (n = 30) | +0.034 and +0.074 log-loss (both worse) |

- Market comparison: blocked at decision time. The football-data odds were posted after the forecasts were made, so they are not a fair comparison and are not treated as evidence.
- The 300 paired-fixture gate stays. After it is reached, a log-loss difference of 0.005 needs about 920 pairs to detect, plus decision-time odds (B) before any betting claim can be made. No superiority claim is made.

## Tests

`python -m pytest -q -p no:cacheprovider` on the branch gives **387 passed, 3 skipped** (the 3 skips need a local private data store). Before this work the count was 366 passed.

New test files:
- `tests/test_stage18_settlement_gate.py` (11 tests):
  - live score in progress;
  - revision before full time;
  - postponed / cancelled / abandoned;
  - kickoff moved later;
  - no revision time;
  - source timeout fails closed, then recovers;
  - no duplicate settlement.
- `tests/test_stage18_forecast_audit.py` (10 tests): each type of corruption is detected.

Existing tests already cover the rest of the listed failure modes:
- empty forecast window;
- duplicates;
- conflicting sources and kickoffs;
- invalid results;
- interrupted run followed by a rerun;
- idempotent reruns;
- missing key or token;
- backup, restore and corruption.

## Owner steps

1. Review PR #14 and merge it before Sat 12 Dec. Until then, a late-starting run during a match could settle a live score.
2. Optional: add the secrets in GitHub → Settings → Secrets and variables → Actions:
   - `ODDS_API_KEY` unblocks B;
   - `PAPER_TRIAL_KEY` (a long random string kept offline) unblocks C;
   - `FOOTBALL_DATA_ORG_TOKEN` unblocks D.
3. After merging, check that the Tue 15 Dec run settles the 12–14 Dec round and that its report shows the new table.
