# ALEA temporal leakage report (Stage 15)

The investigation is mandatory. Every confirmed or plausible leakage route below has an automated test.

## 1. Routes examined

| # | Route | Finding | Evidence / test | Status |
|---|---|---|---|---|
| T1 | A training match on or after the forecast cutoff | The champion's `enforce_cutoff` and the Stage 9 runner train on `Date < cutoff`. All 2,280 committed backtest forecasts were rechecked: each training frame ends before its cutoff, and the cutoff is ≤ the forecast match date. | `tests/test_stage15_temporal_leakage.py::L04`, `tests/test_14_cutoff_enforcement.py` | No leak |
| T2 | A result used before it was publicly available | The store stamps `available_at` = match day + 1 at 12:00 UTC. This is a **conservative convention, not an observed timestamp**. All 2,660 rows satisfy available_at > match date. The Stage 15 harness also filters `available_at <= cutoff`, which removed the last 1.2e-4 discrepancy against the champion. | L01 | No leak; convention documented |
| T3 | Mis-dated 2019-20 rows (ALEA-A01) | Upstream openfootball lists 66 matches in 2019-20 with dates shifted by one year. `scripts/fetch_openfootball.py` corrects them with a manifest, and the store has no 2019-20 match dated before the season. The champion's own `load_from_openfootball` does **not** correct them, but it defaults to 2024-25 onwards, and the Stage 9 season-window gate rejects the uncorrected frame. The live forecasts were proven not to use the wrong dates (E15-01). | L02, L03; `replay_report.json` | Resolved; guarded |
| T4 | Odds information after kickoff | The football-data odds columns used are timestamped before kickoff by construction: the early columns from Tue/Fri, the closing columns at kickoff. No row has an information date after its kickoff. | L05 | No leak |
| T5 | Closing odds treated as available at forecast time (ALEA-A06) | This is not a leak into the model, since odds are never a model input. It **was** a benchmarking unfairness (`ALEA_MARKET_INFORMATION_GAP_REPORT.md`). | E15-03 | Documented; early-odds benchmark added |
| T6 | Hyperparameters chosen on evaluation data | The champion's ξ=0.0018 and r=1 were fixed before Stage 9. Stage 15 variant selection used development only, but the holdout numbers were visible (see the experiment register's limitations). The 2026-27 confirmation was untouched. | Experiment register | Disclosed |
| T7 | Calibration fitted on evaluation rows | The Stage 8/9 temperature was fitted on development and gated off on the holdout. The Stage 15 layers were fitted only on earlier out-of-sample rows. | E15-13…18 | No leak |
| T8 | Live forecast timestamp backdating | `predicted_at` is caller-supplied. The git-history audit shows every forecast was committed ≥85.6 h before kickoff. | `tests/test_ledger_history_audit.py` (4 tests) | No leak |
| T9 | Rescheduled fixtures | 9 of 20 settled fixtures were played on a different date from the one listed. Forecasts still preceded both dates, but the guarantee relies on listed dates (R05). | Ledger audit | Outstanding (R05) |
| T10 | Shots/odds features built with future data | In the V08–V16 experiments, shots enter only through training rows dated before the cutoff, and k is estimated from those rows alone. | `harness.fit_dc` | No leak |

## 2. New automated tests (Stage 15)

* `tests/test_stage15_temporal_leakage.py` contains L01–L05 (5 tests).
* `tests/test_stage15_guards.py` contains 5 guard test functions (8 parametrised cases) for ALEA-A02 and A08. The registry never runs the champion unpenalised; the dev tuning grid excludes r=0; the champion's own grid is documented as still containing 0; `fit_model` refuses data that the legacy `validate_data` only warns about; and no fitting path calls `validate_data`.
* `tests/test_ledger_history_audit.py` contains 4 tests: a clean history passes, and an altered row, a backdated row and an inconsistent outcome are each detected.

## 3. Conclusion

No temporal leakage was found in any reported historical or live forecast. The one confirmed data defect, the 66 mis-dated rows, never reached a live forecast, and it is now blocked by test. The remaining exposure is reschedule handling (R05), which is a robustness gap rather than an observed leak.
