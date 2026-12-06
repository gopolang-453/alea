# ALEA data pipeline audit (Stage 15)

## 1. Pipeline

```
openfootball (public domain) ──fetch_openfootball.py (66-date manifest)──► DataStore ──► data/alea_openfootball.sqlite
                                                                                  │  (2,660 PL matches, 2019-20..2025-26,
                                                                                  │   fingerprint 37afdac1…)
Wikipedia results by revid ──live_sources.py──┐                                   ▼
fixtures file (bb91f0ab…) ────────────────────┴─► run_prospective_forecast.py ──► champion fit ──► ledger.sqlite (prospective-ledger branch)
football-data E0 CSV (local, git-ignored) ──► benchmark and experiments only
```

## 2. Checks performed

| Check | Result |
|---|---|
| Store row count and seasons | 2,660 = 7 seasons × 380 |
| Duplicates, self-matches, missing goals | 0 (`assert_training_data_valid`, stage1 tests) |
| Cross-source agreement | **All 2,660 rows** join one-to-one with football-data, with identical dates and full-time goals |
| 2019-20 dates | 66 upstream rows are shifted by one year. They are corrected in the store, and the manifest is committed (ALEA-A01). |
| Team-name canonicalisation | Alias table tested (`test_stage1_openfootball_team_aliases.py`); every join is one-to-one |
| `available_at` | Convention: match day + 1 at 12:00 UTC (L01) |
| Store fingerprint | `37afdac1…`, identical to the committed Stage 9 run |
| Live input reproducibility | Every ledger run is rebuilt bit-exactly from recorded revids and hashes (E15-01) |
| Legacy `validate_data` | Only warns, and is never called by v2.4.1 fit paths. `assert_training_data_valid` (fail-closed) is what is used (ALEA-A08; guard tests). |
| Champion's own `load_from_openfootball` | Does not apply the 66-date correction. It defaults to 2024-25 onwards and is not used by Stage 9 or the live pipeline. The uncorrected frame is rejected by the season-window gate (L03). |

## 3. Defects and gaps

| ID | Issue | Status |
|---|---|---|
| ALEA-A01 | Mis-dated upstream rows | Resolved in the store. Live forecasts proven unaffected. Guard test L03. |
| ALEA-A08 | Non-fail-closed legacy validator | Closed: not on any fit path; tests added |
| R05 | Fixtures carry listed dates, not real kickoff times or reschedules | Outstanding |
| D-1 | No second-tier data for priors on promoted teams | Blocked (licensed source needed) |
| D-2 | No cup or European fixtures, so congestion features are incomplete | Blocked |
| D-3 | Odds and shots exist only under a personal-use licence | Blocked for production; used only for local aggregates |

## 4. Verdict

The historical pipeline is **complete and verified**. The live pipeline is **complete and verified for reproducibility**, with one robustness gap (R05). No raw odds or derived odds files are committed.
