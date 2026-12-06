# ALEA prediction ledger audit (Stage 15)

Ledger: `ledger.sqlite` on branch `origin/prospective-ledger` (head `76cf1c4`).
Tools: `scripts/audit_ledger_history.py`, with tests in `tests/test_ledger_history_audit.py`; `experiments/stage15/replay_ledger_runs.py`; `replay_first_run.py`; `exp_ledger_vs_market.py`.

## 1. Contents (at 76cf1c4)

| Table | Rows |
|---|---:|
| predictions (champion v2.4.1) | 30 |
| challenger_predictions (dc_elo, elo) | 60 |
| outcomes (settled) | 20 |
| result_observations | 31 |
| outcome_corrections | 0 |
| fixture_events | 0 |
| data_quality_issues | 0 |
| runs | 5 (plus the seed commit) |

All 16 tables carry `BEFORE UPDATE` / `BEFORE DELETE` triggers that raise errors, so the ledger is append-only at the database level. Corrections go through the separate `outcome_corrections` table, which keeps the original rows. Writes for fixtures that have already kicked off are rejected (`test_prospective_ledger_v2.py`, `test_stage9_prospective_ledger.py`).

## 2. Required fields — present / missing

| Field | Status |
|---|---|
| Fixture ID, teams, competition, season | present |
| Model ID / version, champion SHA | present (`model_version`, `model_sha256`) |
| Training cutoff, training-data SHA-256 | present; reproduced exactly (section 4) |
| Created-at timestamp | present. It is **supplied by the caller** (the pipeline passes `now`); the database does not enforce it. Independent evidence comes from git commit times (section 3). |
| H/D/A probabilities | present |
| Expected goals λ, μ | present from run 2 onwards; **NULL in the first 10 rows** |
| Top scorelines | present from run 2 onwards (top 5); **no full score distribution** |
| Hyperparameters (ξ, reg) and source revision (Wikipedia revid) | present from run 2 onwards |
| Kickoff time | present, but it is the **listed date at 15:00 UTC**, not the real kickoff (section 5) |
| Market odds at forecast time | **absent** |
| Confidence, warnings | **absent** |
| Outcome, observation source, settlement time | present |

## 3. Independent timing evidence (R04)

`scripts/audit_ledger_history.py` walks every commit of the ledger branch: a58a591 → b34cafa → 51ea938 → cda507a → 187d520 → 76cf1c4. For each one it checks four things:

* that no previously committed row was changed or removed;
* that every forecast row was **first committed to git before its fixture's kickoff**;
* that every outcome agrees with its result observations;
* that no row is backdated.

Result: **pass**, with zero violations. The smallest margin between the first git commit and the listed kickoff is **85.6 h**. The four synthetic-repository tests prove that the audit detects an altered row, a backdated row and an outcome that contradicts its observation.

## 4. Exact replay (E15-01)

Every run was rebuilt from archived inputs. These were the Wikipedia revisions by recorded revid, the fixture list (SHA `bb91f0ab…`) and, for the first run, the football-data E0 2026-27 file. The champion was then refitted.

* The training-frame SHA-256 equals the recorded hash for all runs.
* All 30 champion probabilities are reproduced, with a maximum absolute difference of 5.6e-17.
* The first run (24 Nov 14:36) used the **corrected** 2019-20 dates. Its training hash `3768d90f…` matches only the corrected frame. No live forecast was ever made on the 66 wrong dates (ALEA-A01). Had they been used, the probabilities would have changed by at most 0.048 pp.

## 5. Settled results versus the market (E15-23, n=20)

| Source | Log-loss | Argmax correct |
|---|---:|---:|
| Champion v2.4.1 | 0.9917 | 8 / 20 |
| Challenger dc_elo | 1.0184 | — |
| Challenger elo | 1.0485 | — |
| B365 early (Shin) | 1.0374 | 10 / 20 |
| B365 closing (Shin) | 1.0257 | — |

Champion − early market = −0.046, IID 95% CI [−0.128, +0.037]. Champion − closing market = −0.034 [−0.116, +0.049]. Seven of the 20 matches were draws. Every recorded outcome agrees with football-data. These figures are **not evidence** either way (`ALEA_STATISTICAL_RELIABILITY_REPORT.md`, section 4).

## 6. Findings

| ID | Finding | Severity | Status |
|---|---|---|---|
| R05 | 9 of the 20 settled fixtures were played on a different date from the one listed (2 a day earlier, 7 a day later). `kickoff_at` stores the listed date at 15:00 UTC, and no `RESCHEDULED` fixture events were recorded. The forecasts were still issued well before both dates, but the pre-kickoff guarantee depends on listed dates. | Medium | Outstanding: needs actual kickoff times from a licensed fixtures source, and reschedule detection in the pipeline |
| R06 | The first 10 rows lack xG. No row stores a full score distribution, market odds, confidence or warnings. | Low | Outstanding: forward-only enrichment. Historical rows must not be rewritten. The pipeline's re-run payload-equality check must be versioned when fields are added. |
| — | `predicted_at` is caller-supplied | Low | Mitigated: the git-history audit provides independent timing evidence |

No historical forecast was invented, edited or backfilled during Stage 15. The ledger branch was only read.
