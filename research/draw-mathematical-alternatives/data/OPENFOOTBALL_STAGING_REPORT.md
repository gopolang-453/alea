# OpenFootball source staging and validation report

**Branch:** `research/draw-mathematical-alternatives`  
**Purpose:** source archive and strict parsing preparation. No backtest has been run.

## Source and licence

The seven raw JSON files were copied without modification from the OpenFootball repository:
https://github.com/openfootball/football.json

The source identifies the dataset as CC0 1.0 Universal. Source files are archived under `data/raw/openfootball/`.

## Retrieved source inventory

| Season | Fixture rows | Documented `score.ft` results | Bare score arrays excluded |
|---|---:|---:|---:|
| 2019-20 | 380 | 380 | 0 |
| 2020-21 | 380 | 380 | 0 |
| 2021-22 | 380 | 380 | 0 |
| 2022-23 | 380 | 380 | 0 |
| 2023-24 | 380 | 380 | 0 |
| 2024-25 | 380 | 380 | 0 |
| 2025-26 | 380 | 353 | 27 |
| **Total** | **2,660** | **2,633** | **27** |

The importer now supports a reproducible offline build from the committed archive: `python scripts/fetch_openfootball.py --offline --database data/alea_openfootball.sqlite`. The current retrieved 2019-20 raw file contains no dates before the season window, so the date-correction function produces **zero corrections on this copy**. The final rebuilt 2,660-row DataStore now exactly matches the historical Stage 15 fingerprint `37afdac1f532b27ec0009e1c754957b400a380f816b4e48adc23f165cf746f9b`. The older audit's 66 corrections are therefore not to be reapplied to this already-correct current copy; see `reports/2019_20_DATE_RECONCILIATION_REPORT.md`.

The 27 2025-26 bare score arrays are all represented as `[0,0]`, without the documented `score.ft` object. All 27 were independently matched by exact date and team identity to the dated 2025–26 results archive and recorded in an evidence-backed sidecar. The importer now applies these overrides only after exact fixture/raw-value validation; the raw archive remains unchanged.

## Parser hardening committed

`scripts/fetch_openfootball.py` now:
- includes all seven seasons in its default import list;
- records and excludes ambiguous bare score arrays in each season manifest;
- retains the explicit 2019-20 date-window correction rule and records any corrections.

Regression tests were added in `tests/test_fetch_openfootball.py` for ambiguous-score exclusion and the observed date-correction rule.

## Current validation from the archived raw files

- 2,633 rows have the documented full-time score structure.
- All 2,633 have non-negative integer full-time scores.
- All 2,633 fixture keys are unique after applying the current parser's date rule.
- No duplicate fixture keys or self-matches were observed in the staged rows.
- 27 score records remain ambiguous in the immutable raw JSON, but all 27 have now been independently matched to a dated 2025–26 results archive and recorded as evidence-backed 0–0 overrides. See `OPENFOOTBALL_27_FIXTURE_VERIFICATION.md` and `2025-26.verified_score_overrides.json`. The parser supports strict fixture-keyed override application; the final SQLite rebuild using these overrides is still pending.

These are source-structure checks performed against the archived JSON. They are **not** a substitute for the prior Stage 15 cross-source validation, and no claim is made that the historical SQLite fingerprint has been reproduced.

## Remaining work before model evaluation

1. The final SQLite rebuild and integrity checks have passed; see `reports/SQLITE_DATASET_REBUILD_AND_VALIDATION.md`.
2. The historical 66-date concern is resolved at the DataStore content level by an exact fingerprint match. The original individual correction manifest remains unavailable.
3. Build the concrete research adapter and connect it to chronological champion lambda generation.
4. Run and document the walk-forward comparisons only after the adapter has leakage tests and reproducibility checks.

**No model performance results are claimed. The production champion remains frozen.**


## CI and handoff status

A dedicated GitHub Actions workflow was added at `.github/workflows/research-data-validation.yml`. It runs the two parser regression tests and checks the frozen baseline checksum. The GitHub Actions run list returned no run for the workflow commit when checked; therefore CI has **not** been counted as a pass.

A detailed next-agent checklist is committed at `research/draw-mathematical-alternatives/NEXT_AGENT_HANDOFF.md`. It includes the exact test commands, evidence required to reconcile the 66-date discrepancy, the 27 score verification protocol, offline rebuild instructions, and the prerequisites for model evaluation.
