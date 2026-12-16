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

The importer now supports a reproducible offline build from the committed archive: `python scripts/fetch_openfootball.py --offline --database data/alea_openfootball.sqlite`. The current retrieved 2019-20 raw file contains no dates before the season window, so the date-correction function produced **zero corrections on this copy**. This differs from the earlier Stage 15 audit, which documented 66 corrections in the historical SQLite store. Do not apply those 66 corrections blindly to this newer raw copy: reconcile source revisions and fixture identities first.

The 27 2025-26 bare score arrays are all represented as `[0,0]`, without the documented `score.ft` object. They are ambiguous and are now excluded by the ingestion parser pending independent result verification. They are not silently treated as 0-0 results.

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

1. Rebuild the SQLite store through ALEA's fail-closed data-store layer, applying the 27 verified sidecar overrides and recording them in the import manifest.
2. Reconcile the raw 2019–20 dates against the historical 66-correction manifest/source revision. The original audit claims the manifest was committed, but it has not yet been recovered from the current branch tree.
3. Compare fixture identities, results and the final store fingerprint with the previous audited store.
4. Build the missing adapter for the research evaluation harness. Track 1 also needs each historical champion pre-match lambda H/A value; these values are not present in the raw match files and must be regenerated from the frozen champion on chronological folds.
5. Run and document the walk-forward comparisons only after the data gates pass.

**No model performance results are claimed. The production champion remains frozen.**


## CI and handoff status

A dedicated GitHub Actions workflow was added at `.github/workflows/research-data-validation.yml`. It runs the two parser regression tests and checks the frozen baseline checksum. The GitHub Actions run list returned no run for the workflow commit when checked; therefore CI has **not** been counted as a pass.

A detailed next-agent checklist is committed at `research/draw-mathematical-alternatives/NEXT_AGENT_HANDOFF.md`. It includes the exact test commands, evidence required to reconcile the 66-date discrepancy, the 27 score verification protocol, offline rebuild instructions, and the prerequisites for model evaluation.
