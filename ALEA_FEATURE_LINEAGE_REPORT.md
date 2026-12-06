# ALEA feature lineage report (Stage 15)

The matrix traces every feature from its source to its use. A feature is "connected" only if it changes a production (champion) forecast.

## 1. Lineage matrix

| Feature | Source | Ingestion | Timestamp / availability | Used by | Connected to champion? | Tests | Status |
|---|---|---|---|---|---|---|---|
| Match date, teams, FT goals (historical) | openfootball `england/*/1-premierleague.txt` (public domain) | `scripts/fetch_openfootball.py`, which applies the 66-date correction manifest, → `stages/stage1/data_store.py` → `data/alea_openfootball.sqlite` | `available_at` = match day + 1 at 12:00 UTC (convention) | Champion fit, all backtests | **Yes** | stage1 store/alias/regression tests, L01–L03 | Complete and verified |
| Live results 2026-27 | Wikipedia "2026–27 Premier League" results matrix, pinned by revid | `stages/stage1/live_sources.py` → prospective pipeline | revid recorded in the ledger | Live champion fit | **Yes** | `test_live_sources.py`, E15-01 replay | Complete and verified |
| Upcoming fixtures | Committed fixtures file (SHA `bb91f0ab…`) | `scripts/run_prospective_forecast.py` | Listed date only, with no kickoff time (R05) | Live forecasts | **Yes** | `test_prospective_pipeline.py` | Implemented; reschedule handling incomplete (R05) |
| Time-decay weight | Derived from match date | `fit_model` | — | Champion | **Yes** | E15-06/07 | Verified (A04 immaterial) |
| Elo rating | Derived from results | `stages/stage3/team_features.py` → `stages/stage9/candidates.py` | as_of-filtered | Challengers `elo` and `dc_elo` only | No (shadow) | `test_stage3_team_features.py`, stage9 candidate tests | Complete and verified (challenger) |
| Form, head-to-head | Derived from results | `stages/stage3/team_features.py` | as_of-filtered | None | No | stage3 tests | Implemented, not connected |
| xG | None licensed | `stages/stage4/xg_features.py` | as_of-aware | None | No | `test_stage4_5_6_feature_safety.py` | **Blocked by unavailable information** |
| Injuries, line-ups | None licensed | `stages/stage5/player_features.py` | as_of-aware | None | No | same | **Blocked** |
| Rest, congestion, context | Partial (PL fixtures only) | `stages/stage6/context_features.py`; E15-15 | as_of-aware | None | No | same; E15-15 found it harmful | Blocked (needs a full-calendar source) |
| Ensemble | Model outputs | `stages/stage7/ensemble.py` | — | None | No | `test_stage7_ensemble_safety.py` | Implemented, not connected (no proven gain; E15-16) |
| Calibration (temperature) | Out-of-sample forecasts | `stages/stage8/calibration.py` | Fitted on earlier rows | Reported only, gated off | No | `test_stage8_calibration.py`, E15-13 | Complete and verified (correctly off) |
| Shots, shots on target | football-data `HS/AS/HST/AST` (personal-use licence) | Local `data/private/odds/` only; `harness.join_odds` | Post-match statistics, used only for rows before the cutoff | Experiments V08–V16 | No | harness checks | Research only; **production blocked by licence** |
| Market odds (early and closing) | football-data (personal-use licence) | `scripts/compare_vs_market.py`, `exp_market_devig.py` | Early = Tue/Fri; closing = kickoff | Benchmark only, never a model input | No | `test_compare_vs_market.py`, L05 | Complete and verified (benchmark) |

## 2. Findings

* The champion uses **only dates, teams and final scores**. That is the root of the information gap to the market.
* Stages 3–8 are real, tested code. Except for Elo (challengers) and calibration (correctly disabled), they are **not connected**. Stages 4–6 are blocked by data licensing, not by engineering. They were previously described in places as "complete", which overstated their status; they are complete only as scaffolding.
* No feature was added blindly in Stage 15. Shots were tested first, because the data was already present locally, and the gain was small and not confirmed (V14).
