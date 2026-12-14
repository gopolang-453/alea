# ALEA prospective draw-monitoring report — 001 (first forecast run)

**Report date:** 14 December 2026  
**Monitoring window start:** 14 December 2026  
**Production model:** `alea-dc-v2.4.1` (frozen champion)  
**Purpose:** Record the first live prospective forecast run executed after Report 000, with full provenance, so that draw underestimation can be measured against predictions that were committed before kick-off.

## 1. Execution summary

| Item | Value |
|---|---|
| Workflow | `ALEA weekly prospective forecast` (`.github/workflows/weekly-prospective-forecast.yml`) |
| Trigger | Manual `workflow_dispatch` on `main`, `dry_run=false` |
| GitHub Actions run ID | [49303078821](https://github.com/gopolang-453/alea/actions/runs/49303078821) |
| Head commit (code) | `4b63699b24b2c7af9f041dfb53cfcc4f659abf05` |
| Run ID (pipeline) | `20261214T135848Z` |
| Forecast generation timestamp (UTC) | 2026-12-14T13:58:48.605020+00:00 |
| Mode | **Live** (ledger write enabled) |
| Pipeline status | ok |
| Ledger commit gate | passed |
| Commit to `prospective-ledger` | success |
| Stage 12 recovery drill | success |
| API smoke test | success |
| Frozen champion verification | success (`sha256sum -c SHA256SUMS.txt`) |
| Paper trial | blocked (ODDS_API_KEY / PAPER_TRIAL_KEY secrets not set — owner action, non-blocking) |

All required production safety checks completed successfully. No parameters, code, registry entry or SHA-256 of the frozen champion were modified.

## 2. Verification of workflow steps

| Step | Outcome | Notes |
|---|---|---|
| Data retrieval (OpenFootball CC0 + live 2026-27) | success | |
| Frozen champion verification | success | `alea_predictor_v2_4_1.py` hash matched |
| Forecast pipeline | success (exit 0) | |
| Fixture eligibility / 48-hour minimum lead | enforced | 1 fixture excluded as too close |
| Seven-day forecasting horizon | applied | |
| Ledger integrity verification (append-only) | passed | |
| Forecast audit (recompute from score matrices) | passed | |
| Stage 12 recovery drill | success | |
| API smoke test | success | |
| Final commit to `prospective-ledger` | success | |

No failures or blocked critical checks. The paper-trial step logged a notice that the required secrets are absent; this does not affect the champion forecasts or ledger commit.

## 3. Forecasts recorded this run

Ten new champion forecasts were generated and committed. Zero forecasts were already present in the ledger for these fixtures. One discovered fixture was excluded by the 48-hour minimum-lead gate.

**Excluded (too close to kick-off):**
- `2026-12-12|hull city|tottenham` (listed kick-off 2026-12-14T20:00 UTC) — correctly refused; no retrospective forecast written.

### Probabilities (home / draw / away)

Source: `prospective-ledger` branch, run artefact `runs/forecasts_20261214T135848Z.csv` and `runs/run_20261214T135848Z.json`.

| Fixture key | Kick-off (UTC, pipeline listing) | Earliest plausible | H | D | A | Timing basis |
|---|---|---|---:|---:|---:|---|
| 2026-12-19\|leeds united\|fulham | 2026-12-19T15:00 | 2026-12-19T15:00 | 0.4379 | **0.2961** | 0.2660 | wikipedia_club_agreed+fdorg_agreed |
| 2026-12-19\|brighton and hove albion\|ipswich town | 2026-12-19T15:00 | 2026-12-19T15:00 | 0.7292 | **0.1713** | 0.0995 | wikipedia_club_agreed+fdorg_agreed+listing_earlier |
| 2026-12-19\|nottingham forest\|everton | 2026-12-19T15:00 | 2026-12-19T15:00 | 0.4183 | **0.3027** | 0.2790 | wikipedia_club_agreed+fdorg_agreed+listing_earlier |
| 2026-12-19\|brentford\|newcastle united | 2026-12-19T15:00 | 2026-12-19T12:30 | 0.4745 | **0.2524** | 0.2732 | wikipedia_club_agreed+fdorg_agreed |
| 2026-12-19\|manchester city\|hull city | 2026-12-19T15:00 | 2026-12-19T15:00 | 0.5373 | **0.2644** | 0.1982 | wikipedia_club_agreed+fdorg_agreed |
| 2026-12-19\|sunderland\|crystal palace | 2026-12-19T15:00 | 2026-12-19T15:00 | 0.4000 | **0.2983** | 0.3017 | wikipedia_club_disagree |
| 2026-12-19\|bournemouth\|coventry city | 2026-12-19T15:00 | 2026-12-19T15:00 | 0.6867 | **0.1838** | 0.1296 | wikipedia_club_agreed+fdorg_agreed |
| 2026-12-19\|arsenal\|manchester united | 2026-12-19T15:00 | 2026-12-19T15:00 | 0.6771 | **0.2036** | 0.1193 | wikipedia_club_agreed+fdorg_agreed+listing_earlier |
| 2026-12-19\|liverpool\|tottenham | 2026-12-19T15:00 | 2026-12-19T15:00 | 0.5787 | **0.2301** | 0.1913 | wikipedia_club_agreed+fdorg_agreed+listing_earlier |
| 2026-12-19\|chelsea\|aston villa | 2026-12-19T15:00 | 2026-12-19T15:00 | 0.4504 | **0.2415** | 0.3081 | wikipedia_club_agreed+fdorg_agreed+listing_earlier |

**Draw probabilities (explicit monitoring column):**

| Fixture | Predicted P(draw) |
|---|---:|
| Leeds United v Fulham | 0.2961 |
| Brighton & Hove Albion v Ipswich Town | 0.1713 |
| Nottingham Forest v Everton | 0.3027 |
| Brentford v Newcastle United | 0.2524 |
| Manchester City v Hull City | 0.2644 |
| Sunderland v Crystal Palace | 0.2983 |
| Bournemouth v Coventry City | 0.1838 |
| Arsenal v Manchester United | 0.2036 |
| Liverpool v Tottenham | 0.2301 |
| Chelsea v Aston Villa | 0.2415 |
| **Mean (this cohort)** | **0.2444** |

Note: Actual kick-off times in the outstanding-forecasts table of the live report differ for some fixtures (e.g. Brentford 12:30, Liverpool 17:30, Brighton/Forest 14:00 next day, Arsenal 16:30, Chelsea 20:00). The pipeline used the earliest plausible kick-off for the 48-hour gate and recorded the listing times shown above. All forecasts were generated and committed more than 48 hours before the earliest listed kick-offs in this set.

Expected goals (λ) and most-likely scorelines are stored inside the ledger score matrices / forecast audit artefacts; they are not duplicated as free-text inventations here. See the linked run artefacts and the independent forecast audit that recomputed every forecast from its stored score matrix.

## 4. Model version and data provenance

- **Model version:** `alea-dc-v2.4.1`  
- **Code SHA:** `4b63699b24b2c7af9f041dfb53cfcc4f659abf05`  
- **Champion file hash (from SHA256SUMS.txt):** `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a  alea_predictor_v2_4_1.py`  
- **Training matches used:** 2809  
- **Training data SHA-256:** `dbce3602e7c401484c8a98bb3df77f0b0683f29cbb1ce9dbded57e64f2be72d7`  
- **Fixtures source:** OpenFootball football.json 2026-27 (CC0), SHA-256 `bb91f0ab3e8359df163bb9ec98549bfed85e200dd4c32f3bd606b5890d932dd2`  
- **Results source:** Wikipedia “2026–27 Premier League”, revision 1391434528, CC BY-SA 4.0  
- **Kick-off evidence:** Wikipedia club-season articles + Football-Data.org (where available)  
- **Ledger fingerprint after run (champion forecasts):** `2da6eecae7fdba0d9b8cd71a8fd8316159babc2e2ac4f4d8b63237e17916be08`

## 5. Settlement and ledger state after the run

- Champion forecasts in ledger: 50 (was 40)  
- Outcomes settled this run: 9 (2026-12-12 round)  
- Pending forecasts: 11  
- Settlement deferred / conflicts: 0  
- Data-source warnings this run: 0  

The nine newly settled fixtures update the cumulative champion metrics (n = 39 scored):

| Metric | Value | 95 % CI (ISO-week block bootstrap) |
|---|---:|---|
| Log loss | 1.0225 | [0.9467, 1.1127] |
| Brier | 0.6155 | [0.5665, 0.6821] |
| Ranked probability score | 0.1843 | [0.1666, 0.2331] |
| Most-likely-outcome accuracy | 0.3846 | [0.2000, 0.5556] |
| Mean predicted draw probability | 0.2557 | — |
| Actual draw rate | 0.3846 | — |
| Draw gap (actual − predicted) | **+12.89 pp** | — |

n = 39, week blocks = 3. The draw gap remains a monitoring signal; the sample is still far below the repository’s 300-paired-settled-fixture evidence gate. No model promotion is implied or performed.

## 6. Confirmation that forecasts were committed before kick-off

- Pipeline generation time: **2026-12-14T13:58:48Z**  
- Earliest fixture in the new cohort: 2026-12-19 (more than four days later)  
- 48-hour minimum lead gate enforced; Hull City v Tottenham (same-day) correctly excluded  
- Ledger commit occurred inside the same successful Actions run before any of the predicted matches kick off  
- Forecasts are append-only; they cannot be altered retrospectively

## 7. Draw-monitoring protocol (ongoing)

After the fixtures above settle, subsequent reports must compute on the exact same pre-kick-off cohort:

- Actual draw frequency vs average predicted draw probability  
- Difference in percentage points  
- Draw calibration (pre-declared bins)  
- Log loss, Brier score, ranked probability score  
- Most-likely-outcome accuracy (secondary)  

Original predictions are preserved permanently in the `prospective-ledger` branch and in the run artefacts linked below.

## 8. Links to original ledger records and run artefacts

- Workflow run: https://github.com/gopolang-453/alea/actions/runs/49303078821  
- Live data branch: https://github.com/gopolang-453/alea/tree/prospective-ledger  
- Run report (identical content also on branch root as `report.md`): `runs/report_20261214T135848Z.md`  
- Run JSON: `runs/run_20261214T135848Z.json`  
- Forecasts CSV: `runs/forecasts_20261214T135848Z.csv`  
- Evaluation snapshot: `evaluation.json`  
- Forecast audit & ledger verification artefacts: uploaded with the Actions run as `prospective-run-49303078821`  
- Baseline protocol: [REPORT_000_STARTUP.md](REPORT_000_STARTUP.md)  
- Handoff that requested this run: [HANDOFF_001_2026-12-14.md](HANDOFF_001_2026-12-14.md)

## 9. Status

- First live prospective forecast run after monitoring start: **completed and published**.  
- Production champion: **unchanged and frozen**.  
- Draw underestimation hypothesis: **still under observation**; 10 new predictions now exist for later settlement comparison.  
- No experimental draw models were promoted or written to the production ledger.

---
This report contains only results produced by the official workflow. No probabilities, expected goals or scorelines were invented or calculated outside the frozen champion pipeline.
