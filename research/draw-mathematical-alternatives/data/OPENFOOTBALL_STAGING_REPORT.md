# OpenFootball source staging report

**Branch:** `research/draw-mathematical-alternatives`  
**Purpose:** raw source archive for research; not yet a validated training database.

## Source and licence

Copied without modification from https://github.com/openfootball/football.json, using its raw season files. The source repository identifies the data as CC0 1.0 Universal (public-domain dedication): https://github.com/openfootball/football.json/blob/master/LICENSE.md.

## Inventory at retrieval

| Season | Fixture rows | Documented full-time results | Ambiguous bare [0,0] fields |
|---|---:|---:|---:|
| 2019-20 | 380 | 380 | 0 |
| 2020-21 | 380 | 380 | 0 |
| 2021-22 | 380 | 380 | 0 |
| 2022-23 | 380 | 380 | 0 |
| 2023-24 | 380 | 380 | 0 |
| 2024-25 | 380 | 380 | 0 |
| 2025-26 | 380 | 353 | 27 |

Total: 2,660 fixture rows across seven seasons. The 2025-26 source contains 353 results in the documented `score.ft` structure and 27 bare `[0,0]` arrays. Those 27 records are not accepted as confirmed 0-0 results; they require independent verification.

## Validation still required

1. Apply ALEA-A01's documented 66-date correction to the 2019-20 post-restart rows. These raw files are deliberately unmodified.
2. Resolve the 27 ambiguous 2025-26 score arrays against an independent authoritative source.
3. Apply ALEA team-name canonicalisation and fail-closed validation.
4. Verify unique fixtures, no self-matches, no missing final scores, and correct season assignment.
5. Reconcile against the previous audit's independent cross-check and reproduce the expected store fingerprint if possible.

## Backtesting limitation

These files are raw JSON, not the missing `data/alea_openfootball.sqlite` store. The champion's per-match pre-kickoff expected-goal values (lambda H/A) were never archived in GitHub and must be regenerated with the frozen champion using the exact chronological folds. The research branch's data adapter and Track 1/Track 2 execution are still outstanding.

No backtest has been run and no performance result is claimed by this data-staging work.
