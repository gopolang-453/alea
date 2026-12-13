# Track 1 Data Unblock Report

**Date:** 2026-12-13  
**Branch:** `research/draw-mathematical-alternatives`  
**Objective:** Make Track 1 (fixed champion λ_H / λ_A, alternative joint distributions) executable.

---

## 1. Search performed

| Location searched | Result |
|-------------------|--------|
| Entire `main` tree (recursive) | No historical match CSVs, no SQLite stores, no cached λ files |
| `.gitignore` | Explicitly excludes `data/`, `results/`, `*.sqlite`, `artifacts/` |
| `ALEA_DATA_PIPELINE_AUDIT.md` | Describes a local store `data/alea_openfootball.sqlite` (2 660 PL matches, fingerprint `37afdac1…`) — **not committed** |
| `STAGE9_BACKTEST_REPORT.md` | States the 1 900-match historical run is **not reproducible from the committed checkout**; CSV files and persistent store were absent |
| `docs/DATA_SOURCES_AND_LICENSING.md` | Confirms raw historical files are git-ignored; only aggregate metrics are published |
| `prospective-ledger` branch | Contains only the 40 prospective forecasts and settlement rows; no historical λ archives |
| Code search for `lambda_h`, `lambda_a`, fold caches, walk-forward archives | Zero committed artifacts |
| Other research / repair / stage branches | No historical data or λ caches found |

---

## 2. What the previous audits used (from committed documentation)

From `ALEA_DATA_PIPELINE_AUDIT.md` and related Stage 9 / Stage 15 reports:

- **Historical matches:** OpenFootball football.json (CC0), seasons 2019-20 … 2025-26, 2 660 Premier League matches after the 66-date correction.
- **Local store (not in git):** `data/alea_openfootball.sqlite`, fingerprint `37afdac1…`.
- **Cross-check source (not in git):** football-data.co.uk `E0.csv` files (personal-use licence only).
- **Champion λ estimates:** Produced on the fly by `alea_predictor_v2_4_1.py` during each walk-forward fold. No archived per-match λ_H / λ_A table was ever committed.

The Stage 9 report itself notes that the original 1 900-match walk-forward is **not reproducible from the committed repository**.

---

## 3. Exact artifacts required to unblock Track 1

To run Track 1 without silently substituting a different data version, the following must be available in a local (or private) environment:

| Artifact | Purpose | Status |
|----------|---------|--------|
| `data/alea_openfootball.sqlite` (or equivalent) with fingerprint `37afdac1…` | Historical matches 2019-20…2025-26, 2 660 rows, 66-date correction applied | **Missing from repository** (git-ignored) |
| Champion pre-match λ_H, λ_A for every test fixture under the original chronological cut-offs | Fixed expected goals for Track 1 | **Never archived**; must be regenerated with the frozen champion |
| Exact fold definitions (calendar-date cut-offs) used in Stage 9 / Stage 15 | Identical fixtures for paired comparison | Documented in principle; concrete fold list not committed |

### Regeneration path (if the SQLite store is recovered)

1. Place the verified store at `data/alea_openfootball.sqlite` (fingerprint must match `37afdac1…`).
2. Using the **frozen** champion (`alea_predictor_v2_4_1.py`, SHA-256 `4cfc6108…f022a`) and the same chronological cut-offs, re-fit on each training window and record the resulting λ_H / λ_A (or attack/defence → λ) for every test match.
3. Write those values into a research-only table or parquet that the `ResearchDataAdapter` can read.
4. **Do not** use any other model, any later code version, or any data that includes the 30 prospective fixtures for fitting.

Only after the above exist can Track 1 produce numerical evidence that is comparable to the original audits.

---

## 4. What is already ready on this research branch

- Candidate A and Candidate B mathematical implementations (hardened).
- Correctness review and unit tests.
- Evaluation harness with the full metric suite and Track 1 / Track 2 interfaces.
- Read-only data-adapter contract (`data/README.md`).
- Experiment register and all research documentation.

Nothing further can be executed until the historical store (or an equivalent verified extract) is supplied outside the git-ignored paths.

---

## 5. Recommendation

1. Recover or re-download the OpenFootball-derived store that carries fingerprint `37afdac1…` and place it under the local (git-ignored) `data/` directory.
2. Regenerate champion λ values with the frozen binary on the original chronological folds.
3. Implement the concrete `ResearchDataAdapter` against that local store.
4. Run Track 1 and record results in the experiment register.

Until those steps are completed in an environment that holds the data, **no numerical Track 1 comparison is possible**. This is a data-availability limitation, not a modelling or design failure.

---

*Champion remains frozen. Production ledger untouched. 30-match prospective sample not used.*
