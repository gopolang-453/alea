# ALEA project state audit (Stage 15, 6 Dec 2026)

This is the state of every component at the **start** of Stage 15 (main `27dd9e2`, with PRs #3 and #6 open), and the status after Stage 15 work. Status values follow the master prompt. A component is never marked complete merely because a file exists.

| Component | Location | Start-of-Stage-15 status | Evidence | After Stage 15 |
|---|---|---|---|---|
| Champion v2.4.1 | `alea_predictor_v2_4_1.py` | Complete and verified | SHA `4cfc6108…` unchanged; Stage 9 rerun bit-exact | Complete and verified (unchanged) |
| Dev candidate alea-dc-dev | `dev/alea_predictor_dev.py` | **Broken** — 34-byte placeholder on main (R01) | `ALEA_SOURCE_RESTORATION_REPORT.md` | Implemented and verified in PR #7 (awaiting merge) |
| Data store / openfootball ingestion (Stage 1) | `stages/stage1`, `scripts/fetch_openfootball.py` | Implemented but not verified against an independent source | — | Complete and verified (2,660/2,660 match football-data) |
| Live sources (Wikipedia by revid) | `stages/stage1/live_sources.py` | Implemented but not verified | — | Complete and verified (exact replay E15-01) |
| Exact markets (Stage 2) | `stages/stage2`, champion `exact_markets` | Complete and verified | tests | Complete and verified |
| Team features / Elo (Stage 3) | `stages/stage3` | Complete and verified (challengers only) | tests | unchanged |
| xG, players, context (Stages 4–6) | `stages/stage4..6` | Blocked by unavailable information (scaffolding tested) | STATUS.md files | Blocked |
| Ensemble (Stage 7) | `stages/stage7` | Implemented but not verified (no gain shown) | — | Incomplete: stacking with the market shows no gain (E15-16) |
| Calibration (Stage 8) | `stages/stage8` | Complete and verified (gated off) | Stage 9 report | Complete and verified (E15-13 confirms off) |
| Walk-forward backtest (Stage 9) | `scripts/run_stage9_mle_backtest.py` | Complete and verified | committed results | Complete and verified (bit-exact) |
| Market comparison | `scripts/compare_vs_market.py` | Implemented but not verified for timing fairness (A06) | — | Complete and verified (early and closing, 4 de-vig methods) |
| Champion registry / comparison (Stage 10) | `stages/stage10` | Complete and verified | tests | unchanged |
| Read-only API / web (Stage 11) | `stages/stage11`, `scripts/serve_api.py` | Implemented but not verified against the real ledger | — | Verified locally; public deployment **blocked** (R09) |
| Ledger ops / reliability (Stage 12) | `stages/stage12` | Complete and verified | tests, recovery drill | unchanged; history audit added (R04) |
| Automation (Stage 13) | `.github/workflows`, `stages/stage13` | Complete and verified (weekly forecast runs) | 5 ledger runs | unchanged |
| Prospective ledger | branch `prospective-ledger` | Implemented but not verified independently | — | Complete and verified (git-history audit, exact replay); gaps R05, R06 |
| Stage 14 diagnosis A01–A08 | PR #6 | Implemented but not verified | — | All eight verified or resolved (`ALEA_REPAIR_REGISTER.md`) |
| Tests / CI | `tests`, `dev/tests`, CI | **Broken in part** — dev tests not collected (R03), one never-failing test (R02) | — | Fixed (PR #7); 17 Stage 15 tests added |

## Progress register

| Stage | Result | Status |
|---|---|---|
| 1 State audit | This document | Done |
| 2 Source restoration | PR #7; R08 unrecoverable | Done |
| 3 Stage 14 findings A–E | `ALEA_REPAIR_REGISTER.md`, E15-01 | Done |
| 4 Data pipeline | `ALEA_DATA_PIPELINE_AUDIT.md` | Done |
| 5 Feature lineage | `ALEA_FEATURE_LINEAGE_REPORT.md` | Done |
| 6 Temporal leakage | `ALEA_TEMPORAL_LEAKAGE_REPORT.md`, L01–L05 | Done |
| 7 Mathematics (DC, Shin) | `ALEA_MATHEMATICAL_AUDIT.md` | Done |
| 8 Market gap | `ALEA_MARKET_INFORMATION_GAP_REPORT.md` | Done |
| 9 Baseline reproduction | `ALEA_BASELINE_REPRODUCTION_REPORT.md` | Done |
| 10 Calibration | `ALEA_CALIBRATION_REPORT.md` | Done |
| 11 Experiments | `ALEA_EXPERIMENT_REGISTER.md` (E15-01…23, V00–V16, S1–S6) | Done |
| 12 Malliavin | `ALEA_MALLIAVIN_RESEARCH_REPORT.md` | Done |
| 13 Ledger | `ALEA_PREDICTION_LEDGER_AUDIT.md` | Done (R05, R06 outstanding) |
| 14 Reliability | `ALEA_STATISTICAL_RELIABILITY_REPORT.md` | Done |
| 15 App | API verified locally | Done; deployment blocked (R09) |
| 16 Repairs | `ALEA_REPAIR_REGISTER.md` | Done |
| 17 Selection and QA | `ALEA_FINAL_TECHNICAL_REPORT.md` | Done |
