# SQLite historical dataset rebuild and validation

**Date:** 16 December 2026  
**Branch:** `research/draw-mathematical-alternatives`  
**CI run:** [Research data validation run 10](https://github.com/gopolang-453/alea/actions/runs/49827475514)  
**Commit tested:** `fdd635207365e75f3d7f031f076ca4cf573312eb`

## Build

Command executed in GitHub Actions:

`python scripts/fetch_openfootball.py --offline --database /tmp/alea_openfootball.sqlite`

The importer used the seven committed raw OpenFootball JSON files and the evidence-backed sidecar at `research/draw-mathematical-alternatives/data/2025-26.verified_score_overrides.json`.

Observed importer output:
- 2019–20: 380 results
- 2020–21: 380 results
- 2021–22: 380 results
- 2022–23: 380 results
- 2023–24: 380 results
- 2024–25: 380 results
- 2025–26: 27 verified overrides applied; 380 results imported
- **Total: 2,660 results**

The 27 raw bare score arrays remain unchanged. The importer validates each sidecar entry against raw index, date, home team, away team and original `[0,0]` value before using the verified score. An identity mismatch or unused override fails closed.

## Database checks executed

The same CI job executed:
- SQLite `PRAGMA integrity_check`: `ok`.
- SQLite `PRAGMA foreign_key_check`: 0 errors.
- Result row count: 2,660.
- Duplicate fixture keys: 0.
- Negative goals: 0.
- Self-matches: 0.
- Season counts: 380 in each of the seven seasons.
- Frozen champion checksum verification: all entries in `SHA256SUMS.txt` returned OK.

The validation step completed with `status: PASS`.

## Fingerprint and historical reconciliation

Final DataStore fingerprint:

`37afdac1f532b27ec0009e1c754957b400a380f816b4e48adc23f165cf746f9b`

This exactly matches the historical fingerprint recorded in:
- `ALEA_DATA_PIPELINE_AUDIT.md`
- `results/stage15/repro_v241/report.json`

This resolves the practical 66-date concern for the rebuilt training store: the current archived source plus its current season-date validation and evidence-backed 27-score reconciliation reproduces the exact historical DataStore fingerprint. The current 2019–20 JSON therefore requires zero additional date shifts. The old audit's 66-correction description refers to an earlier source representation/normalisation history; those corrections must not be reapplied to the already-correct current source.

The original per-fixture 66-row correction manifest is still not present in the current branch tree, so its individual historical entries cannot be reproduced as a separate artifact. However, the exact full-store fingerprint match confirms the resulting store contents are identical under ALEA's fingerprint method.

## Storage

The database was generated in CI at `/tmp/alea_openfootball.sqlite` and was not committed as a binary. Rebuild is reproducible from committed raw files, code and the score-override sidecar. This follows the importer policy that raw source files and SQLite databases remain local/generated.

## Test output from the same CI run

- OpenFootball parser tests: **4 passed in 0.87s**.
- Mathematical candidate tests: **21 passed in 1.81s**.
- Offline database build and validation: **passed**.
- Champion checksum: **passed**.

The complete workflow conclusion is **success**.
